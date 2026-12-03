"""The Fog Line web app: assembles the route modules and serves the static front end.

    fogline/routes/game.py   the game flow (no AI)
    fogline/routes/ai.py     interviews, greetings, mentor, voice, board debrief
    fogline/routes/admin.py  instructor dashboard and class CSV

`main.py` imports `app` from here for Vercel and uvicorn.
"""
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import config, store
from .routes import admin, ai, game, invites

app = FastAPI(title="The Fog Line")
for module in (game, ai, admin, invites):
    app.include_router(module.router)


@app.exception_handler(store.Conflict)
async def write_conflict(request: Request, exc: store.Conflict):
    return JSONResponse(status_code=409, content={"detail": "This game changed in another request. Reload before trying again."})


@app.middleware("http")
async def protect_private_responses(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/api/runs", "/api/admin")):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    """A malformed request gets a plain 422 naming the bad fields.

    FastAPI's default handler echoes the submitted values back, and crashes with a 500 when one of
    them can't be written as JSON (a body containing Infinity, for example). Found by the fuzz tests.
    """
    errors = [{"loc": list(e.get("loc", [])), "msg": e.get("msg", ""), "type": e.get("type", "")} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})

PUBLIC = os.path.join(config.PROJECT_ROOT, "public")


@app.get("/")
def index():
    """The game page. On Vercel, public/ is served by the CDN rather than bundled with this function."""
    page = os.path.join(PUBLIC, "index.html")
    if os.path.exists(page):
        return FileResponse(page)
    return RedirectResponse("/index.html")


# Mounted last so the API routes above always win.
if os.path.isdir(PUBLIC):
    app.mount("/", StaticFiles(directory=PUBLIC), name="public")
