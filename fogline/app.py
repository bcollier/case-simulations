"""FastAPI app for The Fog Line (single player)."""
import csv
import hashlib
import hmac
import io
import os
import time
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config, debrief, game, scoring, store
from .scenario import CHECK_ITEMS, EVIDENCE_CARDS, EXPERTS, INVESTMENTS, QUARTERS, STACKS

app = FastAPI(title="The Fog Line")
PUBLIC = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public")


def _get(run_id: str) -> dict:
    run = store.load(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


def _code(run_id: str) -> str:
    digest = hmac.new(config.CODE_SECRET.encode(), run_id.encode(), hashlib.sha256).hexdigest().upper()
    return f"FOG-{digest[:4]}-{digest[4:6]}"


@app.get("/api/scenario")
def scenario():
    return {"quarters": QUARTERS, "evidence": [{k: c[k] for k in ("id", "title", "source")} for c in EVIDENCE_CARDS],
            "experts": EXPERTS, "stacks": STACKS, "investments": INVESTMENTS,
            "pre": CHECK_ITEMS["A"], "post": CHECK_ITEMS["B"], "engine_ready": game.ENGINE_READY}


class NewRun(BaseModel):
    name: str = Field("", max_length=80)
    course: str = Field("", max_length=20)


@app.post("/api/runs")
def new_run(body: NewRun):
    run = {"id": uuid.uuid4().hex, "name": body.name.strip(), "course": body.course.strip(), "started": time.time(),
           "phase": "pre", "state": game.new_run_state(), "quarters": [], "evidence": {}, "stated_ratio": None,
           "pre": None, "post": None}
    store.save(run)
    return {"id": run["id"]}


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    run = _get(run_id)
    if run["phase"] in ("pre", "orientation", "evidence", "quarter"):
        # Hide true miss counts until the debrief reveal.
        run["quarters"] = [{**q, "results": {**q["results"], **{c: {k: v for k, v in q["results"][c].items() if k != "fn_true"}
                                                               for c in ("clear", "fog")}}} for q in run["quarters"]]
    return run


class CheckAnswers(BaseModel):
    answers: dict


@app.post("/api/runs/{run_id}/pre")
def submit_pre(run_id: str, body: CheckAnswers):
    run = _get(run_id)
    run["pre"] = {"answers": body.answers, "score": scoring.score_check("A", body.answers)}
    run["phase"] = "orientation"
    store.save(run)
    return {"ok": True}


class Evidence(BaseModel):
    ratings: dict
    stated_ratio: float = Field(..., gt=0, le=1000)
    stack: str


@app.post("/api/runs/{run_id}/evidence")
def submit_evidence(run_id: str, body: Evidence):
    run = _get(run_id)
    if body.stack not in STACKS:
        raise HTTPException(400, "Unknown stack")
    run["evidence"], run["stated_ratio"] = body.ratings, body.stated_ratio
    run["state"]["stack"] = body.stack
    run["phase"] = "quarter"
    store.save(run)
    return {"ok": True}


@app.get("/api/preview")
def preview(stack: str, condition: str, threshold: float, fog_data: int = 0, quarter: int = 1):
    hz = QUARTERS[max(0, min(quarter, 4) - 1)]["hazards_per_100k"][condition]
    out = game.counts_per_100k(stack, condition, threshold, fog_data, hz)
    out["implied_ratio"] = game.implied_ratio(stack, condition, threshold, fog_data, hz)
    return out


@app.get("/api/curve")
def curve(stack: str, condition: str, fog_data: int = 0):
    return game.curve(stack, condition, fog_data)


class Decision(BaseModel):
    clear_threshold: float = Field(..., ge=0, le=1)
    fog_threshold: float = Field(..., ge=0, le=1)
    invest: str
    telemetry: str
    expect_stage: str
    expect_text: str = Field("", max_length=600)


@app.post("/api/runs/{run_id}/quarter")
def play(run_id: str, body: Decision):
    run = _get(run_id)
    if len(run["quarters"]) >= len(QUARTERS):
        raise HTTPException(400, "All quarters played")
    if body.invest not in INVESTMENTS or body.telemetry not in ("airbag", "full"):
        raise HTTPException(400, "Bad decision")
    record = game.play_quarter(run, body.model_dump())
    if len(run["quarters"]) == len(QUARTERS) or run["state"]["cash"] < 0:
        run["phase"] = "debrief"
    store.save(run)
    # The student sees misses only as logged; the true count is revealed in the debrief.
    shown = {c: {k: v for k, v in record["results"][c].items() if k != "fn_true"} for c in ("clear", "fog")}
    return {"quarter": {**record, "results": {**record["results"], **shown}}, "state": run["state"], "phase": run["phase"]}


class Answer(BaseModel):
    answer: str = Field("", max_length=2000)


@app.post("/api/runs/{run_id}/debrief")
def debrief_step(run_id: str, body: Answer):
    run = _get(run_id)
    if run["phase"] != "debrief":
        raise HTTPException(400, "Not in debrief")
    deb = run.setdefault("debrief", {"turns": [], "scores": [], "verdict": None})
    if body.answer.strip():
        deb["turns"].append({"role": "student", "text": body.answer.strip()})
    turn = debrief.next_step(run)
    if turn["stage"] == "verdict":
        run["phase"] = "post"
    store.save(run)
    reveal = [{"name": q["name"], "fog_true": q["results"]["fog"]["fn_true"], "fog_logged": q["results"]["fog"]["fn_logged"],
               "clear_true": q["results"]["clear"]["fn_true"], "clear_logged": q["results"]["clear"]["fn_logged"]}
              for q in run["quarters"]]
    return {"turn": turn, "phase": run["phase"], "reveal": reveal}


@app.post("/api/runs/{run_id}/post")
def submit_post(run_id: str, body: CheckAnswers):
    run = _get(run_id)
    run["post"] = {"answers": body.answers, "score": scoring.score_check("B", body.answers)}
    run["phase"] = "final"
    run["finished"] = time.time()
    store.save(run)
    return {"ok": True}


@app.get("/api/runs/{run_id}/final")
def final(run_id: str):
    run = _get(run_id)
    if run["phase"] != "final":
        raise HTTPException(400, "Not finished")
    status = scoring.objective_status(run, debrief.rubric_average(run))
    last = run["quarters"][-1] if run["quarters"] else None
    return {"code": _code(run_id), "name": run.get("name", ""), "course": run.get("course", ""),
            "minutes": round((run["finished"] - run["started"]) / 60), "state": run["state"],
            "fog_ratio": last["implied_ratio"]["fog"] if last else None, "stated_ratio": run.get("stated_ratio"),
            "missed_true": sum(q["results"]["fog"]["fn_true"] + q["results"]["clear"]["fn_true"] for q in run["quarters"]),
            "missed_logged": sum(q["results"]["fog"]["fn_logged"] + q["results"]["clear"]["fn_logged"] for q in run["quarters"]),
            "objectives": status["objectives"], "verdict": run.get("debrief", {}).get("verdict"),
            "takeaway": next((t["text"] for t in reversed(run.get("debrief", {}).get("turns", [])) if t["role"] == "student"), ""),
            "pre": run["pre"]["score"] if run.get("pre") else None, "post": run["post"]["score"] if run.get("post") else None}


@app.get("/api/admin/export.csv", response_class=PlainTextResponse)
def export(key: str):
    if not config.ADMIN_KEY or not hmac.compare_digest(key, config.ADMIN_KEY):
        raise HTTPException(403, "Forbidden")
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["run_id", "course", "phase", "stated_ratio", "final_fog_ratio", "telemetry_full_quarters",
                "missed_true", "missed_logged", "pre_total", "post_total", "G1", "G2", "G3", "G4", "G5", "rubric_avg"])
    for run in store.all_runs():
        qs = run.get("quarters", [])
        st = scoring.objective_status(run, debrief.rubric_average(run))["measures"] if qs else {}
        w.writerow([run["id"], run.get("course"), run.get("phase"), run.get("stated_ratio"),
                    qs[-1]["implied_ratio"]["fog"] if qs else "",
                    sum(1 for q in qs if q["decision"]["telemetry"] == "full"),
                    sum(q["results"]["fog"]["fn_true"] + q["results"]["clear"]["fn_true"] for q in qs),
                    sum(q["results"]["fog"]["fn_logged"] + q["results"]["clear"]["fn_logged"] for q in qs),
                    (run.get("pre") or {}).get("score", {}).get("total"), (run.get("post") or {}).get("score", {}).get("total"),
                    *[st.get(g, {}).get("status", "") for g in ("G1", "G2", "G3", "G4", "G5")],
                    debrief.rubric_average(run)])
    return out.getvalue()


@app.get("/")
def index():
    page = os.path.join(PUBLIC, "index.html")
    if os.path.exists(page):
        return FileResponse(page)
    # On Vercel, public/ is served by the CDN, not bundled with this function.
    return RedirectResponse("/index.html")


if os.path.isdir(PUBLIC):
    app.mount("/", StaticFiles(directory=PUBLIC), name="public")
