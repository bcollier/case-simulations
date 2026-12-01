"""Game flow around the hand-written engine: which engine to use, live
readouts for the decision screen, implied cost ratios, and applying a quarter.
"""
import copy

from . import engine as _engine
from . import engine_placeholder as _placeholder
from .scenario import QUARTERS, START_STATE


def _engine_ready() -> bool:
    try:
        _engine.operating_point("vision", "clear", 0.5, 0)
        return True
    except NotImplementedError:
        return False


ENGINE_READY = _engine_ready()
ENGINE = _engine if ENGINE_READY else _placeholder


def counts_per_100k(stack, condition, threshold, fog_data, hazards_per_100k):
    """Expected correct stops, phantom brakes and misses per 100K miles at a threshold."""
    op = ENGINE.operating_point(stack, condition, threshold, fog_data)
    tp = op["recall"] * hazards_per_100k
    fn = hazards_per_100k - tp
    fp = tp * (1 - op["precision"]) / max(op["precision"], 1e-6)
    return {"recall": op["recall"], "precision": op["precision"], "tp": tp, "fp": fp, "fn": fn}


def implied_ratio(stack, condition, threshold, fog_data, hazards_per_100k, eps=0.02):
    """How many phantom brakes this threshold treats as worth one missed pedestrian.

    Nudging the threshold up trades phantom brakes for misses; at the student's
    chosen point, the slope of that trade is the cost ratio their choice implies.
    """
    lo = counts_per_100k(stack, condition, max(0.0, threshold - eps), fog_data, hazards_per_100k)
    hi = counts_per_100k(stack, condition, min(1.0, threshold + eps), fog_data, hazards_per_100k)
    d_fn = hi["fn"] - lo["fn"]
    d_fp = lo["fp"] - hi["fp"]
    if d_fn <= 1e-9:
        return None
    return round(d_fp / d_fn, 1)


def curve(stack, condition, fog_data, points=21):
    """Sampled precision-recall curve for the chart."""
    out = []
    for i in range(points):
        t = i / (points - 1)
        op = ENGINE.operating_point(stack, condition, t, fog_data)
        out.append({"threshold": t, "recall": op["recall"], "precision": op["precision"]})
    return out


def new_run_state():
    return copy.deepcopy(START_STATE)


def play_quarter(run: dict, decision: dict) -> dict:
    """Apply one quarter to a run dict (mutates and returns the quarter record)."""
    qi = len(run["quarters"])
    quarter = QUARTERS[qi]
    before = copy.deepcopy(run["state"])
    new_state, results = ENGINE.step(copy.deepcopy(before), decision, quarter)
    hz = quarter["hazards_per_100k"]
    record = {
        "n": quarter["n"],
        "name": quarter["name"],
        "decision": decision,
        "before": before,
        "after": new_state,
        "results": results,
        "implied_ratio": {
            "clear": implied_ratio(before["stack"], "clear", decision["clear_threshold"], before["fog_data"], hz["clear"]),
            "fog": implied_ratio(before["stack"], "fog", decision["fog_threshold"], before["fog_data"], hz["fog"]),
        },
    }
    run["quarters"].append(record)
    run["state"] = new_state
    return record
