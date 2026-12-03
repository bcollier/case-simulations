"""Versioned document storage in Supabase or local SQLite."""
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager

import httpx

from . import config

TABLE = "fog_runs"
TIMEOUT_SECONDS = 20
PAGE_SIZE = 500


class Conflict(RuntimeError):
    """Another request already changed this document."""


def _supabase() -> bool:
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY)


def _headers() -> dict:
    return {"apikey": config.SUPABASE_KEY, "Authorization": f"Bearer {config.SUPABASE_KEY}",
            "Content-Type": "application/json"}


def _url(table: str) -> str:
    return f"{config.SUPABASE_URL}/rest/v1/{table}"


@contextmanager
def _db():
    os.makedirs(os.path.dirname(config.SQLITE_PATH) or ".", exist_ok=True)
    with closing(sqlite3.connect(config.SQLITE_PATH, timeout=10)) as con:
        con.execute(f"create table if not exists {TABLE} (id text primary key, data text, updated real)")
        with con:
            yield con


def save(run: dict) -> None:
    """Insert or replace the exact version the caller loaded."""
    old = run.get("_revision")
    new = "updated" not in run
    data = {**run, "updated": time.time(), "_revision": (old or 0) + 1}
    if _supabase():
        headers = {**_headers(), "Prefer": "return=representation"}
        if new:
            response = httpx.post(_url(TABLE), headers=headers, json={"id": run["id"], "data": data},
                                  timeout=TIMEOUT_SECONDS)
            if response.status_code == 409:
                raise Conflict()
        else:
            revision = "is.null" if old is None else f"eq.{old}"
            response = httpx.patch(_url(TABLE), params={"id": f"eq.{run['id']}", "data->>_revision": revision,
                                                        "select": "id"}, headers=headers, json={"data": data},
                                   timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        if not response.json():
            raise Conflict()
    else:
        with _db() as con:
            con.execute("begin immediate")
            row = con.execute(f"select data from {TABLE} where id = ?", (run["id"],)).fetchone()
            if (row is None) != new or (row is not None and json.loads(row[0]).get("_revision") != old):
                raise Conflict()
            con.execute(f"insert or replace into {TABLE} values (?, ?, ?)",
                        (run["id"], json.dumps(data), data["updated"]))
    run.update(data)


def load(run_id: str):
    if _supabase():
        response = httpx.get(_url(TABLE), params={"id": f"eq.{run_id}", "select": "data"},
                             headers=_headers(), timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        rows = response.json()
        data = rows[0]["data"] if rows else None
    else:
        with _db() as con:
            row = con.execute(f"select data from {TABLE} where id = ?", (run_id,)).fetchone()
        data = json.loads(row[0]) if row else None
    if data is not None:
        data.setdefault("updated", 0)  # historical documents precede revision checking
    return data


def pages(table: str, fields: str, filters: dict | None = None) -> list:
    """Follow the stable ID cursor even when the Data API caps a page below PAGE_SIZE."""
    out, after = [], None
    while True:
        params = {"select": fields, "order": "id.asc", "limit": PAGE_SIZE, **(filters or {})}
        if after is not None:
            params["id"] = f"gt.{after}"
        response = httpx.get(_url(table), params=params, headers=_headers(), timeout=30)
        response.raise_for_status()
        rows = response.json()
        if not rows:
            return out
        if rows[-1]["id"] == after:
            raise RuntimeError(f"Pagination cursor did not advance for {table}.")
        out.extend(rows)
        after = rows[-1]["id"]


def all_runs(kind: str | None = None) -> list:
    """List game and invitation documents, or one specified kind."""
    filters = {"data->>kind": f"eq.{kind}"} if kind else {"or": "(data->>kind.is.null,data->>kind.eq.invite)"}
    if _supabase():
        out = [row["data"] for row in pages(TABLE, "id,data", filters)]
    else:
        with _db() as con:
            out = [json.loads(row[0]) for row in con.execute(f"select data from {TABLE}")]
        out = [d for d in out if d.get("kind") == kind] if kind else [d for d in out if d.get("kind") in (None, "invite")]
    for document in out:
        document.setdefault("updated", 0)
    return out


def insert_many(documents: list[dict]) -> None:
    """Issue an entire batch of new documents in a single transaction."""
    now = time.time()
    rows = [{"id": d["id"], "data": {**d, "updated": now, "_revision": 1}} for d in documents]
    if _supabase():
        response = httpx.post(_url(TABLE), headers=_headers(), json=rows, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        return
    with _db() as con:
        con.executemany(f"insert into {TABLE} values (?, ?, ?)",
                        [(row["id"], json.dumps(row["data"]), now) for row in rows])


def rpc(function: str, inputs: dict):
    """Call a service-role-only database function."""
    response = httpx.post(_url(f"rpc/{function}"), headers=_headers(), json=inputs, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()
