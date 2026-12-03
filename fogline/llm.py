"""One Claude Messages API call with a JSON-schema answer. Plain httpx (no SDK),
the same pattern as Faculty Twin: small Vercel bundle, server-side fallbacks."""
import json

import httpx

import time

from . import config, usage

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
TIMEOUT = httpx.Timeout(60.0, connect=5.0)


def student_first(messages: list) -> list:
    """The Messages API needs the conversation to open with a user turn. When a character
    greeted the student first, open with a short stage direction instead."""
    if messages and messages[0]["role"] == "assistant":
        return [{"role": "user", "content": "(The student walks in.)"}] + messages
    return messages


class Unavailable(RuntimeError):
    """No API key, or the model declined."""


def json_call(system: str, messages: list, schema: dict, model: str, effort: str = "medium", max_tokens: int = 16000,
              run: dict = None, purpose: str = "") -> dict:
    """One call; logged on `run` with tokens and cost (also when it fails)."""
    if not config.ANTHROPIC_API_KEY:
        raise Unavailable("no ANTHROPIC_API_KEY")
    started = time.time()
    headers = {
        "x-api-key": config.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "anthropic-beta": "server-side-fallback-2026-07-01",
        "content-type": "application/json",
    }
    body = {
        "model": model,
        "max_tokens": max_tokens,
        "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        "messages": messages,
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        "fallbacks": "default",
    }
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
                 usage.anthropic_cost(model, u), input_tokens=u.get("input_tokens", 0), output_tokens=u.get("output_tokens", 0),
                 cache_read=u.get("cache_read_input_tokens", 0), cache_write=u.get("cache_creation_input_tokens", 0))
    if data.get("stop_reason") == "refusal":
        raise Unavailable("refusal")
    return json.loads(next(b["text"] for b in data["content"] if b.get("type") == "text"))
