"""Helpers shared by every route module."""
import hmac
import re

from fastapi import HTTPException, Request

from .. import access, config, store

RUN_ID = re.compile(r"[0-9a-f]{32}")


def get_run(run_id: str) -> dict:
    """Load a run or answer 404 (also for ids that aren't well-formed)."""
    if not RUN_ID.fullmatch(run_id):
        raise HTTPException(404, "Run not found")
    run = store.load(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


def is_admin(request: Request) -> bool:
    """True when the request carries the instructor's admin key. With no key configured, nobody is admin."""
    given = request.headers.get("x-admin-key", "")
    return bool(config.ADMIN_KEY) and hmac.compare_digest(given.encode(), config.ADMIN_KEY.encode())


def get_student_run(run_id: str, request: Request) -> dict:
    """Check the signed session before exposing student data or accepting changes."""
    if access.authenticated_id(request) != run_id:
        raise HTTPException(404, "Run not found")
    run = get_run(run_id)
    if not access.authorized(run, request):
        raise HTTPException(404, "Run not found")
    return run
