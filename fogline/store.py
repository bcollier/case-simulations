"""Run storage: one JSON document per run. Supabase (REST, plain httpx) when
SUPABASE_URL is set, otherwise a local SQLite file for development.
"""
import json
import os
import sqlite3
import time

import httpx

from . import config

TABLE = "fog_runs"
TIMEOUT_SECONDS = 20
LIST_TIMEOUT_SECONDS = 30   # reading every run for the dashboard takes longer than one row


def _supabase() -> bool:
    """Use Supabase when it's configured (production); otherwise SQLite (local development and tests)."""
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY)


def _headers() -> dict:
    """Supabase REST headers; the service-role key never leaves the server."""
    return {"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {config.SUPABASE_KEY}",
            "Content-Type": "application/json"}


def _db() -> sqlite3.Connection:
    """Open the local SQLite file, creating the folder and table on first use."""
    os.makedirs(os.path.dirname(config.SQLITE_PATH), exist_ok=True)
    con = sqlite3.connect(config.SQLITE_PATH)
    con.execute(f"create table if not exists {TABLE} (id text primary key, data text, updated real)")
    return con


def save(run: dict) -> None:
    """Insert or update a run (stamps `updated`)."""
    run["updated"] = time.time()
    if _supabase():
        # merge-duplicates makes the POST an upsert: insert a new run or replace the saved one.
        r = httpx.post(f"{config.SUPABASE_URL}/rest/v1/{TABLE}", params={"on_conflict": "id"},
                       headers={**_headers(), "Prefer": "resolution=merge-duplicates"},
                       json={"id": run["id"], "data": run}, timeout=TIMEOUT_SECONDS)
        r.raise_for_status()
        return
    with _db() as con:
        con.execute(f"insert or replace into {TABLE} values (?, ?, ?)", (run["id"], json.dumps(run), run["updated"]))


def load(run_id: str):
    """The run with this id, or None."""
    if _supabase():
        r = httpx.get(f"{config.SUPABASE_URL}/rest/v1/{TABLE}", params={"id": f"eq.{run_id}", "select": "data"},
                      headers=_headers(), timeout=TIMEOUT_SECONDS)
        r.raise_for_status()
        rows = r.json()
        return rows[0]["data"] if rows else None
    with _db() as con:
        row = con.execute(f"select data from {TABLE} where id = ?", (run_id,)).fetchone()
    return json.loads(row[0]) if row else None


def all_runs() -> list:
    """Every run, for the instructor dashboard and the class CSV."""
    if _supabase():
        r = httpx.get(f"{config.SUPABASE_URL}/rest/v1/{TABLE}", params={"select": "data"}, headers=_headers(), timeout=LIST_TIMEOUT_SECONDS)
        r.raise_for_status()
        return [row["data"] for row in r.json()]
    with _db() as con:
        return [json.loads(row[0]) for row in con.execute(f"select data from {TABLE}")]
