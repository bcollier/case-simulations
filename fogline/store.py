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


def _supabase():
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY)


def _headers():
    return {"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {config.SUPABASE_KEY}",
            "Content-Type": "application/json"}


def _db():
    os.makedirs(os.path.dirname(config.SQLITE_PATH), exist_ok=True)
    con = sqlite3.connect(config.SQLITE_PATH)
    con.execute(f"create table if not exists {TABLE} (id text primary key, data text, updated real)")
    return con


def save(run: dict) -> None:
    run["updated"] = time.time()
    if _supabase():
        r = httpx.post(f"{config.SUPABASE_URL}/rest/v1/{TABLE}", params={"on_conflict": "id"},
                       headers={**_headers(), "Prefer": "resolution=merge-duplicates"},
                       json={"id": run["id"], "data": run}, timeout=20)
        r.raise_for_status()
        return
    with _db() as con:
        con.execute(f"insert or replace into {TABLE} values (?, ?, ?)", (run["id"], json.dumps(run), run["updated"]))


def load(run_id: str):
    if _supabase():
        r = httpx.get(f"{config.SUPABASE_URL}/rest/v1/{TABLE}", params={"id": f"eq.{run_id}", "select": "data"},
                      headers=_headers(), timeout=20)
        r.raise_for_status()
        rows = r.json()
        return rows[0]["data"] if rows else None
    with _db() as con:
        row = con.execute(f"select data from {TABLE} where id = ?", (run_id,)).fetchone()
    return json.loads(row[0]) if row else None


def all_runs() -> list:
    if _supabase():
        r = httpx.get(f"{config.SUPABASE_URL}/rest/v1/{TABLE}", params={"select": "data"}, headers=_headers(), timeout=30)
        r.raise_for_status()
        return [row["data"] for row in r.json()]
    with _db() as con:
        return [json.loads(r[0]) for r in con.execute(f"select data from {TABLE}")]
