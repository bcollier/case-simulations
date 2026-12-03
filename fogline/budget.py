"""The daily spending cap. When today's logged AI cost reaches the instructor's limit,
paid calls stop until midnight (Pittsburgh time): characters, Sam and the board fall
back to their scripted offline replies, and voice pauses. The game keeps working.

Today's spend is summed from every run's API log and cached for a minute, so the cap
can overshoot by about a minute of play.
"""
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import settings, store

try:
    TZ = ZoneInfo("America/New_York")
except ZoneInfoNotFoundError:   # a server without time-zone data: Eastern Standard Time is close enough
    TZ = timezone(timedelta(hours=-5))
CACHE_SECONDS = 60
_cache = {"at": 0.0, "spent": 0.0, "day": None}


def day_start(now: float = None) -> float:
    """Timestamp of the most recent midnight in Pittsburgh (for `now`, default the current time)."""
    local = datetime.fromtimestamp(now or time.time(), TZ)
    return local.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def spent_today() -> float:
    """Logged AI cost since midnight, across every run."""
    start = day_start()
    if _cache["day"] == start and time.time() - _cache["at"] < CACHE_SECONDS:
        return _cache["spent"]
    try:
        runs = store.all_runs()
    except Exception:   # never block a game because the dashboard query failed
        return _cache["spent"]
    spent = sum(call.get("cost", 0.0) for run in runs for call in run.get("api_log", []) if call.get("t", 0) >= start)
    _cache.update(at=time.time(), spent=spent, day=start)
    return spent


def allowed() -> bool:
    """True while today's spending is under the limit (a limit of 0 means no limit)."""
    limit = settings.access()["daily_budget"]
    return limit <= 0 or spent_today() < limit


def status() -> dict:
    """Today's spending, the limit and whether paid calls are paused, for the instructor screen."""
    limit = settings.access()["daily_budget"]
    return {"spent_today": round(spent_today(), 4), "daily_budget": limit, "paused": not allowed()}


def clear_cache() -> None:
    """Forget the cached total so the next check re-reads the store (after the limit changes, and in tests)."""
    _cache.update(at=0.0, spent=0.0, day=None)
