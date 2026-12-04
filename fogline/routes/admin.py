"""The instructor dashboard. Every route needs the X-Admin-Key header."""
import csv
import io

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .. import access, analytics, budget, calllog, characters, debrief, game, mentor, roster, scoring, settings, store, usage
from ..scenario import FACT_LABELS, GREETINGS
from ..views import completion_code, student_label
from .common import get_run, is_admin

router = APIRouter()

OK_STATUSES = ("ok", "end_turn", "max_tokens", "refusal")   # API call outcomes that aren't errors
RECENT_CALLS = 150   # newest calls listed on the dashboard
CSV_HEADER = ["run_id", "student", "class_code", "course", "phase", "plan", "facts_found", "permit_outcome", "final_cash", "final_rating",
              "replay_quarters", "unflagged_true", "stalls", "pre_total", "post_total", "G1", "G2", "G3", "G4", "rubric_avg",
              "completion_code", "api_calls", "api_cost_usd"]


def require_admin(request: Request) -> None:
    """403 unless the request carries the admin key. With no key configured, the dashboard stays closed."""
    if not is_admin(request):
        raise HTTPException(403, "Forbidden")


def run_cost(run: dict) -> float:
    """Estimated dollars spent on paid APIs for one run."""
    return round(sum(c.get("cost", 0) for c in run.get("api_log", [])), 4)


def _current_runs() -> list:
    """Runs from the current design (runs from before the redesign have neither a student label nor an Andrew ID)."""
    return budget.add_to_reports([r for r in store.all_runs() if "student" in r or "andrew_id" in r])


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def _cost_by_purpose(calls: list) -> list:
    """Calls, errors, tokens, characters, cost and average latency per (vendor, purpose, model), costliest first."""
    groups = {}
    for c in calls:
        key = (c["vendor"], c["purpose"].split(":")[0], c["model"])
        g = groups.setdefault(key, {"vendor": key[0], "purpose": key[1], "model": key[2], "calls": 0, "errors": 0,
                                    "cost": 0.0, "input_tokens": 0, "output_tokens": 0, "characters": 0, "ms": 0})
        g["calls"] += 1
        g["errors"] += 0 if c["status"] in OK_STATUSES else 1
        g["cost"] += c.get("cost", 0)
        g["ms"] += c.get("ms", 0)
        for field in ("input_tokens", "output_tokens", "characters"):
            g[field] += c.get(field, 0) or 0
    for g in groups.values():
        g["cost"], g["avg_ms"] = round(g["cost"], 4), round(g.pop("ms") / max(g["calls"], 1))
    return sorted(groups.values(), key=lambda g: -g["cost"])


def _run_row(r: dict) -> dict:
    """One line of the runs table."""
    ended = r.get("finished") or r.get("updated") or r.get("started", 0)
    phase = "incomplete" if r.get("phase") == "final" and not game.completed(r) else r.get("phase")
    return {"id": r["id"], "student": student_label(r), "course": r.get("course"), "phase": phase,
            "started": r.get("started"), "minutes": round((ended - r.get("started", 0)) / 60),
            "quarters": len(r.get("quarters", [])), "facts": len(r.get("notebook", [])),
            "permit": (r.get("audit") or {}).get("label", ""), "calls": len(r.get("api_log", [])), "cost": run_cost(r)}


@router.get("/api/admin/summary")
def admin_summary(request: Request):
    """Runs, cost by purpose, totals, the most recent calls and the price list used for estimates."""
    require_admin(request)
    runs = _current_runs()
    calls = [{**c, "run": r["id"][:8]} for r in runs for c in r.get("api_log", [])]
    by_purpose = _cost_by_purpose(calls)
    return {"runs": [_run_row(r) for r in sorted(runs, key=lambda r: r.get("started", 0), reverse=True)],
            "by_purpose": by_purpose,
            "total_cost": round(sum(g["cost"] for g in by_purpose), 4), "total_calls": len(calls),
            "recent": sorted(calls, key=lambda c: -c["t"])[:RECENT_CALLS],
            "prices": {"anthropic_per_million": {m: {"input": p[0], "output": p[1]} for m, p in usage.ANTHROPIC_PRICES.items()}}}


@router.get("/api/admin/calls/{call_id}")
def call_details(call_id: str, request: Request):
    """What one API call sent and what came back, as plain text for the dashboard's popup."""
    require_admin(request)
    doc = calllog.load(call_id)
    if not doc:
        raise HTTPException(404, "The full text of this call wasn't saved. Calls made before this feature was added kept only cost and tokens.")
    return calllog.as_text(doc)


# ---------------------------------------------------------------------------
# Class analytics
# ---------------------------------------------------------------------------

@router.get("/api/admin/analytics")
def class_analytics(request: Request, source: str = "real", course: str = "", semester: str = ""):
    """Learning gains, time, completion, outcomes, decisions, investigation, rubric and cost.
    source=real uses students' runs; source=sample uses made-up classes that are generated in
    memory and never stored, so they can't mix into real results or costs."""
    require_admin(request)
    if source not in ("real", "sample"):
        raise HTTPException(400, "source must be real or sample")
    runs = list(analytics.sample_runs()) if source == "sample" else _current_runs()
    return analytics.report(runs, source, course, semester)


# ---------------------------------------------------------------------------
# One run's conversations
# ---------------------------------------------------------------------------

@router.get("/api/admin/runs/{run_id}")
def admin_run(run_id: str, request: Request):
    """Everything said in one run: interviews, mentor and the board debrief."""
    require_admin(request)
    run = get_run(run_id)
    deb = run.get("debrief") or {}
    return {"id": run["id"], "student": student_label(run), "course": run.get("course"), "phase": run.get("phase"),
            "uses_class_code": bool(run.get("access_code_id") or run.get("class_code")),
            "plan": run.get("plan"), "evidence": run.get("evidence"), "notebook": characters.notebook_entries(run),
            "chats": {characters.BY_ID[c]["name"]: t for c, t in run.get("chats", {}).items() if c in characters.BY_ID},
            "mentor": run.get("mentor", []), "debrief": deb.get("turns", []),
            "verdict": deb.get("verdict"), "notes": [q["decision"].get("note", "") for q in run.get("quarters", [])]}


# ---------------------------------------------------------------------------
# Class CSV
# ---------------------------------------------------------------------------

def _csv_row(run: dict) -> list:
    """One student's run as a CSV row (see CSV_HEADER)."""
    qs = run.get("quarters", [])
    measures = scoring.objective_status(run, debrief.rubric_average(run))["measures"] if qs else {}
    counts = [q["results"].get("counts") or {} for q in qs]
    return [run["id"], student_label(run), "", run.get("course"), run.get("phase"),
            (run.get("plan") or {}).get("choice", ""), len(run.get("notebook", [])),
            (run.get("audit") or {}).get("outcome", ""), run["state"].get("cash"), run["state"].get("rider_rating"),
            sum(1 for q in qs if game.used_replay(q)),
            sum(c.get("fn", 0) or 0 for c in counts), sum(c.get("stalls", 0) or 0 for c in counts),
            (run.get("pre") or {}).get("score", {}).get("total"), (run.get("post") or {}).get("score", {}).get("total"),
            *[measures.get(g, {}).get("status", "") for g in ("G1", "G2", "G3", "G4")],
            debrief.rubric_average(run), completion_code(run["id"]) if game.completed(run) else "",
            len(run.get("api_log", [])), run_cost(run)]


@router.get("/api/admin/export.csv", response_class=PlainTextResponse)
def export(request: Request):
    """The class CSV: one row per run from the current design."""
    require_admin(request)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(CSV_HEADER)
    for run in _current_runs():
        writer.writerow(_spreadsheet_text(cell) for cell in _csv_row(run))
    return out.getvalue()


def _spreadsheet_text(cell):
    """Preserve numeric cells and neutralize formula prefixes on imported text."""
    if isinstance(cell, str) and (cell.startswith(("\t", "\r", "\n")) or
                                 cell.lstrip().startswith(tuple("=+-@＝＋－＠"))):
        return "[text] " + cell
    return cell


# ---------------------------------------------------------------------------
# Class codes
# ---------------------------------------------------------------------------

class CodeRequest(BaseModel):
    course: str = Field(..., min_length=1, max_length=20)
    count: int = Field(..., ge=1, le=roster.MAX_CLASS_SIZE)


@router.post("/api/admin/codes")
def make_codes(body: CodeRequest, request: Request):
    """One code and invite link per student. The instructor keeps the list of who gets which code."""
    require_admin(request)
    try:
        codes = roster.issue_codes(body.course, body.count)
    except ValueError as e:
        raise HTTPException(400, str(e))
    base = str(request.base_url).rstrip("/")
    return {"course": body.course.strip(),
            "codes": [{"seat": doc["seat"], "participant": roster.participant_label(doc),
                       "code": code, "link": f"{base}/#code={code}"} for code, doc in codes]}


class RevokeCode(BaseModel):
    code: str = Field(..., max_length=40)


@router.post("/api/admin/codes/revoke")
def revoke_code(body: RevokeCode, request: Request):
    require_admin(request)
    code = roster.find_code(body.code)
    if not code:
        raise HTTPException(404, "No such invitation.")
    if not code.get("revoked"):
        code["revoked"] = True
        store.save(code)
    return {"ok": True}


@router.post("/api/admin/runs/{run_id}/replacement-code")
def replace_code(run_id: str, request: Request):
    require_admin(request)
    run = get_run(run_id)
    if not (run.get("class_code") or run.get("access_code_id")):
        raise HTTPException(400, "This run did not use a class code.")
    seat = run.get("seat") or 1
    code, doc = roster.replacement_code(run.get("course") or "Guest", run_id, seat)
    store.save(doc)
    run["access_code_id"] = doc["id"]
    run["session_generation"] = run.get("session_generation", 0) + 1
    run.pop("resume", None)
    if run.pop("class_code", None):
        run["student"] = roster.participant_label(doc)
    store.save(run)
    base = str(request.base_url).rstrip("/")
    return {"code": code, "link": f"{base}/#code={code}"}


@router.post("/api/admin/runs/{run_id}/recovery-link")
def recovery_link(run_id: str, request: Request):
    """Issue a one-time recovery link for a named run the instructor has identified."""
    require_admin(request)
    run = get_run(run_id)
    if run.get("access_code_id") or run.get("class_code"):
        raise HTTPException(400, "Use the replacement class-code action for this run.")
    token = access.issue_resume(run)
    base = str(request.base_url).rstrip("/")
    return {"link": f"{base}/#resume={run_id}.{token}"}


# ---------------------------------------------------------------------------
# AI model settings
# ---------------------------------------------------------------------------

@router.get("/api/admin/prompts")
def prompts(request: Request):
    """Everything each AI character is told, for reading on the instructor screen (not editable).
    The interview prompt is shown as it is for a student who hasn't learned anything yet; during
    a game, the 'already learned' section fills in from that student's notes."""
    require_admin(request)
    sample = {"notebook": [], "chats": {}}
    people = [{"id": c["id"], "name": c["name"], "role": c["role"], "org": c["org"], "origin": c["origin"],
               "voice": c.get("voice_name", c["voice_id"]), "persona": c["persona"], "facts": c["facts"],
               "secrets": [{"id": k, "label": FACT_LABELS.get(k, k), "text": v} for k, v in c["secrets"].items()],
               "greetings": GREETINGS.get(c["id"], []), "prompt": characters.system_prompt(c, sample)}
              for c in characters.CHARACTERS]
    return {"characters": people,
            "mentor": {"prompt": mentor.SYSTEM, "greetings": GREETINGS.get("mentor", []),
                       "note": "Each question also carries a short summary of where the student is (phase, numbers, last quarter)."},
            "board": {"prompt": debrief.SYSTEM, "note": "Each turn also carries the student's run: plans, results and notes."},
            "models": settings.get()}


@router.get("/api/admin/access")
def get_access(request: Request):
    """Who may play, the daily AI spending limit, and today's spending."""
    require_admin(request)
    return {**settings.access(), **budget.status()}


@router.post("/api/admin/access")
def save_access(body: dict, request: Request):
    """Change who may play and the daily limit; returns the new rules and today's spending."""
    require_admin(request)
    try:
        settings.save_access(body)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    budget.clear_cache()
    return {**settings.access(), **budget.status()}


@router.get("/api/admin/settings")
def get_settings(request: Request):
    """Which model does each AI job, the choices, and their prices."""
    require_admin(request)
    return settings.describe()


@router.post("/api/admin/settings")
def save_settings(body: dict, request: Request):
    """Change one or more jobs' models. Applies to every student within a few seconds."""
    require_admin(request)
    try:
        settings.save({k: str(v) for k, v in body.items()})
    except ValueError as e:
        raise HTTPException(400, str(e))
    return settings.describe()

