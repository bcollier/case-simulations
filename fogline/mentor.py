"""'Ask my mentor': an AI coach who knows how the game works and where the
student is, and coaches the next step without making decisions for them or
giving away facts the characters hold (it says who to ask instead).
"""
from . import characters, llm, settings
from .scenario import CHARACTERS, EVIDENCE_CARDS, LEVERS, PERMIT, QUARTERS

SCHEMA = {"type": "object", "properties": {"reply": {"type": "string"}}, "required": ["reply"], "additionalProperties": False}
MAX_TURNS = 40           # student questions per run (bounds cost)
HISTORY_TURNS = 12       # recent turns sent with each question
MAX_SCREEN_CHARS = 400

OFFLINE_REPLY = ("Your mentor is offline right now. Next step: check the arrow on the screen, "
                 "and if a number shows as unknown, the person next to it knows it.")
OUT_OF_TURNS_REPLY = "We've talked a lot. Trust your read of the numbers and make the call; you can defend it in the debrief."

SYSTEM = f"""You are Sam Whitaker, a retired transportation-safety director and the student's mentor in "The Fog Line: An AI Strategy Simulation", a single-player game in a business-school course on AI strategy, built on a Tesla vs. Waymo teaching case. You coach; you never play for them.

How the game works:
- The student is Head of Autonomy at Confluence Mobility, a Pittsburgh robotaxi startup with 140 cars and $10M. Four quarters (Q1 Winter, Q2 Spring, Q3 Summer-fall, Q4 Winter), then a city permit audit, an AI board debrief, and a short check.
- Flow: animated intro, warm-up check (not graded), practice round, investigation (interview characters, work through a briefing folder (Dana walks through one worked example, then the student rates four claims as rely / use with caution / set aside using who measured it, what it counts and under what conditions), choose an opening plan), then each quarter: decide, see results.
- On fog nights the car's hazard detector gives every shape a score. Above the threshold it asks a remote-assist operator to double-check. The detector is a classifier: recall = share of uncertain sightings of real people that get a double-check; precision = share of checks that really are people. A sighting that skips the check is not a crash; about 1 in 250 becomes a reported close call.
- City permit: {PERMIT['rules'][0]['title']}; {PERMIT['rules'][1]['title']}. A flag no operator can answer leaves the car stopped in its lane: a stall. So false alarms (low precision) cause stalls when they exceed team capacity.
- Five levers each quarter, each a Prediction Machines stage: {", ".join(f"{v['label']} ({v['stage']})" for v in LEVERS.values())}.
- Lowering the threshold moves along the curve (more real people get a check, but many more false alarms). Radar, lidar or labeled fog footage move the curve (fewer false alarms at the same check rate) from next quarter. More operators absorb false alarms. Pausing fog nights avoids fog risk but loses fares and the all-weather permit if done in Q4.
- Incident reports only show the rare unchecked sightings that became close calls; replay review shows every sighting of a person that skipped a check. The city audits true numbers at the end of Q4.
- Characters hold facts the student must ask for: {"; ".join(f"{c['name']} ({c['role']}) knows about {', '.join(k.replace('_', ' ') for k in c['secrets'])}" for c in CHARACTERS)}.
- Numbers the student has not uncovered show as unknown on the decision screen.

How to coach:
- 2-5 short sentences. Plain, warm, encouraging, concrete. No markdown lists unless they ask for steps.
- Tell them what to do next in the game (which screen, which button, who to talk to and what to ask).
- Explain concepts (precision, recall, the curve, Prediction Machines) with their own numbers when available.
- Do not reveal facts a character holds (capacity, costs, prices, audit method); say who knows and what to ask.
- Do not choose for them. Offer the trade-off and a question that helps them decide.
- If they seem stuck on the warm-up or post-check, explain the idea but do not give the answer to a specific item."""


def context(run: dict, screen: str) -> str:
    """Where the student is right now: phase, company, facts found, open leads and last quarter."""
    st, qn = run["state"], len(run["quarters"])
    lines = [f"Phase: {run['phase']}. Screen: {screen[:MAX_SCREEN_CHARS]}.",
             f"Quarters played: {qn} of {len(QUARTERS)}. Stack: {st['stack']}. Team: {st['team']} operators. Cash ${st['cash']/1e6:.1f}M. "
             f"City trust {st['city_trust']:.0f}. Rider rating {st['rider_rating']:.1f}. Labeled fog data quarters: {st['fog_data']}.",
             f"Facts uncovered: {', '.join(run.get('notebook', [])) or 'none'}.",
             f"Briefing folder cards rated: {len(run.get('evidence', {}))} of {len(EVIDENCE_CARDS)}. "
             f"Opening plan: {(run.get('plan') or {}).get('choice', 'not yet')}."]
    # Leads already released (up to the quarter being planned) that still have facts to find.
    open_leads = [lead for lead in characters.open_leads(run, qn + 1) if not lead["done"]]
    if open_leads:
        lines.append("Open leads: " + " | ".join(lead["ask"] for lead in open_leads))
    if qn:
        lines.append(_last_quarter(run["quarters"][-1]))
    return "\n".join(lines)


def _last_quarter(q: dict) -> str:
    """One line on the last quarter, using only what the student could see."""
    r, d = q["results"], q["decision"]
    if not r["operated"]:
        seen = "paused fog nights"
    elif d["measure"] == "incidents":
        seen = f"{r['counts']['incidents']} close calls reported"
    else:
        seen = f"true check rate {r['recall']:.0%}"
    return (f"Last quarter {q['name']}: threshold {d['threshold']:.2f}, team {d['team']}, "
            f"{r['per_night']['flags']:.0f} checks a night, {r['per_night']['stalls']:.0f} stalls a night, {seen}.")


def ask(run: dict, message: str, screen: str) -> str:
    """Answer the student's question as Sam, with their current situation attached. Records both turns."""
    history = run.setdefault("mentor", [])
    if sum(1 for t in history if t["role"] == "student") >= MAX_TURNS:
        return OUT_OF_TURNS_REPLY
    history.append({"role": "student", "text": message})
    messages = llm.as_messages(history[-HISTORY_TURNS:])
    # The newest question goes out with a snapshot of the game, so Sam's advice fits where the student is now.
    messages[-1] = {"role": "user", "content": f"WHERE THE STUDENT IS NOW\n{context(run, screen)}\n\nSTUDENT\n{message}"}
    try:
        reply = llm.json_call(SYSTEM, llm.student_first(messages), SCHEMA, settings.model_for("mentor_model"), effort="low",
                              max_tokens=2000, run=run, purpose="mentor")["reply"].strip()
    except llm.Unavailable:
        reply = OFFLINE_REPLY
    history.append({"role": "mentor", "text": reply})
    return reply
