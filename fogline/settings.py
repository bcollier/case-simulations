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

_cache = {"at": 0.0, "values": None}


def defaults() -> dict:
    return {job: spec["default"]() for job, spec in JOBS.items()}


def get() -> dict:
    """Current settings: saved choices over environment defaults."""
    if _cache["values"] is not None and time.time() - _cache["at"] < CACHE_SECONDS:
        return _cache["values"]
    values = defaults()
    try:
        saved = store.load(DOC_ID) or {}
    except Exception:   # the store being unreachable must never break a student's game
        saved = {}
    values.update({k: v for k, v in (saved.get("values") or {}).items() if k in JOBS and v in JOBS[k]["choices"]})
    _cache.update(at=time.time(), values=values)
    return values


def model_for(job: str) -> str:
    return get()[job]


def save(changes: dict) -> dict:
    """Validate and save new choices; returns the full settings."""
    for job, value in changes.items():
        if job not in JOBS or value not in JOBS[job]["choices"]:
            raise ValueError(f"Unknown choice {value!r} for {job!r}")
    values = {**get(), **changes}
    store.save({"id": DOC_ID, "kind": "settings", "values": values, "state": {}})
    _cache.update(at=time.time(), values=values)
    return values


def describe() -> dict:
    """Everything the instructor screen needs to draw the settings card."""
    return {"values": get(), "defaults": defaults(),
            "jobs": {job: {"label": spec["label"],
                           "choices": [{"id": k, **{f: v for f, v in c.items() if f != "price"},
                                        **({"price": {"input": c["price"][0], "output": c["price"][1]}} if "price" in c else {})}
                                       for k, c in spec["choices"].items()]}
                     for job, spec in JOBS.items()}}


def clear_cache() -> None:
    _cache.update(at=0.0, values=None)
