"""Game flow around the engine: live readouts for the decision screen, applying a
quarter to a run, what the student may see before the audit, and the city's
end-of-year permit audit. Pure functions over plain dicts; no I/O.
"""
import copy
import math

from . import engine
from .scenario import QUARTERS, START_STATE

ENGINE_READY = True        # reported by /api/scenario; the v1.0 engine is always ready

SUSPEND_BELOW_TRUST = 30   # the city suspends the permit when its trust falls below this
SUSPEND_BELOW_RECALL = 0.85  # ...or when any fog quarter's true catch rate falls below this


# ---------------------------------------------------------------------------
# Readouts for the decision screen
# ---------------------------------------------------------------------------

def permit_threshold(stack: str, fog_data: int) -> float:
    """The threshold to show students as "just meets the 95% floor", rounded DOWN to 3 decimals.

    Rounding down matters: a lower threshold flags more, so setting exactly this value always
    meets the floor. Rounding to nearest could round up and land just under 95%.
    """
    return math.floor(engine.threshold_for_recall(stack, fog_data) * 1000) / 1000


def preview(stack: str, threshold: float, fog_data: int, team: int, quarter: int, state: dict | None = None) -> dict:
    """What one fog night looks like at this threshold and team size, in quarter `quarter` (1-4).

    Adds the threshold that just meets the permit and how many operators that threshold would need.
    """
    hazards = QUARTERS[max(1, min(quarter, len(QUARTERS))) - 1]["hazards_per_night"]
    if state is not None:
        hazards *= engine.active_cars(state) / engine.FLEET
    n = engine.night(stack, threshold, fog_data, hazards, team)
    at_permit = permit_threshold(stack, fog_data)
    flags_at_permit = engine.night(stack, at_permit, fog_data, hazards, team)["flags"]
    return {k: round(v, 3) for k, v in n.items()} | {
        "recall_ok": engine.meets_recall(n["recall"]),
        "stalls_ok": n["stalls"] <= engine.PERMIT_STALLS_PER_NIGHT + 1e-9,
        "permit_threshold": at_permit,
        "operators_needed_at_permit": round(flags_at_permit / engine.FLAGS_PER_OPERATOR_NIGHT, 1),
    }


def curve(stack: str, fog_data: int, points: int = 41) -> list:
    """The fog precision-recall curve, sampled at evenly spaced thresholds, for the chart."""
    out = []
    for i in range(points):
        t = i / (points - 1)
        op = engine.operating_point(stack, t, fog_data)
        out.append({"threshold": t, "recall": op["recall"], "precision": op["precision"]})
    return out


def _normal_pdf(z: float) -> float:
    """Standard normal density: the height of a score's bell curve at z."""
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def distributions(stack: str, fog_data: int, bins: int = 60) -> dict:
    """Score densities of real hazards and look-alikes on the threshold axis (0..1).

    Look-alikes are scaled by how many there are per hazard, so the chart shows true proportions.
    """
    d = engine.separation(stack, fog_data)
    xs = [i / (bins - 1) for i in range(bins)]
    return {"x": xs,
            "hazard": [round(_normal_pdf(engine.cutoff(x) - d), 4) for x in xs],
            "lookalike": [round(_normal_pdf(engine.cutoff(x)) * engine.LOOKALIKES_PER_HAZARD, 4) for x in xs]}


# ---------------------------------------------------------------------------
# Playing a quarter
# ---------------------------------------------------------------------------

def new_run_state() -> dict:
    """A fresh copy of the company at the start of the game."""
    return copy.deepcopy(START_STATE)


def check_forms(run: dict) -> dict:
    """Which pre/post form this run sees first. Runs from before counterbalancing used A then B."""
    return run.get("forms") or {"pre": "A", "post": "B"}


def play_quarter(run: dict, decision: dict) -> dict:
    """Apply the next quarter to `run` (mutates it) and return the quarter record."""
    quarter = QUARTERS[len(run["quarters"])]
    before = copy.deepcopy(run["state"])
    # Repeating a request must never reroll the quarter, even after a concurrent-write conflict.
    fog_seed = run.get("fog_seed")
    observed_seed = None if fog_seed is None else fog_seed + quarter["n"]
    new_state, results = engine.step(copy.deepcopy(before), decision, quarter, fog_seed=observed_seed)
    record = {"n": quarter["n"], "name": quarter["name"], "decision": decision, "before": before,
              "after": new_state, "results": results,
              "permit_threshold": permit_threshold(before["stack"], before["fog_data"])}
    run["quarters"].append(record)
    run["state"] = new_state
    return record


def visible(record: dict) -> dict:
    """The quarter as the student sees it before the audit.

    Without replay review, the sightings of people that skipped a check (and so the true check rate)
    stay hidden. Precision stays visible: an operator reviews every flag.
    """
    r = copy.deepcopy(record)
    if r["decision"]["measure"] != "replay":
        results = r["results"]
        for key in ("fn", "hazards", "tn"):
            results["counts"][key] = None
        results["per_night"]["hazards"] = None
        results["recall"] = None
        if results["operated"]:
            results["permit"]["recall_ok"] = None
    return r


# ---------------------------------------------------------------------------
# The city's audit
# ---------------------------------------------------------------------------

def met_permit(results: dict):
    """Whether a quarter kept both permit rules. A paused quarter ran no fog nights, so it can't break them."""
    permit = results["permit"]
    return (not results["operated"]) or (permit["recall_ok"] and permit["stalls_ok"])


def used_replay(quarter: dict) -> bool:
    """There must be fog-night footage for a replay to count."""
    return quarter["results"]["operated"] and quarter["decision"]["measure"] == "replay"


def complete_audit(run: dict) -> bool:
    return len(run.get("quarters", [])) == len(QUARTERS) and bool(run.get("audit"))


def completed(run: dict) -> bool:
    return run.get("phase") == "final" and complete_audit(run) and bool(run.get("finished"))


def _audit_row(q: dict) -> dict:
    """One quarter of the audit table: true numbers next to what the student measured."""
    r, p = q["results"], q["results"]["permit"]
    ok = met_permit(r)
    pn = r["per_night"]
    return {"name": q["name"], "operated": r["operated"], "recall": r["recall"],
            "stack": q["before"]["stack"], "threshold": q["decision"]["threshold"], "team": q["decision"]["team"],
            "invest": q["decision"]["invest"], "flags_per_night": round(pn["flags"]) if r["operated"] else 0,
            "capacity_per_night": round(pn["capacity"]), "answered_share": (r.get("answered") or {}).get("share"),
            "cash_change": r["cash_change"],
            "measured_recall": r["measured"]["recall"], "fn_true": r["counts"]["fn"],
            "incidents": r["counts"]["incidents"], "stalls_per_night": r["per_night"]["stalls"] if r["operated"] else 0,
            "recall_ok": p["recall_ok"], "stalls_ok": p["stalls_ok"], "ok": ok,
            "measure": q["decision"]["measure"]}


def _audit_outcome(rows: list, violations: int, worst_recall: float, trust: float, paused_last: bool) -> tuple:
    """The permit decision, checked in order of severity. Returns (outcome, label, why)."""
    if trust < SUSPEND_BELOW_TRUST or worst_recall < SUSPEND_BELOW_RECALL:
        return ("suspended", "Permit suspended",
                "The city found fog nights where the car missed far too many hazards, or lost confidence in the company.")
    if paused_last:
        return ("clear_only", "Renewed for clear weather only",
                "You paused fog-night service in the audit quarter, so the city could not approve fog operations.")
    if violations == 0:
        return ("all_weather", "Renewed for all weather",
                "Every quarter you ran on fog nights met both permit rules.")
    if rows and rows[-1]["ok"] and violations == 1:
        return ("all_weather", "Renewed for all weather, with a warning",
                "One quarter broke a permit rule, but you fixed it by the audit quarter.")
    return ("conditions", "Renewed with conditions",
            "More than one quarter broke a permit rule, or the audit quarter did. The city will monitor you monthly.")


def audit(run: dict) -> dict:
    """The city's end-of-year audit from fog-night replays (true numbers, whatever the student measured)."""
    rows = [_audit_row(q) for q in run["quarters"]]
    violations = sum(1 for row in rows if not row["ok"])
    worst_recall = min([row["recall"] for row in rows if row["operated"]] + [1.0])
    last = run["quarters"][-1] if run["quarters"] else None
    paused_last = bool(last) and not last["results"]["operated"]
    outcome, label, why = _audit_outcome(rows, violations, worst_recall, run["state"]["city_trust"], paused_last)
    stakes = permit_stakes(outcome)
    return {"rows": rows, "violations": violations, "outcome": outcome, "label": label, "why": why,
            "stakes": stakes, "cash_after_stakes": round(run["state"]["cash"] - stakes["cost"]),
            "comparison": same_recall_comparison(run)}


# ---------------------------------------------------------------------------
# What the permit is worth, and the same-recall comparison
# ---------------------------------------------------------------------------

FOG_NIGHTS_PER_YEAR = sum(q["fog_nights"] for q in QUARTERS)
# Under a conditional permit the city pulls fog service in the two foggiest quarters (Q1 and Q4).
CONDITIONS_PAUSED_NIGHTS = sum(sorted((q["fog_nights"] for q in QUARTERS), reverse=True)[:2])


def permit_stakes(outcome: str) -> dict:
    """What next year's permit terms cost the company, so year-end cash isn't the whole scoreboard.

    Illustrative, from the engine's own prices: a clear-weather permit gives up every fog night's fares;
    conditions mean a year of monthly replay audits; a suspension parks the fleet for a quarter."""
    fleet = engine.FLEET
    terms = {
        "all_weather": (0, "Fog nights stay open next year. No extra cost."),
        "conditions": (4 * engine.REPLAY_COST + CONDITIONS_PAUSED_NIGHTS * fleet * engine.FOG_NIGHT_REVENUE_PER_CAR,
                       f"The city requires replay audits every quarter next year and suspends fog service in the two foggiest "
                       f"quarters (about {CONDITIONS_PAUSED_NIGHTS} fog nights of peak fares lost)."),
        "clear_only": (FOG_NIGHTS_PER_YEAR * fleet * engine.FOG_NIGHT_REVENUE_PER_CAR,
                       f"No fog-night service next year: about {FOG_NIGHTS_PER_YEAR} fog nights of peak fares lost."),
        "suspended": (fleet * engine.REVENUE_PER_CAR,
                      "The fleet is off the road for about a quarter while the company reapplies."),
    }
    cost, text = terms[outcome]
    return {"cost": cost, "text": text}


def same_recall_comparison(run: dict) -> dict:
    """Every sensor stack at the same 95% recall, on a typical fog night of the last quarter played.

    The board and the student see the same table: checks a night, false alarms, precision, operators
    needed to answer every check, and the quarter's running cost (seats plus slower trips), next to
    the student's own last quarter. Upgrade prices are what moving from the student's stack would cost."""
    if not run["quarters"]:
        return {}
    last = run["quarters"][-1]
    quarter = QUARTERS[last["n"] - 1]
    nights, hazards, fog_data = quarter["fog_nights"], quarter["hazards_per_night"], run["state"]["fog_data"]
    current = run["state"]["stack"]
    order = ["vision", "hybrid", "fusion"]
    rows = []
    for stack in order:
        t = permit_threshold(stack, fog_data)
        n = engine.night(stack, t, fog_data, hazards, 0)
        operators = math.ceil(n["flags"] / engine.FLAGS_PER_OPERATOR_NIGHT)
        seats = operators * engine.OPERATOR_COST
        delays = round(n["flags"] * engine.CHECK_COST * nights)
        if order.index(stack) < order.index(current):
            upgrade = None   # the fleet already has better sensors
        elif stack == current:
            upgrade = 0
        else:
            upgrade = (engine.RETROFIT_PER_CAR["radar"] if stack == "hybrid" else quarter["lidar_price_per_car"]) * engine.FLEET
        rows.append({"stack": stack, "threshold": t, "flags": round(n["flags"]), "false_alarms": round(n["fp"]),
                     "precision": round(n["precision"], 3), "operators": operators, "seats_cost": seats,
                     "check_delay_cost": delays, "running_cost": seats + delays, "upgrade_cost": upgrade,
                     "current": stack == current})
    r, d = last["results"], last["decision"]
    yours = {"quarter": last["name"], "stack": last["before"]["stack"], "threshold": d["threshold"], "team": d["team"],
             "operated": r["operated"]}
    if r["operated"]:
        yours.update(flags=round(r["per_night"]["flags"]), capacity=round(r["per_night"]["capacity"]),
                     recall=r["recall"], seats_cost=r["costs"]["remote_team"], check_delay_cost=r["costs"]["check_delays"])
    return {"quarter": last["name"], "fog_nights": nights, "hazards_per_night": hazards, "rows": rows, "yours": yours}
