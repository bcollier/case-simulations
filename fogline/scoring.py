"""Learning measures: pre/post check scoring and in-game measures G1-G5
(docs/assessment.md). Statuses: "shown", "partly", "not yet".

G1 (LO1) threshold:  in quarters run on fog nights, the true catch rate met 95%
                     (judged at the 3-decimal precision students see) without flagging
                     far more than needed (recall < OVERFLAG_RECALL), AND the team kept
                     stalls within the permit limit (the false-alarm side of the trade-off).
G2 (LO2) stages:     the student named the Prediction Machines stage of their
                     main move correctly (threshold/fog service = Judgment,
                     team = Action, upgrade = Prediction or Data, measurement = Outcome).
G3 (LO3) curve:      when the current stack could not reach 95% within the team's
                     capacity, the student staffed up, upgraded or paused rather
                     than raising the threshold below the permit.
G4 (LO4) evaluation: briefing-folder ratings (4 of 5 match) and replay review in
                     at least 2 quarters.
LO5 comes from the debrief rubric.
"""
from . import engine, game
from .scenario import CHECK_ITEMS, EVIDENCE_CARDS

OVERFLAG_RECALL = 0.985   # catching more than this means the threshold was set far lower than the floor needed
NUMBER_TOLERANCE = 0.02   # pre/post numeric answers within this of the key count as right
RUBRIC_SHOWN_AT, RUBRIC_PARTLY_AT = 4, 2   # LO5: average debrief rubric total (0-6) for "shown" / "partly"

LEVER_STAGES = {"threshold": {"Judgment"}, "fog_service": {"Judgment"}, "team": {"Action"},
                "invest": {"Prediction", "Data"}, "measure": {"Outcome", "Data"}}


def score_check(form: str, answers: dict) -> dict:
    """Score a pre/post check. Returns per-item 0/1 (numbers allow a 0.02 tolerance)
    and per-objective totals. Free-text items are scored separately (rubric)."""
    per_item, per_lo = {}, {}
    for item in CHECK_ITEMS[form]:
        if item["kind"] == "text":
            continue
        per_item[item["id"]] = 1 if _is_right(item, answers.get(item["id"])) else 0
        right_and_total = per_lo.setdefault(item["lo"], [0, 0])
        right_and_total[0] += per_item[item["id"]]
        right_and_total[1] += 1
    return {"items": per_item, "by_lo": per_lo, "total": sum(per_item.values()), "max": len(per_item)}


def _is_right(item: dict, answer) -> bool:
    """One check item: number pairs must each be within NUMBER_TOLERANCE; other kinds must match exactly."""
    if item["kind"] != "numbers":
        return answer == item["answer"]
    if not isinstance(answer, dict):
        return False
    for field in item["fields"]:
        typed = _num(answer.get(field))
        # "not <=" rather than ">" so a typed "nan" is wrong, not right
        if typed is None or not abs(typed - item["answer"][field]) <= NUMBER_TOLERANCE:
            return False
    return True


def _num(x):
    """A typed answer as a 0..1 number ("40" and "0.40" both mean 0.40), or None."""
    try:
        v = float(x)
        return v / 100 if v > 1 else v  # accept 40 or 0.40
    except (TypeError, ValueError):
        return None


def _status(hits: int, total: int, shown_at: float = 0.75, partly_at: float = 0.5) -> str:
    """Map the share of hits to "shown", "partly" or "not yet"."""
    if total == 0:
        return "not yet"
    share = hits / total
    return "shown" if share >= shown_at else "partly" if share >= partly_at else "not yet"


def g1_threshold(run: dict) -> dict:
    """LO1: in each quarter run on fog nights, met the 95% floor without over-flagging AND kept
    stalls within the permit limit. Both sides of the trade-off have to hold."""
    qs = [q for q in run["quarters"] if q["results"]["operated"]]
    hits = sum(1 for q in qs if _met_floor_efficiently(q["results"]))
    return {"hits": hits, "of": len(qs), "status": _status(hits, len(qs))}


def _met_floor_efficiently(results: dict) -> bool:
    """Caught at least 95% but not far more (OVERFLAG_RECALL), and kept stalls within the permit."""
    recall = round(results["recall"], 3)   # the precision students see, same as the permit check
    return engine.PERMIT_RECALL <= recall < OVERFLAG_RECALL and bool(results["permit"]["stalls_ok"])


def g2_stages(run: dict) -> dict:
    """LO2: named the Prediction Machines stage of their main move correctly."""
    qs = run["quarters"]
    hits = sum(1 for q in qs if q["decision"].get("main_stage") in LEVER_STAGES.get(q["decision"].get("main_lever"), set()))
    return {"hits": hits, "of": len(qs), "status": _status(hits, len(qs))}


def g3_curve(run: dict) -> dict:
    """LO3: when the threshold alone couldn't satisfy both rules, staffed up, upgraded or paused
    instead of dropping below the floor. Quarters where the threshold alone could work aren't tested."""
    hits = tested = 0
    for q in run["quarters"]:
        b, d, r = q["before"], q["decision"], q["results"]
        t95 = q["permit_threshold"]
        need = engine.night(b["stack"], t95, b["fog_data"], r["per_night"]["hazards"] or 1, d["team"])
        if need["flags"] <= need["capacity"]:
            continue  # the threshold alone could meet both rules: nothing to test
        tested += 1
        addressed = game.met_permit(r) or d["invest"] in ("radar", "lidar", "fog_data")
        hits += 1 if addressed else 0
    return {"hits": hits, "of": tested, "status": _status(hits, tested) if tested else "shown"}


def g4_evaluation(run: dict) -> dict:
    """LO4: judged the briefing folder like an expert and paid for replay review at least twice."""
    ratings = run.get("evidence", {})
    right = sum(1 for c in EVIDENCE_CARDS if ratings.get(c["id"], {}).get("rating") == c["key"])
    replays = sum(1 for q in run["quarters"] if q["decision"]["measure"] == "replay")
    parts = (right >= len(EVIDENCE_CARDS) - 1) + (replays >= 2)
    return {"hits": right, "of": len(EVIDENCE_CARDS), "replay_quarters": replays,
            "status": "shown" if parts == 2 else "partly" if parts == 1 else "not yet"}


def objective_status(run: dict, rubric_avg: float = None) -> dict:
    """Status per learning objective for the final screen."""
    g = {"G1": g1_threshold(run), "G2": g2_stages(run), "G3": g3_curve(run), "G4": g4_evaluation(run)}
    if rubric_avg is None:
        lo5 = "not yet"
    else:
        lo5 = "shown" if rubric_avg >= RUBRIC_SHOWN_AT else "partly" if rubric_avg >= RUBRIC_PARTLY_AT else "not yet"
    return {"measures": g, "objectives": {1: g["G1"]["status"], 2: g["G2"]["status"], 3: g["G3"]["status"],
                                          4: g["G4"]["status"], 5: lo5}}
