"""The Fog Line: detector model and quarter step function (v1.0).

Written with Claude Code for version 1.0. Ben's hand-written contribution is a
v1.1 feature, added after 1.0 works (see PROMPT_LOG.md). The contract these
functions satisfy is checked by tests/test_engine.py.

The decision students make
--------------------------
On fog nights the car's hazard detector is unsure. When an object's hazard
score is above the student's threshold, the car slows and flags it to a
remote-assist operator. The city's permit sets two rules for fog nights:

    1. Safety:  flag at least 95% of real hazards (recall >= 0.95).
    2. Traffic: no more than 10 stalled cars a night. A flag the remote team
       cannot answer leaves the car stopped in its lane (false alarms fill the
       queue, so low precision causes stalls).

Lowering the threshold raises recall but buries the team in false alarms.
Hiring operators, upgrading sensors, labeling fog footage or pausing fog
service are the other levers.

Detector model (equal-variance binormal, the textbook ROC model)
----------------------------------------------------------------
Real hazards score Normal(d', 1); look-alikes (steam, signs, shadows, bags)
score Normal(0, 1). d' is the detector's separation: sensors and labeled fog
data raise it (move the curve); the threshold sets the score cutoff (move
along it).
    recall = 1 - Phi(c - d'),  false-alarm rate = 1 - Phi(c),
    precision = flagged hazards / all flags.
All numbers are illustrative, anchored loosely on the case exhibits.
"""
import math

# Separation (d') in fog by stack. Cameras lose most in fog (case Exhibit 4).
SEPARATION = {"vision": 2.00, "hybrid": 2.70, "fusion": 3.40}
FOG_DATA_GAIN = 0.20          # d' gained per quarter of labeled fog footage
FOG_DATA_MAX = 4
LOOKALIKES_PER_HAZARD = 12    # in fog, a dozen harmless shapes for every real hazard
CUTOFF_MIN, CUTOFF_MAX = -0.5, 3.5   # threshold 0..1 maps to a score cutoff

# Permit rules (fog nights)
PERMIT_RECALL = 0.95
PERMIT_STALLS_PER_NIGHT = 10

# Remote assist
FLAGS_PER_OPERATOR_NIGHT = 30
OPERATOR_COST = 90_000            # per operator per quarter (night shifts, standby, training)

# Economics (per quarter)
FLEET = 140
REVENUE_PER_CAR = 31_500          # ~$126K a year per robotaxi (case)
FOG_NIGHT_REVENUE_PER_CAR = 600   # fares lost per car per paused fog night (fog nights are peak demand)
OPEX_PER_CAR = 20_000
OPEX_FIXED = 1_200_000
LABEL_COST = 300_000              # label this quarter's fog footage
RETROFIT_PER_CAR = {"radar": 3_000}   # lidar price comes from the quarter
RETROFIT_DOWNTIME = 0.25          # share of fleet in the shop the quarter after a lidar retrofit
REPLAY_COST = 80_000              # review replays of every fog night
INCIDENT_SHARE = 0.08             # share of unflagged hazards that become a reported close call
INCIDENT_COST = 250_000           # investigation, claims, downtime

# City trust (0-100) and rider rating (1-5)
TRUST_START_TARGET = 80.0
TRUST_RECOVERY = 3.0
TRUST_PER_INCIDENT = 3.0
TRUST_PER_STALL_OVER = 0.03       # per stall beyond the permit limit
RATING_BASE = 4.8
RATING_PER_STALL = 0.0012
RATING_PAUSE = 0.15


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def separation(stack: str, fog_data: int) -> float:
    return SEPARATION[stack] + FOG_DATA_GAIN * min(fog_data, FOG_DATA_MAX)


def cutoff(threshold: float) -> float:
    return CUTOFF_MIN + (CUTOFF_MAX - CUTOFF_MIN) * threshold


def operating_point(stack: str, threshold: float, fog_data: int = 0) -> dict:
    """Recall, false-alarm rate and precision in fog at a threshold (0..1)."""
    d, c = separation(stack, fog_data), cutoff(threshold)
    recall = 1 - _phi(c - d)
    fpr = 1 - _phi(c)
    flags = recall + LOOKALIKES_PER_HAZARD * fpr
    precision = recall / flags if flags > 0 else 1.0
    return {"recall": recall, "fpr": fpr, "precision": precision}


def threshold_for_recall(stack: str, fog_data: int, recall: float = PERMIT_RECALL) -> float:
    """Highest threshold that still flags `recall` of real hazards."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if operating_point(stack, mid, fog_data)["recall"] >= recall:
            lo = mid
        else:
            hi = mid
    return lo


def night(stack: str, threshold: float, fog_data: int, hazards: float, team: int) -> dict:
    """Expected counts for one fog night across the active fleet."""
    op = operating_point(stack, threshold, fog_data)
    lookalikes = hazards * LOOKALIKES_PER_HAZARD
    tp, fp = hazards * op["recall"], lookalikes * op["fpr"]
    flags, capacity = tp + fp, team * FLAGS_PER_OPERATOR_NIGHT
    return {**op, "hazards": hazards, "lookalikes": lookalikes, "tp": tp, "fp": fp, "fn": hazards - tp,
            "tn": lookalikes - fp, "flags": flags, "capacity": capacity, "stalls": max(0.0, flags - capacity)}


def step(state: dict, decision: dict, quarter: dict) -> tuple:
    """Play one quarter. Returns (new_state, results). Deterministic.

    decision: threshold (0..1), team (operators), fog_service ("operate" | "pause"),
              invest ("none" | "fog_data" | "radar" | "lidar"), measure ("incidents" | "replay").
    Upgrades bought this quarter take effect next quarter.
    """
    s = dict(state)
    stack, fog_data = s["stack"], s["fog_data"]
    operate = decision["fog_service"] == "operate"
    in_shop = RETROFIT_DOWNTIME if s.get("retrofit") else 0.0
    active = s["cars"] * (1 - in_shop)
    nights = quarter["fog_nights"]
    hazards = quarter["hazards_per_night"] * active / FLEET
    team, invest = int(decision["team"]), decision["invest"]

    n = night(stack, decision["threshold"], fog_data, hazards, team)
    if operate:
        tot = {k: round(n[k] * nights) for k in ("hazards", "tp", "fp", "fn", "tn", "flags", "stalls")}
        tot["incidents"] = round(tot["fn"] * INCIDENT_SHARE)
    else:
        tot = {k: 0 for k in ("hazards", "tp", "fp", "fn", "tn", "flags", "stalls", "incidents")}

    revenue = active * REVENUE_PER_CAR - (0 if operate else active * FOG_NIGHT_REVENUE_PER_CAR * nights)
    retrofit = {"radar": RETROFIT_PER_CAR["radar"], "lidar": quarter["lidar_price_per_car"]}.get(invest, 0)
    labeling = LABEL_COST if invest == "fog_data" and operate else 0
    costs = {
        "operations": s["cars"] * OPEX_PER_CAR + OPEX_FIXED,
        "remote_team": team * OPERATOR_COST,
        "upgrade": retrofit * s["cars"] + labeling,
        "replay_review": REPLAY_COST if decision["measure"] == "replay" else 0,
        "incidents": tot["incidents"] * INCIDENT_COST,
    }
    cash_change = round(revenue - sum(costs.values()))

    stalls_over = max(0, tot["stalls"] - PERMIT_STALLS_PER_NIGHT * nights) if operate else 0
    trust_change = TRUST_RECOVERY * (1 if s["city_trust"] < TRUST_START_TARGET else 0) \
        - TRUST_PER_INCIDENT * tot["incidents"] - TRUST_PER_STALL_OVER * stalls_over
    rating = RATING_BASE - RATING_PER_STALL * tot["stalls"] - (0 if operate else RATING_PAUSE) \
        - 0.05 * tot["incidents"]

    recall_true = n["recall"] if operate else None
    stalls_per_night = n["stalls"] if operate else 0.0
    permit = {
        "operated": operate,
        "recall_ok": None if not operate else recall_true >= PERMIT_RECALL - 1e-9,
        "stalls_ok": stalls_per_night <= PERMIT_STALLS_PER_NIGHT + 1e-9,
    }
    replay = decision["measure"] == "replay"
    results = {
        "operated": operate,
        "fog_nights": nights,
        "counts": tot,                                    # true counts; fn is hidden unless replay review
        "per_night": {k: round(n[k], 1) for k in ("hazards", "flags", "capacity", "stalls")},
        "recall": round(recall_true, 3) if operate else None,
        "precision": round(n["precision"], 3) if operate else None,
        "measured": {"fn": tot["fn"] if replay else None, "recall": round(recall_true, 3) if (replay and operate) else None,
                     "incidents": tot["incidents"]},
        "permit": permit,
        "revenue": round(revenue),
        "costs": costs,
        "cash_change": cash_change,
        "trust_change": round(trust_change, 1),
        "rider_rating": round(max(1.0, min(5.0, rating)), 2),
        "notes": [],
    }

    notes = results["notes"]
    if operate:
        if n["stalls"] > 0.5:
            notes.append(f"Your detector raised about {n['flags']:.0f} flags a fog night; your {team} operators can answer {n['capacity']:.0f}. "
                         f"The rest left cars stopped in their lanes: about {n['stalls']:.0f} stalls a night.")
        else:
            notes.append(f"Your team answered every flag: about {n['flags']:.0f} a night against capacity for {n['capacity']:.0f}.")
        if tot["incidents"]:
            notes.append(f"{tot['incidents']} reported close call{'s' if tot['incidents'] > 1 else ''} with a pedestrian or cyclist the car never flagged.")
    else:
        notes.append(f"You paused service on {nights} fog nights: about ${active * FOG_NIGHT_REVENUE_PER_CAR * nights / 1e6:.2f}M in fares lost, "
                     "and no fog footage to learn from.")
    if s.get("retrofit"):
        notes.append(f"A quarter of the fleet was in the shop for the lidar retrofit.")

    # State for next quarter
    s["cash"] += cash_change
    s["city_trust"] = round(max(0.0, min(100.0, s["city_trust"] + trust_change)), 1)
    s["rider_rating"] = results["rider_rating"]
    s["team"] = team
    s["retrofit"] = False
    if invest == "fog_data" and operate:
        s["fog_data"] = fog_data + 1
    elif invest == "fog_data":
        notes.append("No fog footage this quarter, so there was nothing to label. The $300K was not spent.")
    if invest == "radar" and stack == "vision":
        s["stack"] = "hybrid"
    if invest == "lidar" and stack != "fusion":
        s["stack"] = "fusion"
        s["retrofit"] = True
    return s, results
