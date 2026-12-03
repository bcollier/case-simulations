"""Invitation requests: anyone can ask to play; the instructor approves.

A request is stored as a small document next to the runs (kind="invite"). Approving
it creates a personal class code (course GUEST) and a ready-to-send email the
instructor opens in their own mail program. The app never sends email itself.
"""
import re
import time
import uuid
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .. import access, roster, store
from .admin import require_admin

router = APIRouter()

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}$")
ROLES = ("student", "instructor", "other")
GUEST_COURSE = "GUEST"
MAX_PENDING_PER_EMAIL = 3


class InviteRequest(BaseModel):
    email: str = Field(..., max_length=254)
    name: str = Field("", max_length=80)
    role: str = Field("student", max_length=20)
    org: str = Field("", max_length=120)
    note: str = Field("", max_length=500)
    website: str = Field("", max_length=200)   # honeypot: people never see this field; bots fill it in


def _invites() -> list:
    """Every invitation request (stored in the runs table, told apart by kind)."""
    return store.all_runs("invite")


@router.post("/api/invites")
def request_invite(body: InviteRequest, request: Request):
    """Save a request. Always answers the same way, so the form can't be used to probe who has asked."""
    email = body.email.strip().lower()
    if not EMAIL.match(email):
        raise HTTPException(400, "Enter a valid email address.")
    if body.website.strip():
        return {"ok": True}   # a bot filled the hidden field: pretend it worked, store nothing
    access.throttle(request, "invite", limit=30)
    pending = [d for d in _invites() if d["email"] == email and d["status"] == "pending"]
    if len(pending) < MAX_PENDING_PER_EMAIL:
        store.save({"id": f"invite-{uuid.uuid4().hex}", "kind": "invite", "email": email, "name": body.name.strip(),
                    "role": body.role if body.role in ROLES else "other", "org": body.org.strip(),
                    "note": body.note.strip(), "status": "pending", "requested": time.time(), "state": {}})
    return {"ok": True}


@router.get("/api/admin/invites")
def list_invites(request: Request):
    """All requests, newest first."""
    require_admin(request)
    keys = ("id", "email", "name", "role", "org", "note", "status", "requested", "code")
    return {"invites": [{k: d.get(k) for k in keys} for d in sorted(_invites(), key=lambda d: -d.get("requested", 0))]}


@router.post("/api/admin/invites/{invite_id}/approve")
def approve_invite(invite_id: str, request: Request):
    """Give the requester a personal code and return a mailto: link with the invitation written out."""
    require_admin(request)
    if not re.fullmatch(r"invite-[a-f0-9]{32}", invite_id):
        raise HTTPException(404, "No such request")
    invite = store.load(invite_id)
    if not invite or invite.get("kind") != "invite":
        raise HTTPException(404, "No such request")
    old = roster.find_code(invite.get("code", ""))
    if not old or old.get("revoked"):
        invite["code"] = roster.class_codes(GUEST_COURSE, 1)[0]
        invite["status"], invite["approved"] = "approved", time.time()
        store.save(invite)
    link = f"{str(request.base_url).rstrip('/')}/#code={invite['code']}"
    subject = "Your invitation to The Fog Line: An AI Strategy Simulation"
    greeting = f"Hi {invite['name'].split(' ')[0]}," if invite.get("name") else "Hi,"
    body = (f"{greeting}\n\nThanks for your interest in The Fog Line, an AI strategy simulation built on a Tesla vs. Waymo "
            f"teaching case. You run a Pittsburgh robotaxi company for four quarters and decide how cautious its cars "
            f"should be in fog.\n\nYour personal link:\n{link}\n\nYour code is {invite['code']}. The same link brings you "
            f"back to your game if you stop partway. It takes about 40 minutes and works best on a laptop with sound on.\n")
    return {"code": invite["code"], "link": link,
            "mailto": f"mailto:{quote(invite['email'])}?subject={quote(subject)}&body={quote(body)}"}
