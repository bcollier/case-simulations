"""What each paid API call sent and what came back, for the instructor's "Recent API calls" popup.

The spending ledger (budget.py) keeps one small row per call: vendor, purpose, tokens, cost.
The full text is much larger (a character's system prompt alone is several thousand
characters), so it lives in its own document, "call-<ledger id>", in the runs table under
kind "api_call". The dashboard's run listings skip that kind, so they stay fast, and the
text is read only when the instructor opens one call.

Nothing here may break the game: a failed write is logged and the student's reply goes on.
API keys never reach this module; only request bodies and responses do.
"""
import json
import logging
import re

from . import store

KIND = "api_call"
MAX_TEXT = 60_000          # characters kept per field; a longer one is cut with a note
ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")   # ledger ids are uuid4 hex
LOG = logging.getLogger(__name__)


def _doc_id(call_id: str) -> str:
    return f"call-{call_id}"


def _clip(value):
    """Cut very long strings (and strings inside lists and dicts) so one document stays small."""
    if isinstance(value, str) and len(value) > MAX_TEXT:
        return value[:MAX_TEXT] + f"\n… [cut: {len(value) - MAX_TEXT:,} more characters]"
    if isinstance(value, list):
        return [_clip(v) for v in value]
    if isinstance(value, dict):
        return {k: _clip(v) for k, v in value.items()}
    return value


def record(ticket: tuple, sent: dict, returned: dict) -> None:
    """Save what one call sent and received. `ticket` is the ledger reservation from budget.reserve."""
    call_id = ticket[0]
    try:
        store.insert_many([{"id": _doc_id(call_id), "kind": KIND, "call_id": call_id,
                            "sent": _clip(sent), "returned": _clip(returned)}])
    except Exception as exc:   # never let the record cost the student their reply
        LOG.warning("Could not save the details of API call %s: %s", call_id, type(exc).__name__)


def load(call_id: str) -> dict | None:
    """The saved details of one call, or None (an unknown id, or a call made before details were kept)."""
    if not ID_PATTERN.match(call_id or ""):
        return None
    doc = store.load(_doc_id(call_id))
    return doc if doc and doc.get("kind") == KIND else None


# ---------------------------------------------------------------------------
# Plain-text views for the popup
# ---------------------------------------------------------------------------

def as_text(doc: dict) -> dict:
    """Two readable blocks, "sent" and "returned", for one saved call."""
    sent, returned = doc.get("sent") or {}, doc.get("returned") or {}
    kind = sent.get("kind")
    if kind == "anthropic":
        return {"sent": _claude_sent(sent), "returned": _claude_returned(returned)}
    if kind == "tts":
        return {"sent": _lines(("Voice", sent.get("voice_id")), ("Model", sent.get("model")), ("", ""),
                               ("Text to speak", "\n" + (sent.get("text") or ""))),
                "returned": _plain_returned(returned)}
    if kind == "stt":
        return {"sent": _lines(("Audio", f"{sent.get('seconds', 0):.1f} seconds of the student's voice (WAV, "
                                         f"{sent.get('bytes', 0):,} bytes; the recording itself is not kept)"),
                               ("Model", sent.get("model")), ("Language", sent.get("language"))),
                "returned": _plain_returned(returned)}
    return {"sent": _pretty(sent), "returned": _pretty(returned)}


def _claude_sent(sent: dict) -> str:
    parts = [_lines(("Model", sent.get("model")), ("Effort", sent.get("effort")),
                    ("Max output tokens", sent.get("max_tokens"))),
             _section("SYSTEM PROMPT", sent.get("system") or "")]
    turns = []
    for m in sent.get("messages") or []:
        speaker = "STUDENT (user)" if m.get("role") == "user" else "AI (assistant)"
        turns.append(f"[{speaker}]\n{_content_text(m.get('content'))}")
    parts.append(_section("CONVERSATION", "\n\n".join(turns) or "(no turns)"))
    parts.append(_section("ANSWER FORMAT (JSON schema)", _pretty(sent.get("schema"))))
    return "\n\n".join(parts)


def _claude_returned(returned: dict) -> str:
    if "error" in returned:
        return _plain_returned(returned)
    body = returned.get("body")
    if not isinstance(body, dict):
        return _plain_returned(returned)
    usage = body.get("usage") or {}
    head = _lines(("Model that answered", body.get("model")), ("Stop reason", body.get("stop_reason")),
                  ("Tokens in / out", f"{usage.get('input_tokens', 0)} / {usage.get('output_tokens', 0)}"),
                  ("Cached tokens read / written",
                   f"{usage.get('cache_read_input_tokens') or 0} / {usage.get('cache_creation_input_tokens') or 0}"))
    texts = [b.get("text", "") for b in body.get("content") or [] if b.get("type") == "text"]
    answer = "\n\n".join(_pretty_if_json(t) for t in texts) or "(no text in the answer)"
    return head + "\n\n" + _section("ANSWER", answer)


def _plain_returned(returned: dict) -> str:
    if "error" in returned:
        detail = returned.get("body")
        return _lines(("Result", "error"), ("HTTP status", returned.get("status"))) + "\n\n" + \
            _section("ERROR", str(returned["error"]) + ("\n\n" + _pretty_if_json(detail) if detail else ""))
    lines = [("HTTP status", returned.get("status"))]
    if returned.get("audio_bytes") is not None:
        lines.append(("Audio", f"MP3, {returned['audio_bytes']:,} bytes (played to the student; not kept)"))
    if "transcript" in returned:
        lines += [("", ""), ("Transcript", "\n" + (returned.get("transcript") or ""))]
    return _lines(*lines)


def _content_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return _pretty(content)


def _section(title: str, body: str) -> str:
    return f"── {title} ──\n{body}"


def _lines(*pairs) -> str:
    return "\n".join(f"{k}: {v}" if k else "" for k, v in pairs if k == "" or v not in (None, ""))


def _pretty(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) if value not in (None, "") else "(none)"


def _pretty_if_json(text):
    if isinstance(text, (dict, list)):
        return _pretty(text)
    try:
        return _pretty(json.loads(text))
    except (TypeError, ValueError):
        return str(text)
