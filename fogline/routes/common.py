"""Helpers shared by every route module."""
import re

from fastapi import HTTPException

from .. import store

RUN_ID = re.compile(r"[0-9a-f]{32}")


def get_run(run_id: str) -> dict:
    """Load a run or answer 404 (also for ids that aren't well-formed)."""
    if not RUN_ID.fullmatch(run_id):
        raise HTTPException(404, "Run not found")
    run = store.load(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run
