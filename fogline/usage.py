"""Cost calculations for the independent AI usage ledger."""
import os

# US dollars per million tokens at the standard tier.
ANTHROPIC_PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.00, 40.00),
}
FALLBACK_PRICE = (8.00, 40.00)   # unknown model: price it like the most expensive one
CACHE_WRITE_MULTIPLIER = 1.25
CACHE_READ_PRICES = {"claude-opus-5-5": 0.20, "claude-sonnet-5-5": 0.10, "claude-fable-5-2": 0.20}
TTS_PER_1K_CHARS = float(os.environ.get("ELEVENLABS_TTS_PER_1K_CHARS", "0.10"))
STT_PER_HOUR = float(os.environ.get("ELEVENLABS_STT_PER_HOUR", "0.40"))


def anthropic_cost(model: str, usage: dict) -> float:
    """Estimated dollars for one call from its `usage` block (input, output and cache tokens)."""
    price_in, price_out = ANTHROPIC_PRICES.get(model, FALLBACK_PRICE)

    def tokens(kind: str) -> int:
        return usage.get(kind, 0) or 0   # the API can send null for token kinds it didn't use

    if model == "claude-haiku-5-5" and sum(tokens(k) for k in (
        "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"
    )) > 100_000:
        price_in, price_out = 0.50, 2.50
    cache_read_price = CACHE_READ_PRICES.get(model, price_in * 0.1)
    dollars_per_million = (tokens("input_tokens") * price_in
                           + tokens("cache_creation_input_tokens") * price_in * CACHE_WRITE_MULTIPLIER
                           + tokens("cache_read_input_tokens") * cache_read_price
                           + tokens("output_tokens") * price_out)
    return round(dollars_per_million / 1e6, 6)
