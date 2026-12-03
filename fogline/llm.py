"""One Claude Messages API call with a JSON-schema answer.

Plain httpx (no SDK), the same pattern as Faculty Twin: a small Vercel bundle and
server-side model fallbacks. Every call is logged on the run with its tokens and
estimated cost (fogline/usage.py), including calls that fail.
"""
import json
import time

import httpx

from . import budget, config, usage

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
FALLBACK_BETA = "server-side-fallback-2026-07-01"   # enables "fallbacks" in the request body (server-side model fallbacks)
TIMEOUT = httpx.Timeout(60.0, connect=5.0)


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

    Logs the call on `run` (tokens, latency, cost), also when it fails.
    Raises Unavailable with no API key or on a refusal; re-raises HTTP errors.
    """
    if not config.ANTHROPIC_API_KEY:
        raise Unavailable("no ANTHROPIC_API_KEY")
    if not budget.allowed():
        raise Unavailable("today's AI spending limit was reached")
    started = time.time()
    headers, body = _headers(), _body(system, messages, schema, model, effort, max_tokens)
    try:
        r = httpx.post(ANTHROPIC_URL, headers=headers, json=body, timeout=TIMEOUT)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        code = getattr(getattr(exc, "response", None), "status_code", None)
        usage.record(run, "anthropic", purpose, model, started, f"error {code or type(exc).__name__}")
        raise
    data = r.json()
    u = data.get("usage", {})
    usage.record(run, "anthropic", purpose, data.get("model", model), started, data.get("stop_reason", "ok"),
                 usage.anthropic_cost(model, u),
                 input_tokens=u.get("input_tokens", 0), output_tokens=u.get("output_tokens", 0),
                 cache_read=u.get("cache_read_input_tokens", 0), cache_write=u.get("cache_creation_input_tokens", 0))
    if data.get("stop_reason") == "refusal":
        raise Unavailable("refusal")
    return json.loads(next(b["text"] for b in data["content"] if b.get("type") == "text"))
