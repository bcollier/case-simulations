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
    "claude-fable-5-2": (8.00, 40.00),
}
FALLBACK_PRICE = (8.00, 40.00)   # unknown model: price it like the most expensive one
CACHE_WRITE_MULTIPLIER, CACHE_READ_MULTIPLIER = 1.25, 0.1
TTS_PER_1K_CHARS = float(os.environ.get("ELEVENLABS_TTS_PER_1K_CHARS", "0.10"))
STT_PER_HOUR = float(os.environ.get("ELEVENLABS_STT_PER_HOUR", "0.40"))
MAX_LOG = 400   # newest calls kept per run, so a long session cannot grow the run document without limit


def anthropic_cost(model: str, usage: dict) -> float:
    """Estimated dollars for one call from its `usage` block (input, output and cache tokens)."""
    price_in, price_out = ANTHROPIC_PRICES.get(model, FALLBACK_PRICE)

    def tokens(kind: str) -> int:
        return usage.get(kind, 0) or 0   # the API can send null for token kinds it didn't use

    dollars_per_million = (tokens("input_tokens") * price_in
                           + tokens("cache_creation_input_tokens") * price_in * CACHE_WRITE_MULTIPLIER
                           + tokens("cache_read_input_tokens") * price_in * CACHE_READ_MULTIPLIER
                           + tokens("output_tokens") * price_out)
    return round(dollars_per_million / 1e6, 6)


def record(run, vendor: str, purpose: str, model: str, started: float, status: str, cost: float = 0.0, **detail) -> None:
    """Append one call to run['api_log'], keeping the newest MAX_LOG. No student text, no identifiers."""
    if run is None:
        return
    log = run.setdefault("api_log", [])
    log.append({"t": round(time.time(), 1), "vendor": vendor, "purpose": purpose, "model": model, "status": status,
                "ms": round((time.time() - started) * 1000), "cost": round(cost, 6), **detail})
    del log[:-MAX_LOG]
