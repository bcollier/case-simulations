"""Credentials for individual runs. Run IDs identify records, not sessions."""
import hashlib
import hmac
import secrets
import time

from fastapi import HTTPException, Request, Response

from . import config, store

COOKIE = "fog_session"
COOKIE_PATH = "/api/runs"
SESSION_SECONDS = 8 * 3600
RESUME_SECONDS = 7 * 24 * 3600
LIMIT_WINDOW = 300
LOGIN_LIMIT = 60


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _sign(value: str) -> str:
    return hmac.new(config.CODE_SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()


def throttle(request: Request, scope: str, limit: int = LOGIN_LIMIT) -> None:
    """Share a short login limit across workers without storing IP addresses."""
    address = request.client.host if request.client else "unknown"
    if config.HOSTED and request.headers.get("x-vercel-forwarded-for"):
        address = request.headers["x-vercel-forwarded-for"].split(",")[0].strip()
    key = f"limit-{_sign(f'{scope}:{address}')}"
    window = int(time.time()) // LIMIT_WINDOW
    for _ in range(5):
        row = store.load(key) or {"id": key, "kind": "rate_limit"}
        count = row.get("count", 0) if row.get("window") == window else 0
        if count >= limit:
            raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
        row.update(window=window, count=count + 1)
        try:
            store.save(row)
            return
        except store.Conflict:
            continue
    raise HTTPException(429, "Please wait a moment and try again.")


def _cookie_values(request: Request) -> tuple[str, int] | None:
    token = request.cookies.get(COOKIE, "")
    try:
        run_id, expires, generation, signature = token.split(".")
        if len(run_id) != 32 or int(expires) <= time.time():
            return None
        expected = _sign(f"session:{run_id}.{expires}.{generation}")
        if hmac.compare_digest(signature, expected):
            return run_id, int(generation)
    except (ValueError, TypeError):
        return None
    return None


def authenticated_id(request: Request) -> str | None:
    values = _cookie_values(request)
    return values[0] if values else None


def authorized(run: dict, request: Request) -> bool:
    if _cookie_values(request) != (run["id"], run.get("session_generation", 0)):
        return False
    if code_id := run.get("access_code_id"):
        code = store.load(code_id)
        return bool(code and not code.get("revoked"))
    return True


def sign_in(response: Response, request: Request, run: dict) -> None:
    expires = int(time.time()) + SESSION_SECONDS
    payload = f"{run['id']}.{expires}.{run.get('session_generation', 0)}"
    response.set_cookie(COOKIE, f"{payload}.{_sign(f'session:{payload}')}", path=COOKIE_PATH,
                        httponly=True, secure=config.HOSTED or request.url.scheme == "https", samesite="strict")


def sign_out(response: Response) -> None:
    response.delete_cookie(COOKIE, path=COOKIE_PATH, httponly=True, samesite="strict")


def issue_resume(run: dict) -> str:
    token = secrets.token_urlsafe(32)
    run["resume"] = {"digest": digest(token), "expires": int(time.time()) + RESUME_SECONDS}
    store.save(run)
    return token


def consume_resume(run: dict, token: str) -> None:
    saved = run.get("resume") or {}
    if saved.get("expires", 0) < time.time() or not hmac.compare_digest(saved.get("digest", ""), digest(token)):
        raise HTTPException(403, "This resume link has expired or has already been used.")
    if code_id := run.get("access_code_id"):
        code = store.load(code_id)
        if not code or code.get("revoked"):
            raise HTTPException(403, "This invitation has been revoked.")
    del run["resume"]
    store.save(run)
