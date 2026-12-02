"""Log every paid API call (Anthropic, ElevenLabs) on the run it served, with
tokens or characters, latency, status and estimated cost. The instructor
screen sums these. Prices checked 2026-12-02 (OpenRouter list; Anthropic list
prices match); ElevenLabs rates are estimates you can override in env vars.
"""
import os
import time

# US dollars per million tokens: (input, output). Cache writes cost 1.25x input, cache reads 0.1x.
ANTHROPIC_PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
TTS_PER_1K_CHARS = float(os.environ.get("ELEVENLABS_TTS_PER_1K_CHARS", "0.10"))
STT_PER_HOUR = float(os.environ.get("ELEVENLABS_STT_PER_HOUR", "0.40"))
MAX_LOG = 400


def anthropic_cost(model: str, usage: dict) -> float:
    pin, pout = ANTHROPIC_PRICES.get(model, (4.00, 20.00))
    i = usage.get("input_tokens", 0) or 0
    o = usage.get("output_tokens", 0) or 0
    cw = usage.get("cache_creation_input_tokens", 0) or 0
    cr = usage.get("cache_read_input_tokens", 0) or 0
    return round((i * pin + cw * pin * 1.25 + cr * pin * 0.1 + o * pout) / 1e6, 6)


def record(run, vendor: str, purpose: str, model: str, started: float, status: str, cost: float = 0.0, **detail):
    """Append one call to run['api_log'] (no student text, no identifiers)."""
    if run is None:
        return
    log = run.setdefault("api_log", [])
    log.append({"t": round(time.time(), 1), "vendor": vendor, "purpose": purpose, "model": model, "status": status,
                "ms": round((time.time() - started) * 1000), "cost": round(cost, 6), **detail})
    del log[:-MAX_LOG]
