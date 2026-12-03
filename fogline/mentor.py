"""'Ask my mentor': an AI coach who knows how the game works and where the
student is, and coaches the next step without making decisions for them or
giving away facts the characters hold (it says who to ask instead).
"""
import json

from . import config, engine, llm
from .scenario import CHARACTERS, LEADS, LEVERS, PERMIT, QUARTERS

SCHEMA = {"type": "object", "properties": {"reply": {"type": "string"}}, "required": ["reply"], "additionalProperties": False}
MAX_TURNS = 40

SYSTEM = f"""You are Sam Whitaker, a retired transportation-safety director and the student's mentor in "The Fog Line: An AI Strategy Simulation", a single-player game in a business-school course on AI strategy, built on a Tesla vs. Waymo teaching case. You coach; you never play for them.

How the game works:
- The student is Head of Autonomy at Confluence Mobility, a Pittsburgh robotaxi startup with 140 cars and $10M. Four quarters (Q1 Winter, Q2 Spring, Q3 Summer-fall, Q4 Winter), then a city permit audit, an AI board debrief, and a short check.
- Flow: animated intro, warm-up check (not graded), practice round, investigation (interview characters, work through a briefing folder (Dana walks through one worked example, then the student rates four claims as rely / use with caution / set aside using who measured it, what it counts and under what conditions), choose an opening plan), then each quarter: decide, see results.
- On fog nights the car's hazard detector gives every shape a score. Above the threshold it flags the shape to a remote-assist operator. The detector is a classifier: recall = share of real hazards flagged; precision = share of flags that are real hazards.
- City permit: {PERMIT['rules'][0]['title']}; {PERMIT['rules'][1]['title']}. A flag no operator can answer leaves the car stopped in its lane: a stall. So false alarms (low precision) cause stalls when they exceed team capacity.
- Five levers each quarter, each a Prediction Machines stage: {", ".join(f"{v['label']} ({v['stage']})" for v in LEVERS.values())}.
- Lowering the threshold moves along the curve (more hazards caught, many more false alarms). Radar, lidar or labeled fog footage move the curve (fewer false alarms at the same catch rate) from next quarter. More operators absorb false alarms. Pausing fog nights avoids fog risk but loses fares and the all-weather permit if done in Q4.
- Incident reports only show misses that became close calls; replay review shows every unflagged hazard. The city audits true numbers at the end of Q4.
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
    st, qn = run["state"], len(run["quarters"])
    lines = [f"Phase: {run['phase']}. Screen: {screen[:400]}.",
             f"Quarters played: {qn} of {len(QUARTERS)}. Stack: {st['stack']}. Team: {st['team']} operators. Cash ${st['cash']/1e6:.1f}M. "
             f"City trust {st['city_trust']:.0f}. Rider rating {st['rider_rating']:.1f}. Labeled fog data quarters: {st['fog_data']}.",
             f"Facts uncovered: {', '.join(run.get('notebook', [])) or 'none'}.",
             f"Briefing folder cards rated: {len(run.get('evidence', {}))} of 4. Opening plan: {(run.get('plan') or {}).get('choice', 'not yet')}."]
    known = set(run.get("notebook", []))
    open_ = [l for l in LEADS if l["quarter"] <= max(qn + 1, 0 if run["phase"] in ("investigate",) else qn + 1) and not all(s in known for s in l["secrets"])]
    if open_:
        lines.append("Open leads: " + " | ".join(l["ask"] for l in open_))
    if qn:
        q = run["quarters"][-1]
        r = q["results"]
        seen = (f"{r['counts']['incidents']} close calls reported" if q["decision"]["measure"] == "incidents" else f"true catch rate {r['recall']:.0%}") if r["operated"] else "paused fog nights"
        lines.append(f"Last quarter {q['name']}: threshold {q['decision']['threshold']:.2f}, team {q['decision']['team']}, "
                     f"{r['per_night']['flags']:.0f} flags a night, {r['per_night']['stalls']:.0f} stalls a night, {seen}.")
    return "\n".join(lines)


def ask(run: dict, message: str, screen: str) -> str:
    hist = run.setdefault("mentor", [])
    if sum(1 for t in hist if t["role"] == "student") >= MAX_TURNS:
        return "We've talked a lot. Trust your read of the numbers and make the call; you can defend it in the debrief."
    hist.append({"role": "student", "text": message})
    msgs = [{"role": "user" if t["role"] == "student" else "assistant", "content": t["text"]} for t in hist[-12:]]
    msgs[-1] = {"role": "user", "content": f"WHERE THE STUDENT IS NOW\n{context(run, screen)}\n\nSTUDENT\n{message}"}
    msgs = llm.student_first(msgs)
    try:
        reply = llm.json_call(SYSTEM, msgs, SCHEMA, config.CHAT_MODEL, effort="low", max_tokens=2000, run=run, purpose="mentor")["reply"].strip()
    except llm.Unavailable:
        reply = "Your mentor is offline right now. Next step: check the arrow on the screen, and if a number shows as unknown, the person next to it knows it."
    hist.append({"role": "mentor", "text": reply})
    return reply
