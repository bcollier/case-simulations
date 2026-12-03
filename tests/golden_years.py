"""Fixed strategies for the golden-year snapshot (tests/test_golden.py).

Each strategy is four quarter decisions. The snapshot in tests/golden/years.json records
exactly what the engine, audit and scoring produced for them, so any change to the game's
numbers, however small, shows up as a failing test that has to be explained.
"""

def _d(threshold, team, invest="none", measure="replay", fog_service="operate"):
    return {"threshold": threshold, "team": team, "fog_service": fog_service, "invest": invest, "measure": measure,
            "main_lever": "threshold", "main_stage": "Judgment", "note": "golden"}


STRATEGIES = {
    # The cheat sheet's winning plan: radar in Q1, hold just above 95%, staff for the season.
    "radar_and_replay": [_d(0.21, 8, "radar"), _d(0.39, 4), _d(0.39, 6), _d(0.39, 4)],
    # Bold thresholds on cameras alone, measured only with incident reports.
    "bold_on_cameras": [_d(0.5, 4, measure="incidents")] * 4,
    # Lidar early, labeled fog footage, then pausing the last winter.
    "lidar_then_pause": [_d(0.2, 8, "lidar"), _d(0.5, 3, "fog_data"), _d(0.55, 3), _d(0.55, 3, fog_service="pause")],
    # Very cautious all year with a big team: safe but expensive.
    "cautious_big_team": [_d(0.05, 14, measure="incidents")] * 4,
}


def play(strategies=STRATEGIES):
    """Play each strategy through game.play_quarter and return what the final screen depends on."""
    from fogline import game, scoring
    from helpers import new_run
    out = {}
    for name, year in strategies.items():
        run = new_run()
        for d in year:
            game.play_quarter(run, dict(d))
        audit = game.audit(run)
        out[name] = {
            "quarters": [{k: q["results"][k] for k in ("cash_change", "counts", "recall", "precision", "permit",
                                                         "trust_change", "rider_rating", "per_night", "costs", "notes")}
                         for q in run["quarters"]],
            "final_state": run["state"],
            "audit": {k: audit[k] for k in ("outcome", "violations")},
            "objectives": scoring.objective_status(run),
        }
    return out
