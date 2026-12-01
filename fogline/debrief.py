"""AI board debrief. Plain httpx to the Claude Messages API (same pattern as
Faculty Twin: no SDK, small Vercel bundle, server-side refusal fallbacks).

Sequence (code-controlled, not model-controlled):
    summary + question 1 -> follow-up -> question 2 -> follow-up -> verdict + rubric
The model sees only the run (decisions, results, logs); never the student's name.
"""
import json

import httpx

from . import config
from .scenario import DEBRIEF_QUESTION_TYPES

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
TIMEOUT = httpx.Timeout(60.0, connect=5.0)

SYSTEM = f"""You are the board of Confluence Mobility, a fictional Pittsburgh robotaxi startup, debriefing a business-school student who just ran the company for four quarters in a simulation built on a Tesla vs. Waymo teaching case.

The core lesson: the car's pedestrian detector is a classifier. Its braking threshold trades phantom brakes (false positives) against missed pedestrians (false negatives); investing in sensors or rare-case data raises the precision-recall curve, while a threshold only moves along it. Airbag-only logging counts about 18% of missed pedestrians, so a dashboard can look safe when it is not.

Rules for every question you ask:
- Grounded: name the student's own quarter, number, threshold, vote or log line.
- Open: never a yes/no or A-or-B question. Ask what, why, who, design, rewrite.
- Another seat: often ask them to answer as someone they were not (rider, city council member, rival, investor).
- Push once: a follow-up targets the weakest part of their last answer.
- Carry it out: connect to AI products beyond cars when it fits.
Keep each message under 90 words. Plain, direct language. No praise padding.

Question types you can choose from:
{json.dumps(DEBRIEF_QUESTION_TYPES, indent=1)}

Rubric for scoring an answer (0-2 each, total 0-6):
- evidence: 2 cites specific numbers from their run or the case and judges how trustworthy they are; 1 cites evidence without judging it; 0 none.
- tradeoff: 2 names both error types, who bears each, and the ratio they chose; 1 names the trade-off generally; 0 one-sided.
- change_mind: 2 states a specific result that would reverse the decision; 1 vague; 0 none."""

STEP_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "question_type": {"type": "string", "enum": list(DEBRIEF_QUESTION_TYPES) + ["none"]},
        "scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "answer_index": {"type": "integer"},
                    "evidence": {"type": "integer"}, "tradeoff": {"type": "integer"}, "change_mind": {"type": "integer"},
                    "quote": {"type": "string"},
                },
                "required": ["answer_index", "evidence", "tradeoff", "change_mind", "quote"],
                "additionalProperties": False,
            },
        },
        "verdict": {"type": "string"},
    },
    "required": ["text", "question_type", "scores", "verdict"],
    "additionalProperties": False,
}

PLAN = ["summary_q1", "followup", "q2", "followup", "verdict"]


def run_facts(run: dict) -> str:
    """Everything the board may know about the run. No names."""
    lines = [f"Stated before Q1: 1 missed pedestrian = {run.get('stated_ratio')} phantom brakes.",
             f"Starting stack: {run['quarters'][0]['before']['stack'] if run['quarters'] else run['state']['stack']}."]
    for q in run["quarters"]:
        d, r = q["decision"], q["results"]
        lines.append(
            f"{q['name']}: stack {q['before']['stack']}; clear threshold {d['clear_threshold']:.2f}, fog threshold {d['fog_threshold']:.2f} "
            f"(implied fog ratio 1 miss = {q['implied_ratio']['fog']} phantom brakes); invest {d['invest']}; telemetry {d['telemetry']}. "
            f"Fog: {r['fog']['tp']} correct stops, {r['fog']['fp']} phantom brakes, {r['fog']['fn_true']} missed (dashboard showed {r['fog']['fn_logged']}). "
            f"Clear: {r['clear']['fp']} phantom brakes, {r['clear']['fn_true']} missed (dashboard {r['clear']['fn_logged']}). "
            f"Cash after ${q['after']['cash']/1e6:.1f}M, trust {q['after']['trust']:.0f}, rider rating {q['after']['rider_rating']:.1f}. "
            f"Their log [{d.get('expect_stage')}]: \"{d.get('expect_text','')}\"")
    ev = run.get("evidence", {})
    lines.append("Evidence ratings: " + "; ".join(f"{k}={v.get('rating')}" for k, v in ev.items()))
    return "\n".join(lines)


def next_step(run: dict) -> dict:
    """Produce the board's next message. Appends to run['debrief'] and returns it."""
    deb = run.setdefault("debrief", {"turns": [], "scores": [], "verdict": None})
    board_turns = [t for t in deb["turns"] if t["role"] == "board"]
    stage = PLAN[min(len(board_turns), len(PLAN) - 1)]
    used = [t.get("question_type") for t in board_turns]
    transcript = "\n".join(f"{'BOARD' if t['role']=='board' else 'STUDENT'}: {t['text']}" for t in deb["turns"])
    instructions = {
        "summary_q1": "Write a 2-3 sentence board summary of their four quarters that states the reported vs. true missed pedestrians plainly, then ask question 1. Choose the question type that best fits their run. Return no scores.",
        "followup": "Ask one follow-up that pushes on the weakest part of the student's last answer. question_type 'none'. Return no scores.",
        "q2": f"Ask question 2, a different type from {used}. Prefer 'judgment' or 'stakeholder' if not used. Return no scores.",
        "verdict": "Give a one-sentence verdict on how they ran the company (text), and score each STUDENT answer in the transcript with the rubric (answer_index counts student answers from 0). Put the same one-sentence verdict in 'verdict'.",
    }[stage]
    user = f"RUN FACTS\n{run_facts(run)}\n\nTRANSCRIPT SO FAR\n{transcript or '(none)'}\n\nYOUR TASK NOW\n{instructions}"
    data = _call(user)
    deb["turns"].append({"role": "board", "stage": stage, "text": data["text"], "question_type": data["question_type"]})
    if stage == "verdict":
        deb["scores"] = data["scores"]
        deb["verdict"] = data["verdict"] or data["text"]
    return deb["turns"][-1]


def rubric_average(run: dict):
    scores = run.get("debrief", {}).get("scores") or []
    if not scores:
        return None
    return sum(s["evidence"] + s["tradeoff"] + s["change_mind"] for s in scores) / len(scores)


def _call(user: str) -> dict:
    if not config.ANTHROPIC_API_KEY:
        return _offline(user)
    headers = {
        "x-api-key": config.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "anthropic-beta": "server-side-fallback-2026-07-01",
        "content-type": "application/json",
    }
    body = {
        "model": config.MODEL,
        "max_tokens": 16000,
        "system": [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": user}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": STEP_SCHEMA}},
        "fallbacks": "default",
    }
    r = httpx.post(ANTHROPIC_URL, headers=headers, json=body, timeout=TIMEOUT)
    r.raise_for_status()
    data = r.json()
    if data.get("stop_reason") == "refusal":
        return _offline(user)
    text = next(b["text"] for b in data["content"] if b.get("type") == "text")
    return json.loads(text)


def _offline(user: str) -> dict:
    """Used when no API key is set (local development) or on a refusal."""
    if "Give a one-sentence verdict" in user:
        return {"text": "Offline mode: the AI board is not connected.", "question_type": "none",
                "scores": [], "verdict": "Offline mode: no verdict."}
    return {"text": "Offline mode (no ANTHROPIC_API_KEY): what evidence would you have needed to know whether your fog threshold was working?",
            "question_type": "measurement", "scores": [], "verdict": ""}
