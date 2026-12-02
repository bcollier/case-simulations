"""Game flow around the engine: live readouts for the decision screen,
applying a quarter, and the city's end-of-year permit audit.
"""
import copy

from . import engine as ENGINE
from .scenario import QUARTERS, START_STATE

ENGINE_READY = True


def preview(stack: str, threshold: float, fog_data: int, team: int, quarter: int) -> dict:
    """What one fog night looks like at this threshold and team size."""
    q = QUARTERS[max(1, min(quarter, len(QUARTERS))) - 1]
    n = ENGINE.night(stack, threshold, fog_data, q["hazards_per_night"], team)
    return {k: round(v, 3) for k, v in n.items()} | {
        "permit_threshold": round(ENGINE.threshold_for_recall(stack, fog_data), 3),
        "operators_needed_at_permit": round(
            ENGINE.night(stack, ENGINE.threshold_for_recall(stack, fog_data), fog_data, q["hazards_per_night"], team)["flags"]
            / ENGINE.FLAGS_PER_OPERATOR_NIGHT, 1),
    }


def curve(stack: str, fog_data: int, points: int = 41) -> list:
    """Sampled precision-recall curve in fog for the chart."""
    out = []
    for i in range(points):
        t = i / (points - 1)
        op = ENGINE.operating_point(stack, t, fog_data)
        out.append({"threshold": t, "recall": op["recall"], "precision": op["precision"]})
    return out


def distributions(stack: str, fog_data: int, bins: int = 60) -> dict:
    """Score densities of real hazards and look-alikes, on the threshold axis (0..1), for the explainer."""
    import math
    d = ENGINE.separation(stack, fog_data)
    xs = [i / (bins - 1) for i in range(bins)]
    pdf = lambda z: math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    return {"x": xs,
            "hazard": [round(pdf(ENGINE.cutoff(x) - d), 4) for x in xs],
            "lookalike": [round(pdf(ENGINE.cutoff(x)) * ENGINE.LOOKALIKES_PER_HAZARD, 4) for x in xs]}


def new_run_state() -> dict:
    return copy.deepcopy(START_STATE)


def play_quarter(run: dict, decision: dict) -> dict:
    """Apply one quarter to a run dict (mutates and returns the quarter record)."""
    qi = len(run["quarters"])
    quarter = QUARTERS[qi]
    before = copy.deepcopy(run["state"])
    new_state, results = ENGINE.step(copy.deepcopy(before), decision, quarter)
    record = {"n": quarter["n"], "name": quarter["name"], "decision": decision, "before": before,
              "after": new_state, "results": results,
              "permit_threshold": round(ENGINE.threshold_for_recall(before["stack"], before["fog_data"]), 3)}
    run["quarters"].append(record)
    run["state"] = new_state
    return record


def visible(record: dict) -> dict:
    """The quarter as the student sees it before the audit: unflagged hazards only if they paid for replay review."""
    r = copy.deepcopy(record)
    replay = r["decision"]["measure"] == "replay"
    if not replay:
        r["results"]["counts"]["fn"] = None
        r["results"]["recall"] = None
        r["results"]["permit"]["recall_ok"] = None if r["results"]["operated"] else r["results"]["permit"]["recall_ok"]
        r["results"]["precision"] = r["results"]["precision"]  # precision is visible: every flag is reviewed by an operator
    return r


def audit(run: dict) -> dict:
    """The city's end-of-year audit from fog-night replays (true numbers)."""
    rows, violations, worst = [], 0, 1.0
    for q in run["quarters"]:
        r = q["results"]
        p = r["permit"]
        ok = (not r["operated"]) or (p["recall_ok"] and p["stalls_ok"])
        violations += 0 if ok else 1
        if r["operated"]:
            worst = min(worst, r["recall"])
        rows.append({"name": q["name"], "operated": r["operated"], "recall": r["recall"],
                     "measured_recall": r["measured"]["recall"], "fn_true": r["counts"]["fn"],
                     "incidents": r["counts"]["incidents"], "stalls_per_night": r["per_night"]["stalls"] if r["operated"] else 0,
                     "recall_ok": p["recall_ok"], "stalls_ok": p["stalls_ok"], "ok": ok,
                     "measure": q["decision"]["measure"]})
    last = run["quarters"][-1] if run["quarters"] else None
    trust = run["state"]["city_trust"]
    if trust < 30 or worst < 0.85:
        outcome, label = "suspended", "Permit suspended"
        why = "The city found fog nights where the car missed far too many hazards, or lost confidence in the company."
    elif last and not last["results"]["operated"]:
        outcome, label = "clear_only", "Renewed for clear weather only"
        why = "You paused fog-night service in the audit quarter, so the city could not approve fog operations."
    elif violations == 0:
        outcome, label = "all_weather", "Renewed for all weather"
        why = "Every quarter you ran on fog nights met both permit rules."
    elif last and rows[-1]["ok"] and violations == 1:
        outcome, label = "all_weather", "Renewed for all weather, with a warning"
        why = "One quarter broke a permit rule, but you fixed it by the audit quarter."
    else:
        outcome, label = "conditions", "Renewed with conditions"
        why = "More than one quarter broke a permit rule, or the audit quarter did. The city will monitor you monthly."
    return {"rows": rows, "violations": violations, "outcome": outcome, "label": label, "why": why}
