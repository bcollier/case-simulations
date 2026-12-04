"""Durable, atomic spending reservations. The day resets at midnight in Pittsburgh."""
import json
import logging
import math
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from . import config, settings, store

TZ = ZoneInfo("America/New_York")
TABLE = "fog_usage"
LOG = logging.getLogger(__name__)


class Unavailable(RuntimeError):
    """The daily cap or a storage fault prevented a paid request."""


def day_start(now: float | None = None) -> float:
    local = datetime.fromtimestamp(time.time() if now is None else now, TZ)
    return local.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def _local_table(con) -> None:
    con.execute(f"create table if not exists {TABLE} (id text primary key, run_id text, started real, exposure real, data text)")


def _local_spending(con, since: float) -> float:
    _local_table(con)
    current = con.execute(f"select coalesce(sum(exposure), 0) from {TABLE} where started >= ?", (since,)).fetchone()[0]
    historical = con.execute(
        "select coalesce(sum(json_extract(call.value, '$.cost')), 0) "
        f"from {store.TABLE}, json_each(data, '$.api_log') as call where json_extract(call.value,'$.t') >= ?",
        (since,)).fetchone()[0]
    return current + historical


def spent_today() -> float:
    """Include outstanding and uncertain reservations so the cap fails closed."""
    since = day_start()
    if store._supabase():
        return float(store.rpc("fog_spending", {"since_time": since}))
    with store._db() as con:
        return _local_spending(con, since)


def allowed() -> bool:
    return not status()["paused"]


def status() -> dict:
    limit = settings.access()["daily_budget"]
    try:
        spent = spent_today()
    except Exception:
        return {"spent_today": None, "daily_budget": limit, "paused": True}
    return {"spent_today": round(spent, 4), "daily_budget": limit, "paused": limit > 0 and spent >= limit}


def reserve(run: dict | None, vendor: str, purpose: str, model: str, maximum: float) -> tuple:
    """Record permission and estimated maximum cost before contacting a provider."""
    ident = uuid.uuid4().hex
    started = time.time()
    maximum = math.ceil(maximum * 1_000_000) / 1_000_000
    run_id = run.get("id") if run else None
    event = {"id": ident, "t": started, "vendor": vendor, "purpose": purpose, "model": model,
             "status": "sent", "ms": 0, "cost": 0.0, "reserved": maximum}
    try:
        if store._supabase():
            approved = store.rpc("fog_reserve", {"event_id": ident, "event_run": run_id, "event_start": started,
                                                 "since_time": day_start(started), "amount": maximum,
                                                 "default_limit": config.DAILY_BUDGET, "event_data": event})
        else:
            with store._db() as con:
                con.execute("begin immediate")
                row = con.execute(f"select data from {store.TABLE} where id = ?", (settings.DOC_ID,)).fetchone()
                saved = json.loads(row[0]).get("access", {}) if row else {}
                limit = saved.get("daily_budget", config.DAILY_BUDGET)
                approved = limit <= 0 or _local_spending(con, day_start(started)) + maximum <= limit
                if approved:
                    _local_table(con)
                    con.execute(f"insert into {TABLE} values (?, ?, ?, ?, ?)",
                                (ident, run_id, started, maximum, json.dumps(event)))
    except Exception as exc:
        LOG.warning("AI spending ledger could not reserve a call: %s", type(exc).__name__)
        raise Unavailable("AI spending ledger unavailable.") from exc
    if approved is not True:
        raise Unavailable("Today's AI spending limit would be exceeded.")
    return ident, event


def finish(ticket: tuple, status: str, cost: float | None = None, **detail) -> None:
    """Settle a bill, keeping the reservation when the provider charge is unknown."""
    ident, original = ticket
    exposure = original["reserved"] if cost is None else round(cost, 6)
    event = {**original, "status": status, "cost": round(cost, 6) if cost is not None else 0.0,
             "ms": round((time.time() - original["t"]) * 1000), **detail}
    try:
        if store._supabase():
            response = httpx.patch(store._url(TABLE), params={"id": f"eq.{ident}"}, headers=store._headers(),
                                   json={"exposure": exposure, "data": event}, timeout=store.TIMEOUT_SECONDS)
            response.raise_for_status()
        else:
            with store._db() as con:
                con.execute(f"update {TABLE} set exposure = ?, data = ? where id = ?", (exposure, json.dumps(event), ident))
    except Exception as exc:
        LOG.error("AI usage could not settle reservation %s: %s", ident, type(exc).__name__)


def add_to_reports(runs: list) -> list:
    """Join the current journal to historical per-run logs for instructor reports."""
    by_id = {run["id"]: run for run in runs}
    if store._supabase():
        events = store.pages(TABLE, "id,run_id,data")
    else:
        with store._db() as con:
            _local_table(con)
            events = [{"run_id": run_id, "data": json.loads(data)}
                      for run_id, data in con.execute(f"select run_id,data from {TABLE}")]
    for event in events:
        if run := by_id.get(event["run_id"]):
            run.setdefault("api_log", []).append(event["data"])
    return runs


def clear_cache() -> None:
    """Compatibility for callers that previously reset the spend cache."""
