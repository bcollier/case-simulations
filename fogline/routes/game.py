"""The game flow: scenario content, starting a run, the warm-up, the investigation,
the four quarters, the post-check and the final screen. No AI calls here."""
import secrets
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .. import access, achievements, debrief, engine, game, roster, scoring, settings, speech, store
from ..scenario import (CHARACTERS, CHECK_ITEMS, POST_ONLY_ITEMS, EVIDENCE_CARDS, EXAMPLE_CARD, INVESTMENTS, LEADS, LEVERS, MEASURES,
                        MENTOR_VOICE_ID, OPENING_PLAN, PERMIT, QUARTERS, STACKS, STAGES)
from ..views import completion_code, known_numbers, quarter_no, student_label, student_view
from .common import get_run, get_student_run, is_admin

router = APIRouter()

CLIENT_STEPS = {"story": "pre", "briefing": "investigate"}   # the only phase changes the browser may request
RATINGS = ("rely", "caution", "set_aside")
MAX_TEAM = 20
PUBLIC_CARD_FIELDS = ("id", "title", "source", "advisor", "who", "counts", "conditions", "decision")   # never the answer key
PUBLIC_CHARACTER_FIELDS = ("id", "name", "role", "org", "avatar")
PUBLIC_CHECK_FIELDS = ("id", "lo", "kind", "prompt", "fields", "options", "statements", "stages")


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
            "pre": _check_items("A"), "post": _check_items("B") + _public(POST_ONLY_ITEMS),
            "forms": {"A": _check_items("A"), "B": _check_items("B")}, "post_only": _public(POST_ONLY_ITEMS),
            "engine_ready": game.ENGINE_READY,
            "codes_only": settings.access()["codes_only"],
            "constants": {"fleet": engine.FLEET, "lookalikes_per_hazard": engine.LOOKALIKES_PER_HAZARD,
                          "replay_cost": engine.REPLAY_COST, "label_cost": engine.LABEL_COST}}


def _check_items(form: str) -> list:
    return _public(CHECK_ITEMS[form])


def _public(items: list) -> list:
    """Check items without their answer keys."""
    return [{key: item[key] for key in PUBLIC_CHECK_FIELDS if key in item} for item in items]


class NewRun(BaseModel):
    """Sign in with a first and last name, or with a class code from the instructor."""
    first_name: str = Field("", max_length=40)
    last_name: str = Field("", max_length=40)
    course: str = Field("", max_length=20)
    code: str = Field("", max_length=40)


@router.post("/api/runs")
def new_run(body: NewRun, request: Request, response: Response):
    """Start a run. A class code resumes that student's existing run, so the code works as their login."""
    if body.code.strip():
        code = roster.find_code(body.code)
        if not code or code.get("revoked"):
            access.throttle(request, "class-code")
            raise HTTPException(400, "That class code doesn't look right. Check the link or code from your instructor.")
        run, resumed = _start_with_code(code)
        access.sign_in(response, request, run)
        return {"id": run["id"], "resumed": resumed}
    if settings.access()["codes_only"] and not is_admin(request):
        raise HTTPException(403, "This game is invite-only. Use the class code from your instructor, or request an invitation.")
    first, last = body.first_name.strip(), body.last_name.strip()
    if not (roster.valid_name(first) and roster.valid_name(last)):
        raise HTTPException(400, "Enter your first and last name (letters only), or use a class code from your instructor.")
    if body.course.strip() and not roster.valid_course(body.course):
        raise HTTPException(400, "Enter a course starting with a letter or number.")
    if not is_admin(request):
        access.throttle(request, "name-sign-in", limit=12)
    run = _blank_run(student=f"{first} {last}", course=body.course.strip())
    run.update(first_name=first, last_name=last)
    store.save(run)
    access.sign_in(response, request, run)
    return {"id": run["id"], "resumed": False}


def _start_with_code(code: dict) -> tuple[dict, bool]:
    """The invitation points to exactly one run, even on simultaneous first use."""
    run = store.load(code["run_id"])
    if run is not None:
        if run.get("access_code_id") != code["id"]:
            raise HTTPException(400, "This invitation is no longer active.")
        return run, True
    run = _blank_run(student=roster.participant_label(code), course=code["course"])
    run.update(id=code["run_id"], access_code_id=code["id"], offering=code["offering"], seat=code["seat"])
    try:
        store.save(run)
    except store.Conflict:
        existing = store.load(run["id"])
        if existing and existing.get("access_code_id") == code["id"]:
            return existing, True
        raise
    return run, False


def _blank_run(student: str, course: str) -> dict:
    """A new run at the start of the game. `student` is what the final screen and the instructor see."""
    return {"id": uuid.uuid4().hex, "student": student, "course": course, "started": time.time(),
            "fog_seed": secrets.randbits(128),
            "phase": "story", "state": game.new_run_state(), "quarters": [], "evidence": {}, "plan": None,
            "notebook": [], "chats": {}, "pre": None, "post": None,
            # Counterbalanced pre/post forms: half the runs see A first, half B first.
            "forms": {"pre": "A", "post": "B"} if secrets.randbits(1) else {"pre": "B", "post": "A"}}


@router.get("/api/runs/current")
def current_run(request: Request):
    run_id = access.authenticated_id(request)
    if run_id:
        try:
            return student_view(get_student_run(run_id, request))
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
    return None


class ResumeToken(BaseModel):
    token: str = Field(..., min_length=40, max_length=45)


@router.post("/api/runs/{run_id}/resume")
def resume(run_id: str, body: ResumeToken, request: Request, response: Response):
    access.throttle(request, "resume")
    run = get_run(run_id)
    access.consume_resume(run, body.token)
    access.sign_in(response, request, run)
    return student_view(run)


@router.post("/api/runs/{run_id}/resume-link")
def resume_link(run: dict = Depends(get_student_run)):
    return {"token": access.issue_resume(run)}


@router.post("/api/runs/{run_id}/exit")
def exit_run(response: Response, run: dict = Depends(get_student_run)):
    run["session_generation"] = run.get("session_generation", 0) + 1
    store.save(run)
    access.sign_out(response)
    return {"ok": True}


@router.get("/api/runs/{run_id}")
def get_run_view(run: dict = Depends(get_student_run)):
    """The run as the student may see it (hidden numbers removed)."""
    return student_view(run)


class Step(BaseModel):
    """The phase the browser wants to move to."""
    to: str


@router.post("/api/runs/{run_id}/phase")
def advance(body: Step, run: dict = Depends(get_student_run)):
    """Move past the intro or the practice round; every other phase change happens server-side."""
    if CLIENT_STEPS.get(run["phase"]) != body.to:
        raise HTTPException(400, "Not allowed")
    run["phase"] = body.to
    store.save(run)
    return student_view(run)


class CheckAnswers(BaseModel):
    answers: dict


@router.post("/api/runs/{run_id}/pre")
def submit_pre(body: CheckAnswers, run: dict = Depends(get_student_run)):
    """Score the warm-up (the run's first form) and open the practice round."""
    if run["phase"] != "pre":
        raise HTTPException(400, "Not in the warm-up.")
    form = game.check_forms(run)["pre"]
    run["pre"] = {"form": form, "answers": body.answers, "score": scoring.score_check(form, body.answers)}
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
def rate_card(card_id: str, body: Rating, run: dict = Depends(get_student_run)):
    """Record the student's call on one briefing-folder claim and return the expert's read."""
    card = next((c for c in EVIDENCE_CARDS if c["id"] == card_id), None)
    if not card or body.rating not in RATINGS:
        raise HTTPException(400, "Unknown card or rating")
    if run["phase"] != "investigate":
        raise HTTPException(400, "Not in the investigation.")
    if first := run["evidence"].get(card_id):
        return {"key": card["key"], "note": card["note"], "advisor": card["advisor"], "match": first["rating"] == card["key"]}
    run["evidence"][card_id] = {"rating": body.rating, "why": body.why}
    store.save(run)
    return {"key": card["key"], "note": card["note"], "advisor": card["advisor"], "match": body.rating == card["key"]}


class Plan(BaseModel):
    choice: str
    why: str = Field("", max_length=600)


@router.post("/api/runs/{run_id}/plan")
def submit_plan(body: Plan, run: dict = Depends(get_student_run)):
    """The opening plan. Needs every briefing card judged; starts Q1."""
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
def preview(threshold: float, team: int, run: dict = Depends(get_student_run)):
    """One fog night at this threshold and team size. Team capacity stays hidden until Marco has said it."""
    st = run["state"]
    p = game.preview(st["stack"], max(0.0, min(1.0, threshold)), st["fog_data"],
                     max(0, min(team, MAX_TEAM)), quarter_no(run), state=st)
    if "capacity_per_operator" not in known_numbers(run):
        for k in ("capacity", "stalls", "stalls_ok", "operators_needed_at_permit"):
            p[k] = None
    return p


@router.get("/api/runs/{run_id}/curves")
def curves(run: dict = Depends(get_student_run)):
    """The current precision-recall curve, plus the other sensor stacks once Dana has explained them."""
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
def play(body: Decision, run: dict = Depends(get_student_run)):
    """Play the next quarter. After Q4 the city audits the year and the debrief opens."""
    if run["phase"] != "quarter" or len(run["quarters"]) >= len(QUARTERS):
        raise HTTPException(400, "No quarter to play")
    if not _valid_decision(body):
        raise HTTPException(400, "Bad decision")
    if "fog_seed" not in run:
        run["fog_seed"] = secrets.randbits(128)
    record = game.play_quarter(run, body.model_dump())
    if len(run["quarters"]) == len(QUARTERS):
        run["audit"] = game.audit(run)
        run["phase"] = "debrief"
    store.save(run)
    shown = record if run["phase"] == "debrief" else game.visible(record)
    return {"quarter": shown, "view": student_view(run)}


@router.post("/api/runs/{run_id}/post")
def submit_post(body: CheckAnswers, run: dict = Depends(get_student_run)):
    """Score the post-check (the run's second form) and finish the run."""
    if run["phase"] != "post" or not game.complete_audit(run):
        raise HTTPException(400, "Finish all four quarters and the board debrief first.")
    form = game.check_forms(run)["post"]
    run["post"] = {"form": form, "answers": body.answers, "score": scoring.score_check(form, body.answers)}
    run["phase"] = "final"
    run["finished"] = time.time()
    store.save(run)
    return student_view(run)


@router.get("/api/runs/{run_id}/final")
def final(run: dict = Depends(get_student_run)):
    """The final screen students screenshot for Canvas."""
    if not game.completed(run):
        raise HTTPException(400, "Not finished")
    status = scoring.objective_status(run, debrief.rubric_average(run))
    qs = run["quarters"]
    deb = run.get("debrief", {})
    return {"code": completion_code(run["id"]), "student": student_label(run), "course": run.get("course", ""),
            "minutes": round((run["finished"] - run["started"]) / 60), "state": run["state"], "audit": run.get("audit"),
            "unflagged_true": sum(q["results"]["counts"]["fn"] for q in qs),
            "unflagged_seen": sum(_unflagged_seen(q) for q in qs),
            "stalls": sum(q["results"]["counts"]["stalls"] for q in qs),
            "facts_found": len(run.get("notebook", [])), "facts_total": sum(len(c["secrets"]) for c in CHARACTERS),
            "objectives": status["objectives"], "achievements": achievements.for_run(run), "verdict": deb.get("verdict"),
            "takeaway": next((t["text"] for t in reversed(deb.get("turns", [])) if t["role"] == "student"), ""),
            "pre": run["pre"]["score"] if run.get("pre") else None, "post": run["post"]["score"] if run.get("post") else None}


def _unflagged_seen(q: dict) -> int:
    """Unflagged hazards the student could see that quarter: all of them with replay review, else only close calls."""
    counts = q["results"]["counts"]
    return counts["fn"] if q["decision"]["measure"] == "replay" else counts["incidents"]

