"""AI board debrief. Plain httpx to the Claude Messages API (same pattern as
Faculty Twin: no SDK, small Vercel bundle, server-side refusal fallbacks).

Sequence (code-controlled, not model-controlled):
    summary + the common comparison question -> follow-up -> adaptive question 2 -> follow-up
    -> the common monitoring question -> verdict + rubric
The two common questions are fixed text, the same for every student, so they can be compared
across a class. Their numbers come from the same table the student sees on the audit screen.
The model sees only the run (decisions, results, logs); never the student's name.
"""
import json

from . import engine, llm, settings
from .scenario import DEBRIEF_QUESTION_TYPES

SYSTEM = f"""You are the board of Confluence Mobility, a fictional Pittsburgh robotaxi startup, debriefing a business-school student who just ran the company for four quarters in a simulation built on a Tesla vs. Waymo teaching case.

The core lesson: on fog nights the car's hazard detector is a classifier. When the car is unsure whether a shape is a person and its score is above the student's threshold, the car asks a remote-assist operator to double-check. The city permit requires a double-check on at least 95% of uncertain sightings that are real people (recall) with no more than 10 stalled cars a night; stalls happen when false alarms (low precision) exceed the team's capacity. A sighting that skips the check is not a crash; about 1 in 250 becomes a reported close call. The student could move along the curve (threshold), staff up (team), move the curve (radar, lidar, labeled fog data), pause fog-night service, and choose whether to measure misses with incident reports only (which see about 1 in 250 unchecked sightings) or replay review. The city audited true numbers at year end. Characters (Ingrid the board chair, Marco remote ops, Dana perception, Priya the city permit officer, Yuki a sensor vendor) held information the student had to ask for.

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
- tradeoff: 2 names both error types (sightings of people that skip a double-check, false alarms that become stalls), who bears each, and the threshold or lever they chose and why; 1 names the trade-off generally; 0 one-sided.
- change_mind: 2 states a specific result that would reverse the decision; 1 vague; 0 none.
For the common comparison answer, evidence 2 requires the right differences from the same-recall table (checks a night and quarterly dollars). For the common monitoring answer, evidence 2 requires a named sample and denominator, tradeoff 2 names who labels misses and who bears each error, change_mind 2 requires a numeric trigger.

Facts you must keep straight: the 95% counts sightings of people FLAGGED for a check (recall). Whether the team ANSWERED those checks in time is a separate operational measure; flags beyond capacity become stalls. Use the capacity, checks-a-night and cost figures in RUN FACTS exactly; never describe operators as idle unless checks a night are well below capacity, and never state a team size that differs from the quarter line."""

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

PLAN = ["summary_q1", "followup", "q2", "followup", "monitor", "verdict"]   # the board's turns, in order (code-controlled)

# Asked of every student, word for word, so answers can be compared and scored the same way.
COMPARE_QUESTION = ("Everyone gets this question. Look at the same-recall table beside the audit. Pick one plan "
                    "other than yours. At the same 95% recall, what is the difference in checks per fog night, "
                    "in quarterly dollars (operators plus slower trips, and any upgrade), and in permit risk? "
                    "Which would you run next year, and what result (fog nights, a sensor price, operators you "
                    "can hire) would change your mind?")
MONITOR_QUESTION = ("Last one, also for everyone. Design next year's fog-night monitoring: what gets sampled, "
                    "what the denominator is, who labels the misses, and what number would trigger action. "
                    "Then trace one real sighting from your Q4 through data, prediction, judgment, action and "
                    "outcome, and say who owns each step.")

STAGE_INSTRUCTIONS = {
    "summary_q1": ("Write a 2-3 sentence board summary of their year that states the audit outcome and, plainly, "
                   "what they saw versus what the audit found. Use only the numbers in RUN FACTS. Do NOT ask a "
                   "question: the common comparison question is added after your summary. question_type "
                   "'comparison'. Return no scores."),
    "followup": ("Ask one follow-up that pushes on the weakest part of the student's last answer. "
                 "question_type 'none'. Return no scores."),
    "q2": "Ask question 2, a different type from {used}. Prefer 'curve' or 'stakeholder' if not used. Return no scores.",
    "monitor": ("Write one sentence that reacts to their last answer, naming a specific number from it or from "
                "RUN FACTS. Do NOT ask a question: the common monitoring question is added after your sentence. "
                "question_type 'measurement'. Return no scores."),
    "verdict": ("Give a one-sentence verdict on how they ran the company (text), and score each STUDENT answer in the "
                "transcript with the rubric (answer_index counts student answers from 0). Put the same one-sentence "
                "verdict in 'verdict'."),
}


def run_facts(run: dict) -> str:
    """Everything the board may know about the run, as plain lines. No names or Andrew IDs."""
    plan = run.get("plan") or {}
    lines = [f"Opening plan: {plan.get('choice')} because \"{plan.get('why', '')}\".",
             f"Facts the student uncovered by interviewing: {', '.join(run.get('notebook', [])) or 'none'}."]
    lines += [_quarter_line(q) for q in run["quarters"]]
    a = run.get("audit")
    if a:
        lines.append(f"City audit outcome: {a['label']} ({a['violations']} quarter(s) broke a permit rule).")
        if a.get("stakes"):
            lines.append(f"What that permit costs next year: ${a['stakes']['cost']:,} ({a['stakes']['text']}). "
                         f"Year-end cash ${run['state']['cash']:,.0f}; after next year's permit terms ${a['cash_after_stakes']:,}.")
        lines += _comparison_lines(a.get("comparison") or {})
    ev = run.get("evidence", {})
    lines.append("Briefing-folder ratings: " + "; ".join(f"{k}={v.get('rating')}" for k, v in ev.items()))
    return "\n".join(lines)


def _answered(r: dict) -> str:
    """The share of flags answered in time, in words for the board."""
    a = r.get("answered")
    if not a:
        return "answered share unknown"
    return f"{a['share']:.0%} of checks answered in time ({a['people']:,} of {r['counts']['tp']:,} flagged people)"


def _comparison_lines(c: dict) -> list:
    """The same-recall table the student sees, as lines for the board."""
    if not c:
        return []
    out = [f"Same-recall comparison (95% recall, a typical {c['quarter']} fog night with {c['hazards_per_night']} sightings "
           f"of people, {c['fog_nights']} fog nights a quarter):"]
    for r in c["rows"]:
        up = "already past this" if r["upgrade_cost"] is None else ("current stack" if r["upgrade_cost"] == 0 else f"upgrade ${r['upgrade_cost']:,}")
        out.append(f"  {r['stack']}: threshold {r['threshold']:.3f}, {r['flags']:,} checks a night, {r['false_alarms']:,} false alarms, "
                   f"precision {r['precision']:.0%}, {r['operators']} operators to answer every check, quarterly running cost "
                   f"${r['running_cost']:,} (seats ${r['seats_cost']:,} + slower trips ${r['check_delay_cost']:,}); {up}.")
    return out


def _quarter_line(q: dict) -> str:
    """One quarter for the board: decisions, true outcomes, what the student saw, and their note."""
    d, r = q["decision"], q["results"]
    c = r["counts"]
    if r["operated"]:
        saw = "all of them via replay review" if d["measure"] == "replay" else f"{c['incidents']} close calls in incident reports"
        ran = (f"ran on {r['fog_nights']} fog nights; true check rate {r['recall']:.0%} (permit 95%; the threshold that just "
               f"meets it was {q['permit_threshold']:.2f}), precision {r['precision']:.0%}; {c['flags']} flags, {c['fp']} false "
               f"alarms, {c['fn']} hazards never flagged (student saw {saw}); {r['per_night']['flags']:,.0f} checks a night against "
               f"capacity {r['per_night']['capacity']:,.0f} ({d['team']} operators x {engine.FLAGS_PER_OPERATOR_NIGHT}), "
               f"{_answered(r)}; {r['per_night']['stalls']:.0f} stalls a night (limit 10)")
    else:
        ran = f"paused service on {r['fog_nights']} fog nights"
    after = q["after"]
    costs = r["costs"]
    ran += (f". Costs: operators ${costs['remote_team']:,}, slower trips ${costs['check_delays']:,}, upgrade ${costs['upgrade']:,}, "
            f"replay review ${costs['replay_review']:,}, close calls ${costs['incidents']:,}; net cash this quarter ${r['cash_change']:,}")
    return (f"{q['name']}: stack {q['before']['stack']}, threshold {d['threshold']:.2f}, team {d['team']}, upgrade {d['invest']}, "
            f"measure {d['measure']}; {ran}. Cash after ${after['cash']/1e6:.1f}M, city trust {after['city_trust']:.0f}, "
            f"rider rating {after['rider_rating']:.1f}. Main move: {d.get('main_lever')} (tagged {d.get('main_stage')}). "
            f"Note to the board: \"{d.get('note', '')}\"")


def debrief_record(run: dict) -> dict:
    """The run's debrief (turns, rubric scores, verdict), created empty the first time it's needed."""
    return run.setdefault("debrief", {"turns": [], "scores": [], "verdict": None})


def next_step(run: dict) -> dict:
    """Produce the board's next message. Appends to run['debrief'] and returns it."""
    deb = debrief_record(run)
    board_turns = [t for t in deb["turns"] if t["role"] == "board"]
    stage = PLAN[min(len(board_turns), len(PLAN) - 1)]
    used = [t.get("question_type") for t in board_turns]
    transcript = "\n".join(f"{'BOARD' if t['role'] == 'board' else 'STUDENT'}: {t['text']}" for t in deb["turns"])
    instructions = STAGE_INSTRUCTIONS[stage].format(used=used)
    user = f"RUN FACTS\n{run_facts(run)}\n\nTRANSCRIPT SO FAR\n{transcript or '(none)'}\n\nYOUR TASK NOW\n{instructions}"
    data = _call(user, run, stage)
    text, qtype = data["text"], data["question_type"]
    if stage == "summary_q1":
        text, qtype = f"{text.strip()}\n\n{COMPARE_QUESTION}", "comparison"
    elif stage == "monitor":
        text, qtype = f"{text.strip()}\n\n{MONITOR_QUESTION}", "measurement"
    deb["turns"].append({"role": "board", "stage": stage, "text": text, "question_type": qtype})
    if stage == "verdict":
        deb["scores"] = data["scores"]
        deb["verdict"] = data["verdict"] or data["text"]
    return deb["turns"][-1]


def rubric_average(run: dict):
    """Average rubric total (0-6) across the student's scored answers, or None before the verdict."""
    scores = run.get("debrief", {}).get("scores") or []
    if not scores:
        return None
    return sum(s["evidence"] + s["tradeoff"] + s["change_mind"] for s in scores) / len(scores)


def _call(user: str, run: dict = None, stage: str = "") -> dict:
    """One board turn from the model, or the offline stand-in."""
    try:
        return llm.json_call(SYSTEM, [{"role": "user", "content": user}], STEP_SCHEMA, settings.model_for("debrief_model"),
                             run=run, purpose=f"debrief:{stage}")
    except llm.Unavailable:
        return _offline(stage)


def _offline(stage: str) -> dict:
    """Used when no API key is set (local development) or on a refusal. Decided by the board's stage, not by
    the prompt's wording (a student answer quoting the verdict instruction must not end the debrief early)."""
    if stage == "verdict":
        return {"text": "Offline mode: the AI board is not connected.", "question_type": "none",
                "scores": [], "verdict": "Offline mode: no verdict."}
    if stage in ("summary_q1", "monitor"):   # the common question is appended after this text
        return {"text": "Offline mode (no ANTHROPIC_API_KEY): the board's summary would appear here.",
                "question_type": "none", "scores": [], "verdict": ""}
    return {"text": ("Offline mode (no ANTHROPIC_API_KEY): how would you have known whether your fog threshold "
                     "met the permit before the city's audit?"),
            "question_type": "measurement", "scores": [], "verdict": ""}
