"""One Claude Messages API call with a JSON-schema answer.

Plain httpx (no SDK), the same pattern as Faculty Twin: a small Vercel bundle and
server-side model fallbacks. The spending ledger tracks attempts and costs
independently of changes to the game run.
"""
import json

import httpx

from . import budget, calllog, config, usage

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
FALLBACK_BETA = "server-side-fallback-2026-07-01"   # enables "fallbacks" in the request body (server-side model fallbacks)
TIMEOUT = httpx.Timeout(60.0, connect=5.0)
PROMPT_TOKEN_MARGIN = 4096


def as_messages(turns: list) -> list:
    """A stored conversation as Messages API turns: the student speaks as "user", anyone else as "assistant"."""
    return [{"role": "user" if t["role"] == "student" else "assistant", "content": t["text"]} for t in turns]


def student_first(messages: list) -> list:
    """The Messages API needs the conversation to open with a user turn. When a character
    greeted the student first, open with a short stage direction instead."""
    if messages and messages[0]["role"] == "assistant":
        return [{"role": "user", "content": "(The student walks in.)"}] + messages
    return messages


class Unavailable(RuntimeError):
    """No API key, or the model declined. Callers fall back to an offline reply."""


def _headers() -> dict:
    """Request headers; the API key is read from config and never logged."""
    return {
        "x-api-key": config.ANTHROPIC_API_KEY,
        "anthropic-version": API_VERSION,
        "anthropic-beta": FALLBACK_BETA,
        "content-type": "application/json",
    }


def _body(system: str, messages: list, schema: dict, model: str, effort: str, max_tokens: int) -> dict:
    """The request: cached system prompt, structured JSON output, server-side fallback models."""
    return {
        "model": model,
        "max_tokens": max_tokens,
        "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        "messages": messages,
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        "fallbacks": "default",
    }


def json_call(system: str, messages: list, schema: dict, model: str, effort: str = "medium", max_tokens: int = 16000,
              run: dict = None, purpose: str = "") -> dict:
    """Make one call and return the parsed JSON answer.

    Reserve spending before sending, then settle against the actual model and usage.
    """
    if not config.ANTHROPIC_API_KEY:
        raise Unavailable("no ANTHROPIC_API_KEY")
    headers, body = _headers(), _body(system, messages, schema, model, effort, max_tokens)
    max_input_tokens = len(json.dumps(body, ensure_ascii=False).encode()) * 2 + PROMPT_TOKEN_MARGIN
    maximum = usage.anthropic_cost("", {"cache_creation_input_tokens": max_input_tokens, "output_tokens": max_tokens})
    try:
        ticket = budget.reserve(run, "anthropic", purpose, model, maximum)
    except budget.Unavailable as exc:
        raise Unavailable(str(exc)) from exc
    sent = {"kind": "anthropic", "model": model, "effort": effort, "max_tokens": max_tokens,
            "system": system, "messages": messages, "schema": schema}   # for the instructor's call popup (no key)
    try:
        r = httpx.post(ANTHROPIC_URL, headers=headers, json=body, timeout=TIMEOUT)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        response = getattr(exc, "response", None)
        code = getattr(response, "status_code", None)
        calllog.record(ticket, sent, {"error": f"{type(exc).__name__}", "status": code, "body": _text(response)})
        budget.finish(ticket, f"error {code or type(exc).__name__}", 0 if code and 400 <= code < 500 else None)
        raise Unavailable("Claude is temporarily unavailable.") from exc
    calllog.record(ticket, sent, {"status": r.status_code, "body": _json_or_text(r)})
    try:
        data = r.json()
        details = data["usage"]
        actual_model = data.get("model") or model
        cost = usage.anthropic_cost(actual_model, details)
        status = data.get("stop_reason") or "ok"
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        budget.finish(ticket, "error malformed usage")
        raise Unavailable("Claude returned an incomplete response.") from exc
    fields = {"model": actual_model, "input_tokens": details.get("input_tokens", 0),
              "output_tokens": details.get("output_tokens", 0), "cache_read": details.get("cache_read_input_tokens", 0),
              "cache_write": details.get("cache_creation_input_tokens", 0)}
    if status == "refusal":
        budget.finish(ticket, status, cost, **fields)
        raise Unavailable("refusal")
    try:
        answer = json.loads(next(b["text"] for b in data["content"] if b.get("type") == "text"))
        if not _matches(answer, schema):
            raise ValueError("Answer did not match the schema")
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration) as exc:
        budget.finish(ticket, "error malformed answer", cost, **fields)
        raise Unavailable("Claude returned an incomplete answer.") from exc
    budget.finish(ticket, status, cost, **fields)
    return answer


def _text(response) -> str | None:
    """An error response's body as text, if there is one."""
    try:
        return response.text if response is not None else None
    except Exception:
        return None


def _json_or_text(response):
    """A response body as parsed JSON when it is JSON, otherwise as text."""
    try:
        return response.json()
    except ValueError:
        return _text(response)


def _matches(value, schema: dict) -> bool:
    """Validate the subset used by the app's structured-output schemas."""
    if "enum" in schema and value not in schema["enum"]:
        return False
    kind = schema.get("type")
    if kind == "object":
        return isinstance(value, dict) and all(k in value for k in schema.get("required", [])) and all(
            k not in value or _matches(value[k], spec) for k, spec in schema.get("properties", {}).items())
    if kind == "array":
        return isinstance(value, list) and all(_matches(item, schema.get("items", {})) for item in value)
    if kind == "integer":
        return type(value) is int
    if kind == "boolean":
        return type(value) is bool
    if kind == "string":
        return isinstance(value, str)
    return True
