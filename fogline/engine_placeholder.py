"""PLACEHOLDER ONLY. Crude made-up numbers so the screens work before
fogline/engine.py is written. Not a model of anything: straight lines, no
curves. Delete this file once engine.py passes tests/test_engine.py.
"""

_STACK = {"vision": 0.0, "hybrid": 0.5, "fusion": 1.0}


def operating_point(stack, condition, threshold, fog_data):
    lift = 0.05 * _STACK[stack] + (0.02 * fog_data if condition == "fog" else 0)
    penalty = 0.0 if condition == "clear" else 0.25 * (1 - _STACK[stack])
    recall = max(0.0, min(1.0, 0.99 - 0.3 * threshold - penalty + lift))
    precision = max(0.05, min(1.0, 0.5 + 0.45 * threshold - penalty + lift))
    return {"recall": recall, "precision": precision}


def step(state, decision, quarter):
    new = dict(state)
    results = {"notes": ["Placeholder engine: numbers are not real."]}
    for cond in ("clear", "fog"):
        thr = decision[f"{cond}_threshold"]
        op = operating_point(state["stack"], cond, thr, state["fog_data"])
        miles = state["cars"] * quarter[f"{cond}_miles_per_car"]
        hazards = int(miles / 100_000 * quarter["hazards_per_100k"][cond])
        tp = int(hazards * op["recall"])
        fn = hazards - tp
        fp = int(tp * (1 - op["precision"]) / max(op["precision"], 0.05))
        logged = fn if decision["telemetry"] == "full" else round(fn * 0.18)
        results[cond] = {"tp": tp, "fp": fp, "fn_true": fn, "fn_logged": logged}
    cost = {"none": 0, "fog_data": 300_000, "radar": 3_000 * state["cars"], "lidar": 15_000 * state["cars"]}
    spend = cost[decision["invest"]] + (40_000 if decision["telemetry"] == "full" else 0)
    revenue = state["cars"] * 22_000
    results["cash_change"] = revenue - spend - 3_100_000
    total_fp = results["clear"]["fp"] + results["fog"]["fp"]
    total_fn = results["clear"]["fn_true"] + results["fog"]["fn_true"]
    results["trust_change"] = -0.004 * total_fp - 0.25 * total_fn
    results["rider_rating"] = max(1.0, 4.8 - total_fp / 200)
    new["cash"] = state["cash"] + results["cash_change"]
    new["trust"] = max(0, min(100, state["trust"] + results["trust_change"]))
    new["rider_rating"] = results["rider_rating"]
    if decision["invest"] == "fog_data":
        new["fog_data"] = state["fog_data"] + 1
    elif decision["invest"] in ("radar", "lidar"):
        new["stack"] = "hybrid" if decision["invest"] == "radar" else "fusion"
    return new, results
