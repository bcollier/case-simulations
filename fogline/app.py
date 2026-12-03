"""The Fog Line web app: assembles the route modules and serves the static front end.

    fogline/routes/game.py   the game flow (no AI)
    fogline/routes/ai.py     interviews, greetings, mentor, voice, board debrief
    fogline/routes/admin.py  instructor dashboard and class CSV

`main.py` imports `app` from here for Vercel and uvicorn.
"""
import os

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .routes import admin, ai, game, invites

app = FastAPI(title="The Fog Line")
for module in (game, ai, admin, invites):
    app.include_router(module.router)

PUBLIC = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public")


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
