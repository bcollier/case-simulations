"""Instructor-chosen settings: which AI model does which job.

Saved as one small document next to the runs (id "settings", kind "settings"), so a
change on the instructor screen applies to every student right away, with no redeploy.
Environment variables set the defaults. Reads are cached for a few seconds so busy
games don't hit the database on every call.
"""
import time

from . import config, store

DOC_ID = "settings"
CACHE_SECONDS = 15

# Claude models students' runs can use, with list prices (US$ per million input / output tokens, checked 2026-12-02).
CLAUDE_MODELS = {
    "claude-haiku-5-5": {"label": "Claude Haiku 5.5", "note": "fastest and cheapest", "price": (0.10, 0.50)},
    "claude-sonnet-5-5": {"label": "Claude Sonnet 5.5", "note": "fast, strong conversation", "price": (2.00, 10.00)},
    "claude-opus-5-5": {"label": "Claude Opus 5.5", "note": "most careful reasoning", "price": (4.00, 20.00)},
    "claude-fable-5-2": {"label": "Claude Fable 5.2", "note": "most capable, most expensive", "price": (8.00, 40.00)},
}
VOICE_MODELS = {
    "eleven_flash_v2_5": {"label": "ElevenLabs Flash v2.5", "note": "fast replies, lower cost"},
    "eleven_multilingual_v2": {"label": "ElevenLabs Multilingual v2", "note": "most natural, slower"},
}

# Each job: which list it chooses from, and its default.
JOBS = {
    "interview_model": {"label": "Character interviews", "choices": CLAUDE_MODELS, "default": lambda: config.CHAT_MODEL},
    "mentor_model": {"label": "Sam, the mentor", "choices": CLAUDE_MODELS, "default": lambda: config.CHAT_MODEL},
    "debrief_model": {"label": "Board debrief and scoring", "choices": CLAUDE_MODELS, "default": lambda: config.MODEL},
    "voice_model": {"label": "Character voices (live replies)", "choices": VOICE_MODELS, "default": lambda: config.ELEVENLABS_TTS_MODEL},
}

# Who may play and how much the AI may spend. Changed on the instructor screen.
ACCESS = {
    "codes_only": {"label": "Only class codes can start a game", "default": lambda: config.CODES_ONLY},
    "daily_budget": {"label": "Daily AI spending limit (US$)", "default": lambda: config.DAILY_BUDGET},
}

_cache = {"at": 0.0, "doc": None}


def defaults() -> dict:
    """The model for each job when the instructor hasn't chosen one (from environment variables)."""
    return {job: spec["default"]() for job, spec in JOBS.items()}


def _doc(fresh: bool = False) -> dict:
    """The saved settings document (cached for a few seconds)."""
    if not fresh and _cache["doc"] is not None and time.time() - _cache["at"] < CACHE_SECONDS:
        return _cache["doc"]
    try:
        saved = store.load(DOC_ID) or {}
    except Exception:   # the store being unreachable must never break a student's game
        if fresh:
            raise
        saved = {}
    _cache.update(at=time.time(), doc=saved)
    return saved


def get() -> dict:
    """Current model choices: saved choices over environment defaults."""
    return _model_values(_doc())


def _model_values(doc: dict) -> dict:
    values = defaults()
    values.update({k: v for k, v in (doc.get("values") or {}).items() if k in JOBS and v in JOBS[k]["choices"]})
    return values


def access(fresh: bool = False) -> dict:
    """Who may play and the daily spending limit: saved over environment defaults."""
    return _access_values(_doc(fresh))


def _access_values(doc: dict) -> dict:
    out = {k: spec["default"]() for k, spec in ACCESS.items()}
    saved = doc.get("access") or {}
    if isinstance(saved.get("codes_only"), bool):
        out["codes_only"] = saved["codes_only"]
    if isinstance(saved.get("daily_budget"), (int, float)) and saved["daily_budget"] >= 0:
        out["daily_budget"] = float(saved["daily_budget"])
    return out


def _write(old: dict, values: dict, access_rules: dict) -> None:
    """Save the whole settings document and refresh the cache, so the change applies at once."""
    doc = {**old, "id": DOC_ID, "kind": "settings", "values": values, "access": access_rules, "state": {}}
    store.save(doc)
    _cache.update(at=time.time(), doc=doc)


def model_for(job: str) -> str:
    """The model currently chosen for one job, e.g. model_for("mentor_model")."""
    return get()[job]


def save(changes: dict) -> dict:
    """Validate and save new choices; returns the full settings."""
    for job, value in changes.items():
        if job not in JOBS or value not in JOBS[job]["choices"]:
            raise ValueError(f"Unknown choice {value!r} for {job!r}")
    old = _doc(fresh=True)
    values = {**_model_values(old), **changes}
    _write(old, values, _access_values(old))
    return values


def save_access(changes: dict) -> dict:
    """Validate and save who may play and the daily limit; returns the full access rules."""
    old = _doc(fresh=True)
    rules = _access_values(old)
    if "codes_only" in changes:
        if not isinstance(changes["codes_only"], bool):
            raise ValueError("codes_only must be true or false")
        rules["codes_only"] = changes["codes_only"]
    if "daily_budget" in changes:
        try:
            budget = float(changes["daily_budget"])
        except (TypeError, ValueError):
            raise ValueError("The daily limit must be a number of dollars")
        if budget < 0:
            raise ValueError("The daily limit can't be negative")
        rules["daily_budget"] = budget
    _write(old, _model_values(old), rules)
    return rules


def _choice_view(model_id: str, choice: dict) -> dict:
    """One model choice for the settings card, with its (input, output) price spelled out."""
    view = {"id": model_id, **{field: value for field, value in choice.items() if field != "price"}}
    if "price" in choice:
        view["price"] = {"input": choice["price"][0], "output": choice["price"][1]}
    return view


def describe() -> dict:
    """Everything the instructor screen needs to draw the settings card."""
    jobs = {job: {"label": spec["label"],
                  "choices": [_choice_view(model_id, choice) for model_id, choice in spec["choices"].items()]}
            for job, spec in JOBS.items()}
    return {"values": get(), "defaults": defaults(), "jobs": jobs}


def clear_cache() -> None:
    """Forget the cached document so the next read goes to the store (tests and after saves)."""
    _cache.update(at=0.0, doc=None)
