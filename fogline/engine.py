"""The Fog Line: the detector model and one quarter of the game (v1.0).

Pure functions, no I/O: everything here is deterministic and tested in
tests/test_engine.py. Written with Claude Code for version 1.0; Ben's
hand-written contribution is a v1.1 feature (see PROMPT_LOG.md).

The decision students make
--------------------------
In fog the car's cameras see many shapes they aren't sure about: an uncertain
sighting. Most are steam, signs or shadows; some are real people. When a shape's
score is above the student's threshold, the car slows and asks a remote-assist
operator to double-check it. A sighting that isn't double-checked is not a
collision: the car keeps its normal caution, and only rarely (about 1 in 250)
does an unchecked person turn into a reported close call. The city's permit
sets two rules for fog nights:

    1. Safety:  double-check at least 95% of uncertain sightings that are real
       people (recall >= 0.95). A normal operations standard, like a hospital
       requiring that 95% of possible-sepsis alerts get a nurse's review.
    2. Traffic: no more than 10 stalled cars a night. Checks the team can't
       answer in time leave cars waiting; about 1 in 20 waits long enough to
       block a lane (false alarms fill the queue, so low precision causes stalls).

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
from random import Random

# Separation (d') in fog by stack. Cameras lose most in fog (case Exhibit 4).
SEPARATION = {"vision": 2.00, "hybrid": 2.70, "fusion": 3.40}
FOG_DATA_GAIN = 0.20          # d' gained per quarter of labeled fog footage
FOG_DATA_MAX = 4               # labeling stops helping after four quarters
LOOKALIKES_PER_HAZARD = 12    # in fog, a dozen harmless shapes for every real hazard
CUTOFF_MIN, CUTOFF_MAX = -0.5, 3.5   # threshold 0..1 maps to a score cutoff

# Permit rules (fog nights)
PERMIT_RECALL = 0.95
PERMIT_STALLS_PER_NIGHT = 10

# Remote assist
FLAGS_PER_OPERATOR_NIGHT = 600   # about one check a minute over a 10-hour fog night
OPERATOR_COST = 40_000            # per operator seat per quarter (night-shift coverage, standby, training)
STALL_SHARE = 1 / 20              # unanswered checks that leave a car blocking a lane

# Economics (per quarter)
FLEET = 140
REVENUE_PER_CAR = 31_500          # ~$126K a year per robotaxi (case)
FOG_NIGHT_REVENUE_PER_CAR = 200   # fares lost per car per paused fog night (evening peak)
OPEX_PER_CAR = 20_000
OPEX_FIXED = 1_200_000
LABEL_COST = 150_000              # label this quarter's fog footage
RETROFIT_PER_CAR = {"radar": 3_000}   # lidar price comes from the quarter
RETROFIT_DOWNTIME = 0.08          # share of fleet out of service the quarter after a lidar retrofit (about a week per car, rotating)
REPLAY_COST = 80_000              # review replays of every fog night
INCIDENT_SHARE = 0.004            # about 1 in 250 unchecked sightings of a person becomes a reported close call
INCIDENT_COST = 60_000            # investigation, insurance and downtime per close call
CHECK_COST = 3                    # each check slows a trip: rider delay credits and lost ride time

# City trust (0-100) and rider rating (1-5)
TRUST_START_TARGET = 80.0
TRUST_RECOVERY = 3.0
TRUST_PER_INCIDENT = 3.0
TRUST_PER_STALL_OVER = 0.03       # per stall beyond the permit limit
RATING_BASE = 4.8
RATING_PER_STALL = 0.0012
RATING_PAUSE = 0.15
RATING_PER_INCIDENT = 0.05
RATING_MIN, RATING_MAX = 1.0, 5.0
TRUST_MIN, TRUST_MAX = 0.0, 100.0
NOTE_STALL_FLOOR = 0.5            # below this many stalls a night, the note says the team kept up
BISECTION_STEPS = 40              # halvings in threshold_for_recall: far finer than the 3 decimals students see
STALL_TOLERANCE = 1e-9            # float slack so exactly 10.0 stalls a night still counts as within the permit


# ---------------------------------------------------------------------------
# Detector model
# ---------------------------------------------------------------------------

def _phi(x: float) -> float:
    """Standard normal cumulative distribution function."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def separation(stack: str, fog_data: int) -> float:
    """How far apart real hazards and look-alikes score (d') for a sensor stack and labeled fog data."""
    return SEPARATION[stack] + FOG_DATA_GAIN * min(fog_data, FOG_DATA_MAX)


def cutoff(threshold: float) -> float:
    """Map the student's 0..1 threshold slider onto the detector's score scale."""
    return CUTOFF_MIN + (CUTOFF_MAX - CUTOFF_MIN) * threshold


def operating_point(stack: str, threshold: float, fog_data: int = 0) -> dict:
    """Recall, false-alarm rate and precision on fog nights at a threshold (0..1).

    Precision counts look-alikes at their real frequency: a dozen for every hazard.
    """
    d, c = separation(stack, fog_data), cutoff(threshold)
    recall = 1 - _phi(c - d)
    fpr = 1 - _phi(c)
    flags = recall + LOOKALIKES_PER_HAZARD * fpr
    precision = recall / flags if flags > 0 else 1.0
    return {"recall": recall, "fpr": fpr, "precision": precision}


def threshold_for_recall(stack: str, fog_data: int, recall: float = PERMIT_RECALL) -> float:
    """Highest threshold that still flags `recall` of real hazards (bisection; recall falls as threshold rises)."""
    lo, hi = 0.0, 1.0
    for _ in range(BISECTION_STEPS):
        mid = (lo + hi) / 2
        if operating_point(stack, mid, fog_data)["recall"] >= recall:
            lo = mid
        else:
            hi = mid
    return lo


def night(stack: str, threshold: float, fog_data: int, hazards: float, team: int) -> dict:
    """Expected counts for one fog night across the active fleet.

    Returns the operating point plus the confusion matrix (tp, fp, fn, tn), the
    flags sent to remote assist, the team's capacity, and the stalls (flags nobody answered).
    """
    op = operating_point(stack, threshold, fog_data)
    lookalikes = hazards * LOOKALIKES_PER_HAZARD
    tp, fp = hazards * op["recall"], lookalikes * op["fpr"]
    flags, capacity = tp + fp, team * FLAGS_PER_OPERATOR_NIGHT
    return {**op, "hazards": hazards, "lookalikes": lookalikes, "tp": tp, "fp": fp, "fn": hazards - tp,
            "tn": lookalikes - fp, "flags": flags, "capacity": capacity,
            "stalls": max(0.0, flags - capacity) * STALL_SHARE}


# ---------------------------------------------------------------------------
# One quarter
# ---------------------------------------------------------------------------

COUNT_KEYS = ("hazards", "tp", "fp", "fn", "tn", "flags", "stalls")


def step(state: dict, decision: dict, quarter: dict, fog_seed: int | None = None) -> tuple:
    """Play one quarter. Returns (new_state, results), reproducible at a given seed.

    decision: threshold (0..1), team (operators), fog_service ("operate" | "pause"),
              invest ("none" | "fog_data" | "radar" | "lidar"), measure ("incidents" | "replay").
    Upgrades bought this quarter take effect next quarter.
    """
    operate = decision["fog_service"] == "operate"
    team = int(decision["team"])
    active = active_cars(state)
    n = night(state["stack"], decision["threshold"], state["fog_data"],
              quarter["hazards_per_night"] * active / FLEET, team)
    if operate and fog_seed is not None:
        n = _observe(n, quarter["fog_nights"], Random(fog_seed))
    counts = _quarter_counts(n, quarter["fog_nights"], operate)

    revenue = _revenue(active, quarter["fog_nights"], operate)
    costs = _costs(state, decision, quarter, counts, operate, team)
    trust_change, rating = _trust_and_rating(state, counts, quarter["fog_nights"], operate)

    results = _results(decision, quarter, n, counts, operate, revenue, costs, trust_change, rating)
    results["notes"] = _notes(state, decision, quarter, n, counts, operate, team, active)
    return _next_state(state, decision, results, trust_change, operate, team), results


def _observe(forecast: dict, nights: int, rng: Random) -> dict:
    """Realize the private fog-night observations from the public expected rates."""
    hazards = round(forecast["hazards"] * nights * rng.uniform(0.96, 1.04))
    shapes = round(forecast["lookalikes"] * nights * rng.uniform(0.96, 1.04))
    tp = rng.binomialvariate(hazards, forecast["recall"])
    fp = rng.binomialvariate(shapes, forecast["fpr"])
    flags = (tp + fp) / nights
    return {**forecast, "hazards": hazards / nights, "lookalikes": shapes / nights,
            "recall": tp / hazards if hazards else 0.0, "precision": tp / (tp + fp) if tp + fp else 1.0,
            "tp": tp / nights, "fp": fp / nights, "fn": (hazards - tp) / nights, "tn": (shapes - fp) / nights,
            "flags": flags, "stalls": max(0.0, flags - forecast["capacity"]) * STALL_SHARE}


def active_cars(state: dict) -> float:
    """Cars on the road this quarter: a lidar retrofit keeps part of the fleet in the shop."""
    in_shop = RETROFIT_DOWNTIME if state.get("retrofit") else 0.0
    return state["cars"] * (1 - in_shop)


def _quarter_counts(n: dict, nights: int, operate: bool) -> dict:
    """True confusion-matrix totals for the quarter, plus the close calls that got reported."""
    if not operate:
        return {k: 0 for k in COUNT_KEYS + ("incidents",)}
    counts = {k: round(n[k] * nights) for k in COUNT_KEYS}
    counts["incidents"] = round(counts["fn"] * INCIDENT_SHARE)
    return counts


def _revenue(active: float, nights: int, operate: bool) -> float:
    """Fares for the quarter; pausing fog nights gives up the peak-demand fares on those nights."""
    lost = 0 if operate else active * FOG_NIGHT_REVENUE_PER_CAR * nights
    return active * REVENUE_PER_CAR - lost


def _costs(state: dict, decision: dict, quarter: dict, counts: dict, operate: bool, team: int) -> dict:
    """Every cost line for the quarter. Labeling only happens if there was fog footage to label."""
    invest = decision["invest"]
    retrofit = {"radar": RETROFIT_PER_CAR["radar"], "lidar": quarter["lidar_price_per_car"]}.get(invest, 0)
    labeling = LABEL_COST if invest == "fog_data" and operate else 0
    return {
        "operations": state["cars"] * OPEX_PER_CAR + OPEX_FIXED,
        "remote_team": team * OPERATOR_COST,
        "upgrade": retrofit * state["cars"] + labeling,
        "replay_review": REPLAY_COST if operate and decision["measure"] == "replay" else 0,
        "incidents": counts["incidents"] * INCIDENT_COST,
        "check_delays": round(counts["flags"] * CHECK_COST),
    }


def _trust_and_rating(state: dict, counts: dict, nights: int, operate: bool) -> tuple:
    """City trust change and rider rating. Close calls and stalls beyond the permit limit cost trust;
    stalls, close calls and paused nights cost rating. Trust recovers a little in any quarter below target."""
    stalls_over = max(0, counts["stalls"] - PERMIT_STALLS_PER_NIGHT * nights) if operate else 0
    recovery = TRUST_RECOVERY * (1 if state["city_trust"] < TRUST_START_TARGET else 0)
    trust_change = recovery - TRUST_PER_INCIDENT * counts["incidents"] - TRUST_PER_STALL_OVER * stalls_over
    rating = RATING_BASE - RATING_PER_STALL * counts["stalls"] - (0 if operate else RATING_PAUSE) \
        - RATING_PER_INCIDENT * counts["incidents"]
    return trust_change, rating


def _results(decision: dict, quarter: dict, n: dict, counts: dict, operate: bool, revenue: float,
             costs: dict, trust_change: float, rating: float) -> dict:
    """The quarter's results record. `counts` are true numbers; `measured` is what the student could see."""
    replay = operate and decision["measure"] == "replay"
    recall = n["recall"] if operate else None
    stalls_per_night = n["stalls"] if operate else 0.0
    # Flagging a sighting (recall) is not the same as a human answering it: flags beyond the team's
    # capacity go unanswered, so the share answered in time is an operational measure of its own.
    answered_share = min(1.0, n["capacity"] / n["flags"]) if operate and n["flags"] > 0 else None
    return {
        "operated": operate,
        "fog_nights": quarter["fog_nights"],
        "counts": counts,
        "per_night": {k: round(n[k], 1) if operate or k == "capacity" else 0
                      for k in ("hazards", "flags", "capacity", "stalls")},
        "recall": round(recall, 3) if operate else None,
        "precision": round(n["precision"], 3) if operate else None,
        "answered": {"share": round(answered_share, 3), "people": round(counts["tp"] * answered_share)}
                    if answered_share is not None else None,
        "measured": {"fn": counts["fn"] if replay else None,
                     "recall": round(recall, 3) if (replay and operate) else None,
                     "incidents": counts["incidents"]},
        "permit": {
            "operated": operate,
            # Judged at the precision students see (95.0%), so a threshold shown as meeting the floor does.
            "recall_ok": None if not operate else meets_recall(recall),
            "stalls_ok": stalls_per_night <= PERMIT_STALLS_PER_NIGHT + STALL_TOLERANCE,
        },
        "revenue": round(revenue),
        "costs": costs,
        "cash_change": round(revenue - sum(costs.values())),
        "trust_change": round(trust_change, 1),
        "rider_rating": round(max(RATING_MIN, min(RATING_MAX, rating)), 2),
        "notes": [],
    }


def meets_recall(recall: float) -> bool:
    """Judge the permit to the same tenth of a percent shown to students."""
    return round(recall, 3) >= PERMIT_RECALL


def _notes(state: dict, decision: dict, quarter: dict, n: dict, counts: dict, operate: bool,
           team: int, active: float) -> list:
    """Plain-language explanations of what drove the quarter, for the results screen."""
    notes, nights = [], quarter["fog_nights"]
    if operate:
        if n["stalls"] > NOTE_STALL_FLOOR:
            notes.append(f"Your cars asked for about {n['flags']:,.0f} checks a fog night; "
                         f"your {team} operators can clear {n['capacity']:,.0f}. "
                         f"The backlog left cars waiting, and about {n['stalls']:.0f} a night waited long enough to block a lane.")
        else:
            notes.append(f"Your team cleared every check: about {n['flags']:,.0f} a night "
                         f"against capacity for {n['capacity']:,.0f}.")
        if counts["incidents"]:
            plural = "s" if counts["incidents"] > 1 else ""
            notes.append(f"{counts['incidents']} reported close call{plural} "
                         "with a pedestrian or cyclist the car didn't ask a human to double-check.")
    else:
        lost = active * FOG_NIGHT_REVENUE_PER_CAR * nights
        notes.append(f"You paused service on {nights} fog nights: about ${lost / 1e6:.2f}M in fares lost, "
                     "and no fog footage to learn from.")
    if state.get("retrofit"):
        notes.append(f"About {RETROFIT_DOWNTIME:.0%} of the fleet was in the shop for the lidar retrofit.")
    if decision["invest"] == "fog_data" and not operate:
        notes.append(f"No fog footage this quarter, so there was nothing to label. The ${LABEL_COST // 1000}K was not spent.")
    return notes


def _next_state(state: dict, decision: dict, results: dict, trust_change: float, operate: bool, team: int) -> dict:
    """The company going into next quarter. Upgrades bought now take effect then.
    City trust moves by the unrounded change; the results show it rounded."""
    s = dict(state)
    invest, stack = decision["invest"], state["stack"]
    s["cash"] += results["cash_change"]
    s["city_trust"] = round(max(TRUST_MIN, min(TRUST_MAX, s["city_trust"] + trust_change)), 1)
    s["rider_rating"] = results["rider_rating"]
    s["team"] = team
    s["retrofit"] = False
    if invest == "fog_data" and operate:
        s["fog_data"] = state["fog_data"] + 1
    if invest == "radar" and stack == "vision":
        s["stack"] = "hybrid"
    if invest == "lidar" and stack != "fusion":
        s["stack"] = "fusion"
        s["retrofit"] = True
    return s
