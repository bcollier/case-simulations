"""The game flow: scenario content, starting a run, the warm-up, the investigation,
the four quarters, the post-check and the final screen. No AI calls here."""
import time
import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .. import debrief, engine, game, roster, scoring, settings, speech, store
from ..scenario import (CHARACTERS, CHECK_ITEMS, EVIDENCE_CARDS, EXAMPLE_CARD, INVESTMENTS, LEADS, LEVERS, MEASURES,
                        MENTOR_VOICE_ID, OPENING_PLAN, PERMIT, QUARTERS, STACKS, STAGES)
from ..views import completion_code, known_numbers, quarter_no, student_label, student_view
from .common import get_run, is_admin

router = APIRouter()

CLIENT_STEPS = {"story": "pre", "briefing": "investigate"}   # the only phase changes the browser may request
RATINGS = ("rely", "caution", "set_aside")
MAX_TEAM = 20
PUBLIC_CARD_FIELDS = ("id", "title", "source", "advisor", "who", "counts", "conditions", "decision")   # never the answer key
PUBLIC_CHARACTER_FIELDS = ("id", "name", "role", "org", "avatar")


# ---------------------------------------------------------------------------
# Content and runs
# ---------------------------------------------------------------------------

@router.get("/api/scenario")
def scenario():
    """Everything the browser needs to draw the game: quarters, levers, characters, checks and voice flags."""
    return {"quarters": QUARTERS, "permit": PERMIT, "stacks": STACKS, "levers": LEVERS, "investments": INVESTMENTS,
            "measures": MEASURES, "stages": STAGES, "opening_plan": OPENING_PLAN, "leads": LEADS,
            "evidence": [{k: c[k] for k in PUBLIC_CARD_FIELDS} for c in EVIDENCE_CARDS],
            "evidence_example": EXAMPLE_CARD,
            "characters": [{k: c[k] for k in PUBLIC_CHARACTER_FIELDS} | {"voice": bool(c["voice_id"])} for c in CHARACTERS],
            "voice_enabled": speech.available() and any(c["voice_id"] for c in CHARACTERS),
            "mentor_voice": speech.available() and bool(MENTOR_VOICE_ID),
            "pre": CHECK_ITEMS["A"], "post": CHECK_ITEMS["B"], "engine_ready": game.ENGINE_READY,
            "codes_only": settings.access()["codes_only"],
            "constants": {"fleet": engine.FLEET, "lookalikes_per_hazard": engine.LOOKALIKES_PER_HAZARD,
                          "replay_cost": engine.REPLAY_COST, "label_cost": engine.LABEL_COST}}


class NewRun(BaseModel):
    """Sign in with a first and last name, or with a class code from the instructor."""
    first_name: str = Field("", max_length=40)
    last_name: str = Field("", max_length=40)
    course: str = Field("", max_length=20)
    code: str = Field("", max_length=20)


@router.post("/api/runs")
def new_run(body: NewRun, request: Request):
    """Start a run. A class code resumes that student's existing run, so the code works as their login."""
    if body.code.strip():
        return _start_with_code(body.code)
    if settings.access()["codes_only"] and not is_admin(request):
        raise HTTPException(403, "This game is invite-only. Use the class code from your instructor, or request an invitation.")
    first, last = body.first_name.strip(), body.last_name.strip()
    if not (roster.valid_name(first) and roster.valid_name(last)):
        raise HTTPException(400, "Enter your first and last name (letters only), or use a class code from your instructor.")
    run = _blank_run(student=f"{first} {last}", course=body.course.strip())
    run.update(first_name=first, last_name=last)
    store.save(run)
    return {"id": run["id"], "resumed": False}


def _start_with_code(text: str) -> dict:
    """Resume the most recent run for this class code, or start one. No name is stored."""
    parsed = roster.parse_code(text)
    if not parsed:
        raise HTTPException(400, "That class code doesn't look right. Check the link or code from your instructor.")
    code = text.strip().upper()
    mine = [r for r in store.all_runs() if r.get("class_code") == code]
    if mine:
        return {"id": max(mine, key=lambda r: r.get("started", 0))["id"], "resumed": True}
    run = _blank_run(student=f"Class code {code}", course=parsed[0])
    run["class_code"] = code
    store.save(run)
    return {"id": run["id"], "resumed": False}


def _blank_run(student: str, course: str) -> dict:
    """A new run at the start of the game. `student` is what the final screen and the instructor see."""
    return {"id": uuid.uuid4().hex, "student": student, "course": course, "started": time.time(),
            "phase": "story", "state": game.new_run_state(), "quarters": [], "evidence": {}, "plan": None,
            "notebook": [], "chats": {}, "pre": None, "post": None}


@router.get("/api/codes/{code}")
def check_code(code: str):
    """Whether a class code is valid, and its course (the sign-in screen uses this to fill in the course)."""
    parsed = roster.parse_code(code)
    return {"valid": bool(parsed), "course": parsed[0] if parsed else ""}


@router.get("/api/runs/{run_id}")
def get_run_view(run_id: str):
    """The run as the student may see it (hidden numbers removed)."""
    return student_view(get_run(run_id))


class Step(BaseModel):
    """The phase the browser wants to move to."""
    to: str


@router.post("/api/runs/{run_id}/phase")
def advance(run_id: str, body: Step):
    """Move past the intro or the practice round; every other phase change happens server-side."""
    run = get_run(run_id)
    if CLIENT_STEPS.get(run["phase"]) != body.to:
        raise HTTPException(400, "Not allowed")
    run["phase"] = body.to
    store.save(run)
    return student_view(run)


class CheckAnswers(BaseModel):
    answers: dict


@router.post("/api/runs/{run_id}/pre")
def submit_pre(run_id: str, body: CheckAnswers):
    """Score the warm-up (form A) and open the practice round."""
    run = get_run(run_id)
    run["pre"] = {"answers": body.answers, "score": scoring.score_check("A", body.answers)}
    run["phase"] = "briefing"
    store.save(run)
    return student_view(run)


# ---------------------------------------------------------------------------
# The investigation
# ---------------------------------------------------------------------------

class Rating(BaseModel):
    rating: str
    why: str = Field("", max_length=400)


@router.post("/api/runs/{run_id}/evidence/{card_id}")
def rate_card(run_id: str, card_id: str, body: Rating):
    """Record the student's call on one briefing-folder claim and return the expert's read."""
    run = get_run(run_id)
    card = next((c for c in EVIDENCE_CARDS if c["id"] == card_id), None)
    if not card or body.rating not in RATINGS:
        raise HTTPException(400, "Unknown card or rating")
    run["evidence"][card_id] = {"rating": body.rating, "why": body.why}
    store.save(run)
    return {"key": card["key"], "note": card["note"], "advisor": card["advisor"], "match": body.rating == card["key"]}


class Plan(BaseModel):
    choice: str
    why: str = Field("", max_length=600)


@router.post("/api/runs/{run_id}/plan")
def submit_plan(run_id: str, body: Plan):
    """The opening plan. Needs every briefing card judged; starts Q1."""
    run = get_run(run_id)
    if run["phase"] != "investigate" or body.choice not in OPENING_PLAN["options"]:
        raise HTTPException(400, "Bad plan")
    if len(run["evidence"]) < len(EVIDENCE_CARDS):
        raise HTTPException(400, "Rate every card in the briefing folder first")
    run["plan"] = {"choice": body.choice, "why": body.why}
    run["phase"] = "quarter"
    store.save(run)
    return student_view(run)


# ---------------------------------------------------------------------------
# Decision-screen readouts
# ---------------------------------------------------------------------------

@router.get("/api/runs/{run_id}/preview")
def preview(run_id: str, threshold: float, team: int):
    """One fog night at this threshold and team size. Team capacity stays hidden until Marco has said it."""
    run = get_run(run_id)
    st = run["state"]
    p = game.preview(st["stack"], max(0.0, min(1.0, threshold)), st["fog_data"], max(0, min(team, MAX_TEAM)), quarter_no(run))
    if "capacity_per_operator" not in known_numbers(run):
        for k in ("capacity", "stalls", "operators_needed_at_permit"):
            p[k] = None
    return p


@router.get("/api/runs/{run_id}/curves")
def curves(run_id: str):
    """The current precision-recall curve, plus the other sensor stacks once Dana has explained them."""
    run = get_run(run_id)
    st = run["state"]
    out = {"current": {"stack": st["stack"], "points": game.curve(st["stack"], st["fog_data"])}}
    if known_numbers(run).get("sensor_compare"):
        out["compare"] = [{"stack": s, "points": game.curve(s, st["fog_data"])} for s in STACKS if s != st["stack"]]
    return out


@router.get("/api/distributions")
def distributions(stack: str = "vision", fog_data: int = 0):
    """Score distributions of real hazards and look-alikes for the practice-round chart (no run needed)."""
    if stack not in STACKS:
        raise HTTPException(400, "Unknown stack")
    return game.distributions(stack, max(0, min(fog_data, engine.FOG_DATA_MAX)))


# ---------------------------------------------------------------------------
# Quarters, post-check and the final screen
# ---------------------------------------------------------------------------

class Decision(BaseModel):
    threshold: float = Field(..., ge=0, le=1)
    team: int = Field(..., ge=0, le=MAX_TEAM)
    fog_service: str
    invest: str
    measure: str
    main_lever: str
    main_stage: str
    note: str = Field("", max_length=600)


def _valid_decision(d: Decision) -> bool:
    """Every choice in the decision is one the game offers."""
    return (d.invest in INVESTMENTS and d.measure in MEASURES and d.fog_service in ("operate", "pause")
            and d.main_lever in LEVERS and d.main_stage in STAGES)


@router.post("/api/runs/{run_id}/quarter")
def play(run_id: str, body: Decision):
    """Play the next quarter. After Q4 the city audits the year and the debrief opens."""
    run = get_run(run_id)
    if run["phase"] != "quarter" or len(run["quarters"]) >= len(QUARTERS):
        raise HTTPException(400, "No quarter to play")
    if not _valid_decision(body):
        raise HTTPException(400, "Bad decision")
    record = game.play_quarter(run, body.model_dump())
    if len(run["quarters"]) == len(QUARTERS):
        run["audit"] = game.audit(run)
        run["phase"] = "debrief"
    store.save(run)
    shown = record if run["phase"] == "debrief" else game.visible(record)
    return {"quarter": shown, "view": student_view(run)}


@router.post("/api/runs/{run_id}/post")
def submit_post(run_id: str, body: CheckAnswers):
    """Score the post-check (form B) and finish the run."""
    run = get_run(run_id)
    run["post"] = {"answers": body.answers, "score": scoring.score_check("B", body.answers)}
    run["phase"] = "final"
    run["finished"] = time.time()
    store.save(run)
    return student_view(run)


@router.get("/api/runs/{run_id}/final")
def final(run_id: str):
    """The final screen students screenshot for Canvas."""
    run = get_run(run_id)
    if run["phase"] != "final":
        raise HTTPException(400, "Not finished")
    status = scoring.objective_status(run, debrief.rubric_average(run))
    qs = run["quarters"]
    deb = run.get("debrief", {})
    return {"code": completion_code(run_id), "student": student_label(run), "course": run.get("course", ""),
            "minutes": round((run["finished"] - run["started"]) / 60), "state": run["state"], "audit": run.get("audit"),
            "unflagged_true": sum(q["results"]["counts"]["fn"] for q in qs),
            "unflagged_seen": sum(_unflagged_seen(q) for q in qs),
            "stalls": sum(q["results"]["counts"]["stalls"] for q in qs),
            "facts_found": len(run.get("notebook", [])), "facts_total": sum(len(c["secrets"]) for c in CHARACTERS),
            "objectives": status["objectives"], "verdict": deb.get("verdict"),
            "takeaway": next((t["text"] for t in reversed(deb.get("turns", [])) if t["role"] == "student"), ""),
            "pre": run["pre"]["score"] if run.get("pre") else None, "post": run["post"]["score"] if run.get("post") else None}


def _unflagged_seen(q: dict) -> int:
    """Unflagged hazards the student could see that quarter: all of them with replay review, else only close calls."""
    counts = q["results"]["counts"]
    return counts["fn"] if q["decision"]["measure"] == "replay" else counts["incidents"]

