"""FastAPI app for The Fog Line (single player)."""
import csv
import hashlib
import hmac
import io
import os
import re
import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import characters, config, debrief, engine, game, mentor, scoring, speech, store, usage
from .scenario import (CHARACTERS, CHECK_ITEMS, EVIDENCE_CARDS, EXAMPLE_CARD, GREETINGS, MENTOR_VOICE_ID, INVESTMENTS, LEADS, LEVERS, MEASURES, OPENING_PLAN,
                       PERMIT, QUARTERS, STACKS, STAGES)

app = FastAPI(title="The Fog Line")
PUBLIC = os.path.join(os.path.dirname(os.path.dirname(__file__)), "public")
PHASES = ["story", "pre", "briefing", "investigate", "quarter", "debrief", "post", "final"]
CLIENT_STEPS = {"story": "pre", "briefing": "investigate"}   # transitions the client may request


def _get(run_id: str) -> dict:
    if not re.fullmatch(r"[0-9a-f]{32}", run_id):
        raise HTTPException(404, "Run not found")
    run = store.load(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


def _code(run_id: str) -> str:
    digest = hmac.new(config.CODE_SECRET.encode(), run_id.encode(), hashlib.sha256).hexdigest().upper()
    return f"FOG-{digest[:4]}-{digest[4:6]}"


def _quarter_no(run: dict) -> int:
    return min(len(run["quarters"]) + 1, len(QUARTERS))


def known_numbers(run: dict) -> dict:
    """Numbers the student has uncovered by interviewing; the decision screen shows only these."""
    nb, q = set(run.get("notebook", [])), QUARTERS[_quarter_no(run) - 1]
    out = {}
    if "op_capacity" in nb:
        out["capacity_per_operator"] = engine.FLAGS_PER_OPERATOR_NIGHT
    if "op_cost" in nb:
        out["operator_cost"] = engine.OPERATOR_COST
    if "radar_price" in nb:
        out["radar_per_car"] = engine.RETROFIT_PER_CAR["radar"]
    if "lidar_price_drop" in nb:
        out["lidar_per_car"] = q["lidar_price_per_car"]
    if "lidar_downtime" in nb:
        out["lidar_downtime"] = engine.RETROFIT_DOWNTIME
    if "pause_cost" in nb:
        out["pause_per_car_night"] = engine.FOG_NIGHT_REVENUE_PER_CAR
    if "sensor_effect" in nb:
        out["sensor_compare"] = True
    if "incident_undercount" in nb:
        out["incident_share"] = engine.INCIDENT_SHARE
    if "audit_method" in nb:
        out["audit_counts_replays"] = True
    if "label_data" in nb:
        out["label_needs_fog"] = True
    if "pause_rule" in nb:
        out["pause_q4_clear_only"] = True
    return out


def _view(run: dict) -> dict:
    """The run as the student may see it: hidden numbers stay hidden until the audit."""
    v = {k: run.get(k) for k in ("id", "andrew_id", "course", "phase", "state", "evidence", "plan", "notebook", "debrief", "audit")}
    hide = run["phase"] in ("story", "pre", "briefing", "investigate", "quarter")
    v["quarters"] = [game.visible(q) if hide else q for q in run["quarters"]]
    v["chats"] = run.get("chats", {})
    v["mentor"] = run.get("mentor", [])
    v["notes"] = characters.notebook_entries(run)
    v["leads"] = characters.open_leads(run, 0 if run["phase"] in ("story", "pre", "briefing", "investigate") else _quarter_no(run))
    v["known"] = known_numbers(run)
    return v


@app.get("/api/scenario")
def scenario():
    return {"quarters": QUARTERS, "permit": PERMIT, "stacks": STACKS, "levers": LEVERS, "investments": INVESTMENTS,
            "measures": MEASURES, "stages": STAGES, "opening_plan": OPENING_PLAN, "leads": LEADS,
            "evidence": [{k: c[k] for k in ("id", "title", "source", "advisor", "who", "counts", "conditions")} for c in EVIDENCE_CARDS],
            "evidence_example": EXAMPLE_CARD,
            "characters": [{k: c[k] for k in ("id", "name", "role", "org", "avatar")} | {"voice": bool(c["voice_id"])}
                           for c in CHARACTERS],
            "voice_enabled": speech.available() and any(c["voice_id"] for c in CHARACTERS),
            "mentor_voice": speech.available() and bool(MENTOR_VOICE_ID),
            "pre": CHECK_ITEMS["A"], "post": CHECK_ITEMS["B"], "engine_ready": game.ENGINE_READY,
            "constants": {"fleet": engine.FLEET, "lookalikes_per_hazard": engine.LOOKALIKES_PER_HAZARD,
                          "replay_cost": engine.REPLAY_COST, "label_cost": engine.LABEL_COST}}


class NewRun(BaseModel):
    andrew_id: str = Field(..., min_length=2, max_length=20)
    course: str = Field("", max_length=20)


@app.post("/api/runs")
def new_run(body: NewRun):
    aid = body.andrew_id.strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9]{1,19}", aid):
        raise HTTPException(400, "Enter your Andrew ID (letters and numbers, no @andrew.cmu.edu)")
    run = {"id": uuid.uuid4().hex, "andrew_id": aid, "course": body.course.strip(), "started": time.time(),
           "phase": "story", "state": game.new_run_state(), "quarters": [], "evidence": {}, "plan": None,
           "notebook": [], "chats": {}, "pre": None, "post": None}
    store.save(run)
    return {"id": run["id"]}


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    return _view(_get(run_id))


class Step(BaseModel):
    to: str


@app.post("/api/runs/{run_id}/phase")
def advance(run_id: str, body: Step):
    run = _get(run_id)
    if CLIENT_STEPS.get(run["phase"]) != body.to:
        raise HTTPException(400, "Not allowed")
    run["phase"] = body.to
    store.save(run)
    return _view(run)


class CheckAnswers(BaseModel):
    answers: dict


@app.post("/api/runs/{run_id}/pre")
def submit_pre(run_id: str, body: CheckAnswers):
    run = _get(run_id)
    run["pre"] = {"answers": body.answers, "score": scoring.score_check("A", body.answers)}
    run["phase"] = "briefing"
    store.save(run)
    return _view(run)


class Rating(BaseModel):
    rating: str
    why: str = Field("", max_length=400)


@app.post("/api/runs/{run_id}/evidence/{card_id}")
def rate_card(run_id: str, card_id: str, body: Rating):
    run = _get(run_id)
    card = next((c for c in EVIDENCE_CARDS if c["id"] == card_id), None)
    if not card or body.rating not in ("rely", "caution", "set_aside"):
        raise HTTPException(400, "Unknown card or rating")
    run["evidence"][card_id] = {"rating": body.rating, "why": body.why}
    store.save(run)
    return {"key": card["key"], "note": card["note"], "advisor": card["advisor"], "match": body.rating == card["key"]}


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)


@app.post("/api/runs/{run_id}/chat/{cid}")
def chat(run_id: str, cid: str, body: ChatIn):
    run = _get(run_id)
    if cid not in characters.BY_ID:
        raise HTTPException(404, "Unknown character")
    if run["phase"] not in ("investigate", "quarter"):
        raise HTTPException(400, "Interviews are open during the investigation and the quarters")
    out = characters.chat(run, cid, body.message.strip())
    store.save(run)
    return {**out, "index": len(run["chats"][cid]) - 1, "view": _view(run)}


@app.post("/api/runs/{run_id}/greet/{cid}")
def greet(run_id: str, cid: str):
    """First time a student opens an interview: the character (or Sam) speaks first with a recorded greeting."""
    run = _get(run_id)
    if cid not in GREETINGS:
        raise HTTPException(404, "Unknown character")
    history = run.setdefault("mentor", []) if cid == "mentor" else run.setdefault("chats", {}).setdefault(cid, [])
    if history:
        return {"greeted": False, "view": _view(run)}
    n = int(uuid.uuid4().int % len(GREETINGS[cid]))
    history.append({"role": "mentor" if cid == "mentor" else "character", "text": GREETINGS[cid][n], "revealed": [], "greeting": n})
    store.save(run)
    return {"greeted": True, "audio": f"/audio/greet-{cid}-{n}.mp3", "view": _view(run)}


@app.get("/api/runs/{run_id}/chat/{cid}/audio")
def chat_audio(run_id: str, cid: str, i: int):
    run = _get(run_id)
    turns = run.get("chats", {}).get(cid, [])
    if cid not in characters.BY_ID or not (0 <= i < len(turns)) or turns[i]["role"] != "character":
        raise HTTPException(404, "No such reply")
    try:
        audio = speech.tts(characters.BY_ID[cid]["voice_id"], turns[i]["text"], run, f"tts:{cid}")
    except speech.SpeechError as e:
        store.save(run)
        raise HTTPException(503, str(e))
    store.save(run)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=3600"})


@app.get("/api/runs/{run_id}/mentor/audio")
def mentor_audio(run_id: str, i: int):
    run = _get(run_id)
    turns = run.get("mentor", [])
    if not (0 <= i < len(turns)) or turns[i]["role"] != "mentor":
        raise HTTPException(404, "No such reply")
    try:
        audio = speech.tts(MENTOR_VOICE_ID, turns[i]["text"], run, "tts:mentor")
    except speech.SpeechError as e:
        store.save(run)
        raise HTTPException(503, str(e))
    store.save(run)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=3600"})


@app.post("/api/runs/{run_id}/stt")
async def transcribe(run_id: str, request: Request):
    run = _get(run_id)
    audio = await request.body()
    if not audio:
        raise HTTPException(400, "No audio")
    try:
        text = speech.stt(audio, request.headers.get("content-type", ""), run)
    except speech.SpeechError as e:
        store.save(run)
        raise HTTPException(503, str(e))
    store.save(run)
    return {"text": text}


class MentorIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)
    screen: str = Field("", max_length=400)


@app.post("/api/runs/{run_id}/mentor")
def ask_mentor(run_id: str, body: MentorIn):
    run = _get(run_id)
    reply = mentor.ask(run, body.message.strip(), body.screen)
    store.save(run)
    return {"reply": reply}


class Plan(BaseModel):
    choice: str
    why: str = Field("", max_length=600)


@app.post("/api/runs/{run_id}/plan")
def submit_plan(run_id: str, body: Plan):
    run = _get(run_id)
    if run["phase"] != "investigate" or body.choice not in OPENING_PLAN["options"]:
        raise HTTPException(400, "Bad plan")
    if len(run["evidence"]) < len(EVIDENCE_CARDS):
        raise HTTPException(400, "Rate every card in the briefing folder first")
    run["plan"] = {"choice": body.choice, "why": body.why}
    run["phase"] = "quarter"
    store.save(run)
    return _view(run)


@app.get("/api/runs/{run_id}/preview")
def preview(run_id: str, threshold: float, team: int):
    run = _get(run_id)
    st, known = run["state"], known_numbers(run)
    p = game.preview(st["stack"], max(0.0, min(1.0, threshold)), st["fog_data"], max(0, min(team, 20)), _quarter_no(run))
    if "capacity_per_operator" not in known:
        for k in ("capacity", "stalls", "operators_needed_at_permit"):
            p[k] = None
    return p


@app.get("/api/runs/{run_id}/curves")
def curves(run_id: str):
    run = _get(run_id)
    st = run["state"]
    out = {"current": {"stack": st["stack"], "points": game.curve(st["stack"], st["fog_data"])}}
    if known_numbers(run).get("sensor_compare"):
        out["compare"] = [{"stack": s, "points": game.curve(s, st["fog_data"])} for s in ("vision", "hybrid", "fusion") if s != st["stack"]]
    return out


@app.get("/api/distributions")
def distributions(stack: str = "vision", fog_data: int = 0):
    if stack not in STACKS:
        raise HTTPException(400, "Unknown stack")
    return game.distributions(stack, max(0, min(fog_data, engine.FOG_DATA_MAX)))


class Decision(BaseModel):
    threshold: float = Field(..., ge=0, le=1)
    team: int = Field(..., ge=0, le=20)
    fog_service: str
    invest: str
    measure: str
    main_lever: str
    main_stage: str
    note: str = Field("", max_length=600)


@app.post("/api/runs/{run_id}/quarter")
def play(run_id: str, body: Decision):
    run = _get(run_id)
    if run["phase"] != "quarter" or len(run["quarters"]) >= len(QUARTERS):
        raise HTTPException(400, "No quarter to play")
    if body.invest not in INVESTMENTS or body.measure not in MEASURES or body.fog_service not in ("operate", "pause") \
            or body.main_lever not in LEVERS or body.main_stage not in STAGES:
        raise HTTPException(400, "Bad decision")
    record = game.play_quarter(run, body.model_dump())
    if len(run["quarters"]) == len(QUARTERS):
        run["audit"] = game.audit(run)
        run["phase"] = "debrief"
    store.save(run)
    shown = record if run["phase"] == "debrief" else game.visible(record)
    return {"quarter": shown, "view": _view(run)}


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
    return {"turn": turn, "phase": run["phase"], "view": _view(run)}


@app.post("/api/runs/{run_id}/post")
def submit_post(run_id: str, body: CheckAnswers):
    run = _get(run_id)
    run["post"] = {"answers": body.answers, "score": scoring.score_check("B", body.answers)}
    run["phase"] = "final"
    run["finished"] = time.time()
    store.save(run)
    return _view(run)


@app.get("/api/runs/{run_id}/final")
def final(run_id: str):
    run = _get(run_id)
    if run["phase"] != "final":
        raise HTTPException(400, "Not finished")
    status = scoring.objective_status(run, debrief.rubric_average(run))
    qs = run["quarters"]
    return {"code": _code(run_id), "andrew_id": run.get("andrew_id", ""), "course": run.get("course", ""),
            "minutes": round((run["finished"] - run["started"]) / 60), "state": run["state"], "audit": run.get("audit"),
            "unflagged_true": sum(q["results"]["counts"]["fn"] for q in qs),
            "unflagged_seen": sum(q["results"]["counts"]["fn"] if q["decision"]["measure"] == "replay" else q["results"]["counts"]["incidents"] for q in qs),
            "stalls": sum(q["results"]["counts"]["stalls"] for q in qs),
            "facts_found": len(run.get("notebook", [])), "facts_total": sum(len(c["secrets"]) for c in CHARACTERS),
            "objectives": status["objectives"], "verdict": run.get("debrief", {}).get("verdict"),
            "takeaway": next((t["text"] for t in reversed(run.get("debrief", {}).get("turns", [])) if t["role"] == "student"), ""),
            "pre": run["pre"]["score"] if run.get("pre") else None, "post": run["post"]["score"] if run.get("post") else None}


def _admin(request: Request, key: str = ""):
    given = request.headers.get("x-admin-key") or key
    if not config.ADMIN_KEY or not hmac.compare_digest(given.encode(), config.ADMIN_KEY.encode()):
        raise HTTPException(403, "Forbidden")


def _cost(run: dict) -> float:
    return round(sum(c.get("cost", 0) for c in run.get("api_log", [])), 4)


@app.get("/api/admin/summary")
def admin_summary(request: Request):
    _admin(request)
    runs = [r for r in store.all_runs() if "andrew_id" in r]
    calls = [{**c, "run": r["id"][:8]} for r in runs for c in r.get("api_log", [])]
    by = {}
    for c in calls:
        k = (c["vendor"], c["purpose"].split(":")[0], c["model"])
        b = by.setdefault(k, {"vendor": k[0], "purpose": k[1], "model": k[2], "calls": 0, "errors": 0, "cost": 0.0,
                              "input_tokens": 0, "output_tokens": 0, "characters": 0, "ms": 0})
        b["calls"] += 1
        b["errors"] += 0 if c["status"] in ("ok", "end_turn", "max_tokens", "refusal") else 1
        b["cost"] += c.get("cost", 0)
        b["ms"] += c.get("ms", 0)
        for f in ("input_tokens", "output_tokens", "characters"):
            b[f] += c.get(f, 0) or 0
    for b in by.values():
        b["cost"], b["avg_ms"] = round(b["cost"], 4), round(b.pop("ms") / max(b["calls"], 1))
    table = []
    for r in sorted(runs, key=lambda r: r.get("started", 0), reverse=True):
        table.append({"id": r["id"], "andrew_id": r.get("andrew_id"), "course": r.get("course"), "phase": r.get("phase"),
                      "started": r.get("started"), "minutes": round(((r.get("finished") or r.get("updated") or r.get("started", 0)) - r.get("started", 0)) / 60),
                      "quarters": len(r.get("quarters", [])), "facts": len(r.get("notebook", [])),
                      "permit": (r.get("audit") or {}).get("label", ""), "calls": len(r.get("api_log", [])), "cost": _cost(r)})
    return {"runs": table, "by_purpose": sorted(by.values(), key=lambda b: -b["cost"]),
            "total_cost": round(sum(b["cost"] for b in by.values()), 4), "total_calls": len(calls),
            "recent": sorted(calls, key=lambda c: -c["t"])[:150],
            "prices": {"anthropic_per_million": {m: {"input": p[0], "output": p[1]} for m, p in usage.ANTHROPIC_PRICES.items()}}}


@app.get("/api/admin/runs/{run_id}")
def admin_run(run_id: str, request: Request):
    """Everything said in one run: interviews, mentor and the board debrief."""
    _admin(request)
    run = _get(run_id)
    return {"id": run["id"], "andrew_id": run.get("andrew_id"), "course": run.get("course"), "phase": run.get("phase"),
            "plan": run.get("plan"), "evidence": run.get("evidence"), "notebook": characters.notebook_entries(run),
            "chats": {characters.BY_ID[c]["name"]: t for c, t in run.get("chats", {}).items() if c in characters.BY_ID},
            "mentor": run.get("mentor", []), "debrief": (run.get("debrief") or {}).get("turns", []),
            "verdict": (run.get("debrief") or {}).get("verdict"), "notes": [q["decision"].get("note", "") for q in run.get("quarters", [])]}


@app.get("/api/admin/export.csv", response_class=PlainTextResponse)
def export(request: Request, key: str = ""):
    _admin(request, key)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["run_id", "andrew_id", "course", "phase", "plan", "facts_found", "permit_outcome", "final_cash", "final_rating",
                "replay_quarters", "unflagged_true", "stalls", "pre_total", "post_total", "G1", "G2", "G3", "G4", "rubric_avg",
                "completion_code", "api_calls", "api_cost_usd"])
    for run in store.all_runs():
        qs = run.get("quarters", [])
        if "andrew_id" not in run:
            continue  # runs from before the redesign
        st = scoring.objective_status(run, debrief.rubric_average(run))["measures"] if qs else {}
        w.writerow([run["id"], run.get("andrew_id", run.get("name", "")), run.get("course"), run.get("phase"),
                    (run.get("plan") or {}).get("choice", ""), len(run.get("notebook", [])),
                    (run.get("audit") or {}).get("outcome", ""), run["state"].get("cash"), run["state"].get("rider_rating"),
                    sum(1 for q in qs if q["decision"].get("measure") == "replay"),
                    sum((q["results"].get("counts") or {}).get("fn", 0) or 0 for q in qs),
                    sum((q["results"].get("counts") or {}).get("stalls", 0) or 0 for q in qs),
                    (run.get("pre") or {}).get("score", {}).get("total"), (run.get("post") or {}).get("score", {}).get("total"),
                    *[st.get(g, {}).get("status", "") for g in ("G1", "G2", "G3", "G4")],
                    debrief.rubric_average(run), _code(run["id"]) if run.get("phase") == "final" else "",
                    len(run.get("api_log", [])), _cost(run)])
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
