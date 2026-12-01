"""The Fog Line: detector model and quarter step function (v1.0).

Written with Claude Code for version 1.0. Ben's hand-written contribution is a
v1.1 feature, added after 1.0 works (see PROMPT_LOG.md). The contract these
functions satisfy is checked by tests/test_engine.py.

Detector model (equal-variance binormal, the textbook ROC model):
    the detector gives every candidate object a score. Scores of real hazards
    are Normal(d', 1); scores of non-hazards (shadows, bags, signs) are Normal(0, 1).
    d' is the detector's separation: higher means a better curve. Sensors and
    rare-case fog data raise d' (raise the curve); the threshold sets the
    score cutoff c (moves along the curve).
        recall    = P(score > c | hazard)     = 1 - Phi(c - d')
        FPR       = P(score > c | no hazard)  = 1 - Phi(c)
        precision = recall * p / (recall * p + FPR * (1 - p)),  p = share of
                    candidate objects that are real hazards (lower in fog).
All numbers are illustrative, anchored loosely on the case exhibits.
"""
import math

# Separation (d') by stack and condition. Fog hurts cameras most (case Exhibit 4:
# cameras lose ~40-60% in rain/snow, fusion ~10-20%).
SEPARATION = {
    "vision": {"clear": 4.00, "fog": 2.00},
    "hybrid": {"clear": 4.05, "fog": 2.70},
    "fusion": {"clear": 4.15, "fog": 3.40},
}
FOG_DATA_GAIN = 0.20          # d' gained in fog per quarter of rare-case fog data
FOG_DATA_MAX = 4
HAZARD_SHARE = {"clear": 0.30, "fog": 0.20}   # p: real hazards among candidate objects
CUTOFF_MIN, CUTOFF_MAX = -0.5, 3.5            # threshold 0..1 maps to score cutoff

# Economics (per quarter)
REVENUE_PER_CAR = 31_500          # ~$126K a year per robotaxi at full utilization (case)
RIDES_PER_CAR = 3_000
OPEX_PER_CAR = 20_000
OPEX_FIXED = 1_200_000
INVEST_COST = {"none": 0, "fog_data": 300_000}
PER_CAR_RETROFIT = {"radar": 3_000, "lidar": 15_000}
TELEMETRY_COST = 40_000
LIABILITY_PER_MISS = 150_000      # settlements, investigations, downtime per missed hazard
PHANTOM_COLLISION_RATE = 0.05     # share of phantom brakes that cause a rear-end bump
COST_PER_PHANTOM_COLLISION = 20_000
AIRBAG_CAPTURE = 0.18             # airbag-only logging sees ~18% of misses (case)
TRUST_PER_MISS = 1.0
TRUST_PER_PHANTOM = 0.03
TRUST_RECOVERY = 2.0              # quiet quarters rebuild trust toward the baseline
TRUST_BASELINE = 80.0


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _separation(stack: str, condition: str, fog_data: int) -> float:
    d = SEPARATION[stack][condition]
    if condition == "fog":
        d = min(d + FOG_DATA_GAIN * min(fog_data, FOG_DATA_MAX), SEPARATION[stack]["clear"])
    return d


def operating_point(stack: str, condition: str, threshold: float, fog_data: int) -> dict:
    """Recall and precision of the pedestrian detector at a threshold (0 = brake for
    anything, 1 = brake only when sure)."""
    d = _separation(stack, condition, fog_data)
    cutoff = CUTOFF_MIN + (CUTOFF_MAX - CUTOFF_MIN) * min(max(threshold, 0.0), 1.0)
    recall = 1 - _phi(cutoff - d)
    fpr = 1 - _phi(cutoff)
    p = HAZARD_SHARE[condition]
    precision = recall * p / (recall * p + fpr * (1 - p)) if recall > 0 else 1.0
    return {"recall": recall, "precision": precision}


def step(state: dict, decision: dict, quarter: dict) -> tuple:
    """Advance the company one quarter. Decisions run on the stack the company has
    now; investments take effect next quarter. Deterministic (expected values)."""
    new = dict(state)
    notes = []
    operating = state.get("offline_quarters", 0) == 0
    cars = state["cars"] if operating else 0
    if not operating:
        notes.append("The fleet was offline all quarter while lidar was installed: no rides, no revenue.")
        new["offline_quarters"] = state["offline_quarters"] - 1

    trust, rating = state["trust"], state["rider_rating"]
    utilization = 0.30 + 0.70 * (trust / 100) * (rating / 5) ** 2
    rides = cars * RIDES_PER_CAR * utilization

    results = {}
    for cond in ("clear", "fog"):
        op = operating_point(state["stack"], cond, decision[f"{cond}_threshold"], state["fog_data"])
        miles = cars * quarter[f"{cond}_miles_per_car"]
        hazards = miles / 100_000 * quarter["hazards_per_100k"][cond]
        tp = round(hazards * op["recall"])
        fn_true = round(hazards) - tp
        fp = round(tp * (1 - op["precision"]) / op["precision"]) if op["precision"] > 0 else 0
        fn_logged = fn_true if decision["telemetry"] == "full" else round(fn_true * AIRBAG_CAPTURE)
        results[cond] = {"tp": tp, "fp": fp, "fn_true": fn_true, "fn_logged": fn_logged}

    total_fp = results["clear"]["fp"] + results["fog"]["fp"]
    total_fn = results["clear"]["fn_true"] + results["fog"]["fn_true"]

    # Money
    invest = decision["invest"]
    retrofit = quarter.get("lidar_price_per_car", PER_CAR_RETROFIT["lidar"]) if invest == "lidar" else PER_CAR_RETROFIT.get(invest, 0)
    invest_cost = INVEST_COST.get(invest, 0) + retrofit * state["cars"]
    revenue = rides / RIDES_PER_CAR * REVENUE_PER_CAR
    opex = cars * OPEX_PER_CAR + OPEX_FIXED
    incident_cost = total_fn * LIABILITY_PER_MISS + total_fp * PHANTOM_COLLISION_RATE * COST_PER_PHANTOM_COLLISION
    telemetry_cost = TELEMETRY_COST if decision["telemetry"] == "full" else 0
    cash_change = revenue - opex - invest_cost - incident_cost - telemetry_cost

    # Trust (the public sees real incidents, whatever the dashboard logs) and rider rating
    trust_change = TRUST_RECOVERY * (1 if trust < TRUST_BASELINE else 0) - TRUST_PER_MISS * total_fn - TRUST_PER_PHANTOM * total_fp
    fp_per_1000_rides = total_fp / (rides / 1000) if rides else 0
    new_rating = max(1.0, min(5.0, 4.9 - 3.0 * fp_per_1000_rides)) if operating else rating

    new["cash"] = state["cash"] + cash_change
    new["trust"] = max(0.0, min(100.0, trust + trust_change))
    new["rider_rating"] = new_rating

    if invest == "fog_data":
        new["fog_data"] = min(state["fog_data"] + 1, FOG_DATA_MAX)
        notes.append("Rare-case fog data bought: your fog curve rises next quarter.")
    elif invest == "radar" and state["stack"] == "vision":
        new["stack"] = "hybrid"
        notes.append("Radar retrofit done: you run as a hybrid next quarter.")
    elif invest == "lidar" and state["stack"] != "fusion":
        new["stack"] = "fusion"
        new["offline_quarters"] = 1
        notes.append("Lidar ordered: the fleet goes offline next quarter for installation, then runs as fusion.")

    if operating and results["fog"]["fn_true"] > results["fog"]["fn_logged"]:
        notes.append(f"Fog: your dashboard logged {results['fog']['fn_logged']} missed pedestrians.")

    results.update({
        "cash_change": cash_change, "trust_change": trust_change, "rider_rating": new_rating,
        "revenue": revenue, "incident_cost": incident_cost, "invest_cost": invest_cost, "notes": notes,
    })
    return new, results
