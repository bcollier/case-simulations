"""Learning measures: pre/post check scoring and in-game measures G1-G5
(docs/assessment.md). Statuses: "shown", "partly", "not yet".
"""
from .scenario import CHECK_ITEMS, EVIDENCE_CARDS


def score_check(form: str, answers: dict) -> dict:
    """Score a pre/post check. Returns per-item 0/1 (numbers allow a 0.02 tolerance)
    and per-objective totals. Free-text items are scored separately (rubric)."""
    items, per_item, per_lo = CHECK_ITEMS[form], {}, {}
    for it in items:
        if it["kind"] == "text":
            continue
        a = answers.get(it["id"])
        if it["kind"] == "numbers":
            ok = isinstance(a, dict) and all(
                _num(a.get(f)) is not None and abs(_num(a.get(f)) - it["answer"][f]) <= 0.02 for f in it["fields"])
        elif it["kind"] == "choice":
            ok = a == it["answer"]
        else:  # sort
            ok = a == it["answer"]
        per_item[it["id"]] = 1 if ok else 0
        per_lo.setdefault(it["lo"], [0, 0])
        per_lo[it["lo"]][0] += per_item[it["id"]]
        per_lo[it["lo"]][1] += 1
    return {"items": per_item, "by_lo": per_lo, "total": sum(per_item.values()), "max": len(per_item)}


def _num(x):
    try:
        v = float(x)
        return v / 100 if v > 1 else v  # accept 40 or 0.40
    except (TypeError, ValueError):
        return None


def _status(hits: int, total: int, shown_at: float, partly_at: float) -> str:
    if total == 0:
        return "not yet"
    share = hits / total
    return "shown" if share >= shown_at else "partly" if share >= partly_at else "not yet"


def g1_threshold_consistency(run):
    stated = run.get("stated_ratio")
    hits = 0
    for q in run["quarters"]:
        implied = q["implied_ratio"]["fog"]
        explained = q["decision"].get("expect_stage") == "Judgment" and len(q["decision"].get("expect_text", "")) > 20
        if stated and implied and (stated / 2 <= implied <= stated * 2 or explained):
            hits += 1
    return {"hits": hits, "of": len(run["quarters"]), "status": _status(hits, len(run["quarters"]), 0.75, 0.5)}


def g2_condition_awareness(run):
    hits = sum(1 for q in run["quarters"]
               if abs(q["decision"]["fog_threshold"] - q["decision"]["clear_threshold"]) >= 0.1)
    return {"hits": hits, "of": len(run["quarters"]), "status": _status(hits, len(run["quarters"]), 0.75, 0.5)}


def _changed_stages(prev, cur):
    stages = set()
    if prev is None or abs(cur["clear_threshold"] - prev["clear_threshold"]) >= 0.05 \
            or abs(cur["fog_threshold"] - prev["fog_threshold"]) >= 0.05:
        stages.add("Judgment")
    if cur["invest"] != "none":
        stages.update({"Data", "Prediction"})
    if prev is None or cur["telemetry"] != prev["telemetry"]:
        stages.update({"Outcome", "Data"})
    return stages


def g3_stage_tags(run):
    hits, prev = 0, None
    for q in run["quarters"]:
        d = q["decision"]
        if d.get("expect_stage") in _changed_stages(prev, d):
            hits += 1
        prev = d
    return {"hits": hits, "of": len(run["quarters"]), "status": _status(hits, len(run["quarters"]), 0.75, 0.5)}


def g4_investment_fit(run):
    hits, prev_results = 0, None
    for q in run["quarters"]:
        invested_fog = q["decision"]["invest"] in ("fog_data", "radar", "lidar")
        if prev_results is None:
            fog_dominated = True  # Q1: the briefing says fog season is coming
        else:
            fog_err = prev_results["fog"]["fn_true"] * 20 + prev_results["fog"]["fp"]
            clear_err = prev_results["clear"]["fn_true"] * 20 + prev_results["clear"]["fp"]
            fog_dominated = fog_err > clear_err
        if invested_fog == fog_dominated:
            hits += 1
        prev_results = q["results"]
    return {"hits": hits, "of": len(run["quarters"]), "status": _status(hits, len(run["quarters"]), 0.75, 0.5)}


def g5_evidence(run):
    ratings = run.get("evidence", {})
    hits = sum(1 for c in EVIDENCE_CARDS if ratings.get(c["id"], {}).get("rating") == c["key"])
    return {"hits": hits, "of": len(EVIDENCE_CARDS), "status": "shown" if hits >= 5 else "partly" if hits >= 3 else "not yet"}


def objective_status(run, rubric_avg=None):
    """Status per learning objective for the final screen."""
    g = {"G1": g1_threshold_consistency(run), "G2": g2_condition_awareness(run),
         "G3": g3_stage_tags(run), "G4": g4_investment_fit(run), "G5": g5_evidence(run)}
    rank = {"not yet": 0, "partly": 1, "shown": 2}
    inv = {v: k for k, v in rank.items()}
    lo1 = inv[min(rank[g["G1"]["status"]], rank[g["G2"]["status"]])]  # needs both consistency and fog-vs-clear awareness
    lo5 = "not yet" if rubric_avg is None else "shown" if rubric_avg >= 4 else "partly" if rubric_avg >= 2 else "not yet"
    return {"measures": g, "objectives": {1: lo1, 2: g["G3"]["status"], 3: g["G4"]["status"], 4: g["G5"]["status"], 5: lo5}}
