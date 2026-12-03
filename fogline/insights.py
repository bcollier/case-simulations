"""'What I know': reasonable conclusions from the facts a student has uncovered, and
hints about what they still need to find out.

Conclusions only use facts already in the student's notebook, so they never give away
a number nobody told them. Every figure comes from the engine's own constants, so the
notes always agree with what the game will actually do.
"""
import math

from . import engine
from .scenario import QUARTERS, START_STATE

TEAM_START = START_STATE["team"]
MAX_OPEN_QUESTIONS = 4   # enough to point the way without turning the panel into a checklist
LIDAR_PRICE_NOW, LIDAR_PRICE_Q2 = QUARTERS[0]["lidar_price_per_car"], QUARTERS[1]["lidar_price_per_car"]

# What to ask next, in the order a planner needs it: (fact id, question, who knows).
OPEN_QUESTIONS = [
    ("op_capacity", "How many checks can one operator clear on a fog night?", "marco"),
    ("sensor_effect", "How many checks would cameras, radar or lidar send at the city's 95%?", "dana"),
    ("op_cost", "What does each operator cost us a quarter?", "marco"),
    ("check_cost", "What does each human check cost us in slower trips?", "marco"),
    ("stall_harm", "What happens when a car waits too long for a check?", "marco"),
    ("radar_price", "What does a radar retrofit cost?", "yuki"),
    ("lidar_price_drop", "What does lidar cost, and is the price changing?", "yuki"),
    ("pause_cost", "What would pausing fog nights cost in fares?", "ingrid"),
    ("board_criteria", "How will the board judge my year?", "ingrid"),
    ("audit_method", "How will the city check the 95% rule?", "priya"),
    ("incident_undercount", "Do incident reports show every sighting that skipped a check?", "priya"),
]


def _checks_at_permit(stack: str, hazards: float) -> float:
    """Checks a fog night at the highest threshold that still meets 95%."""
    return engine.night(stack, engine.threshold_for_recall(stack, 0), 0, hazards, 1)["flags"]


def _money(x: float) -> str:
    """Dollars the way a planner says them: "$2.1M" or "$420K"."""
    return f"${x / 1e6:.1f}M" if x >= 1e6 else f"${x / 1000:,.0f}K"


def conclusions(known: set, quarter_no: int = 1) -> list:
    """Plain-language conclusions the student could reasonably draw from what they know."""
    q = QUARTERS[max(0, min(quarter_no, len(QUARTERS)) - 1)]
    hazards, nights, cars = q["hazards_per_night"], q["fog_nights"], engine.FLEET
    checks = {s: _checks_at_permit(s, hazards) for s in ("vision", "hybrid", "fusion")}
    need = {s: math.ceil(c / engine.FLAGS_PER_OPERATOR_NIGHT) for s, c in checks.items()}
    out = []

    if "op_capacity" in known:
        out.append(f"My {TEAM_START} operators can clear about {TEAM_START * engine.FLAGS_PER_OPERATOR_NIGHT:,} checks on a fog night.")
    if {"op_capacity", "sensor_effect"} <= known:
        out.append(f"At 95% on cameras alone I'd need about {need['vision']} operators ({checks['vision']:,.0f} checks ÷ "
                   f"{engine.FLAGS_PER_OPERATOR_NIGHT}). With radar about {need['hybrid']}; with lidar about {need['fusion']}.")
    if {"op_capacity", "sensor_effect", "op_cost"} <= known:
        out.append(f"Staffing cameras for 95% costs about {_money(need['vision'] * engine.OPERATOR_COST)} a quarter; "
                   f"with radar about {_money(need['hybrid'] * engine.OPERATOR_COST)}.")
    if {"check_cost", "sensor_effect"} <= known:
        out.append(f"Every check slows a trip. On cameras at 95% that's about "
                   f"{_money(checks['vision'] * nights * engine.CHECK_COST)} this quarter in slower trips; with radar about "
                   f"{_money(checks['hybrid'] * nights * engine.CHECK_COST)}.")
    if {"op_capacity", "sensor_effect", "op_cost", "radar_price", "check_cost"} <= known:
        saving = ((need["vision"] - need["hybrid"]) * engine.OPERATOR_COST
                  + (checks["vision"] - checks["hybrid"]) * nights * engine.CHECK_COST)
        price = engine.RETROFIT_PER_CAR["radar"] * cars
        out.append(f"Radar costs about {_money(price)} once and saves about {_money(saving)} a quarter like this one, "
                   f"so it pays for itself in roughly {price / max(saving, 1):.1f} quarters.")
    elif {"op_capacity", "sensor_effect", "op_cost", "radar_price"} <= known:
        saving = (need["vision"] - need["hybrid"]) * engine.OPERATOR_COST
        price = engine.RETROFIT_PER_CAR["radar"] * cars
        out.append(f"Radar costs about {_money(price)} once and saves about {_money(saving)} a quarter in operators alone.")
    if "stall_harm" in known:
        out.append("If checks come in faster than the team can clear them, cars wait and some block lanes. "
                   "More than 10 stalled cars a night breaks the permit, so capacity matters as much as the slider.")
    if "lidar_price_drop" in known and quarter_no == 1:
        out.append(f"Waiting until Q2 to buy lidar saves about {_money((LIDAR_PRICE_NOW - LIDAR_PRICE_Q2) * cars)}.")
    if "pause_cost" in known:
        out.append(f"Pausing this quarter's {nights} fog nights would cost about {_money(engine.FOG_NIGHT_REVENUE_PER_CAR * cars * nights)} in fares.")
    if {"pause_cost", "op_cost"} <= known:
        lost = engine.FOG_NIGHT_REVENUE_PER_CAR * cars * nights
        out.append(f"That's about the cost of {lost / engine.OPERATOR_COST:.0f} operators for a quarter, but pausing earns nothing toward an all-weather permit.")
    if {"incident_undercount", "audit_method"} <= known:
        out.append(f"Incident reports can't show whether I meet 95%. Replay review ({_money(engine.REPLAY_COST)} a quarter) "
                   "is the only way to know before the city's audit.")
    elif "incident_undercount" in known:
        out.append("A clean incident log doesn't prove I meet 95%: only about 1 in 250 unchecked sightings shows up as a close call.")
    if "board_criteria" in known:
        out.append("The board ranks the permit first, then cash, then rider rating, so I shouldn't save money by risking the permit.")
    return out


def open_questions(known: set, leads_released: set = None) -> list:
    """The next few things worth asking, with who knows. Only questions about facts the student doesn't have."""
    out = [{"fact": fact, "question": q, "who": who} for fact, q, who in OPEN_QUESTIONS if fact not in known]
    return out[:MAX_OPEN_QUESTIONS]


def what_i_know(run: dict, quarter_no: int) -> dict:
    """The "What I know" panel: conclusions from the student's notebook and what to ask next."""
    known = set(run.get("notebook", []))
    return {"conclusions": conclusions(known, quarter_no), "open_questions": open_questions(known)}
