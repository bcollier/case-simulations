"""Game flow around the engine (fogline/game.py): previews, curves, visibility and the audit."""
import pytest

from fogline import engine, game
from fogline.scenario import QUARTERS, START_STATE
from helpers import decision, new_run, permit_threshold, played_run


def test_preview_matches_engine_night():
    p = game.preview("vision", 0.3, 0, 4, 1)
    n = engine.night("vision", 0.3, 0, QUARTERS[0]["hazards_per_night"], 4)
    assert p["flags"] == pytest.approx(n["flags"], abs=1e-3)
    assert p["permit_threshold"] == pytest.approx(engine.threshold_for_recall("vision", 0), abs=1e-3)
    flags_at_permit = engine.night("vision", engine.threshold_for_recall("vision", 0), 0, QUARTERS[0]["hazards_per_night"], 4)["flags"]
    assert p["operators_needed_at_permit"] == pytest.approx(flags_at_permit / engine.FLAGS_PER_OPERATOR_NIGHT, abs=0.1)


def test_preview_clamps_quarter_number():
    assert game.preview("vision", 0.3, 0, 4, 0) == game.preview("vision", 0.3, 0, 4, 1)
    assert game.preview("vision", 0.3, 0, 4, 99) == game.preview("vision", 0.3, 0, 4, 4)


def test_curve_samples_thresholds_in_order():
    c = game.curve("hybrid", 0, points=11)
    assert len(c) == 11 and c[0]["threshold"] == 0 and c[-1]["threshold"] == 1
    assert c[0]["recall"] >= c[-1]["recall"]


def test_distributions_shape():
    d = game.distributions("vision", 0, bins=20)
    assert len(d["x"]) == len(d["hazard"]) == len(d["lookalike"]) == 20
    assert max(d["lookalike"]) > max(d["hazard"])   # look-alikes outnumber hazards 12 to 1


def test_new_run_state_is_a_copy():
    s = game.new_run_state()
    s["cash"] = 0
    assert START_STATE["cash"] != 0


def test_play_quarter_records_before_after_and_permit_threshold():
    run = new_run()
    rec = game.play_quarter(run, decision())
    assert rec["n"] == 1 and rec["before"]["cash"] == START_STATE["cash"]
    assert run["state"] == rec["after"] and run["quarters"] == [rec]
    assert rec["permit_threshold"] == pytest.approx(permit_threshold(), abs=1e-3)


def test_visible_hides_unflagged_and_recall_without_replay():
    run = new_run()
    rec = game.play_quarter(run, decision(measure="incidents"))
    v = game.visible(rec)
    assert v["results"]["counts"]["fn"] is None and v["results"]["recall"] is None
    assert v["results"]["permit"]["recall_ok"] is None and v["results"]["precision"] is not None
    assert rec["results"]["counts"]["fn"] is not None   # the stored record is untouched


def test_visible_shows_everything_with_replay():
    rec = game.play_quarter(new_run(), decision(measure="replay"))
    assert game.visible(rec) == rec


def safe(**d):
    """A decision that meets both permit rules on cameras alone."""
    return {"threshold": permit_threshold(), "team": 12, **d}


def test_audit_all_weather():
    a = game.audit(played_run([safe(), safe(), safe(), safe()]))
    assert a["outcome"] == "all_weather" and a["violations"] == 0 and a["label"] == "Renewed for all weather"
    assert len(a["rows"]) == 4 and all(r["ok"] for r in a["rows"])


def test_audit_warning_when_one_early_quarter_broke_a_rule():
    a = game.audit(played_run([safe(team=6), safe(), safe(), safe()]))
    assert a["outcome"] == "all_weather" and a["violations"] == 1 and "warning" in a["label"]


def test_audit_conditions_when_several_quarters_broke_rules():
    a = game.audit(played_run([safe(team=6), safe(team=6), safe(), safe()]))
    assert a["outcome"] == "conditions" and a["violations"] == 2


def test_audit_clear_only_when_paused_in_q4():
    a = game.audit(played_run([safe(), safe(), safe(), {"fog_service": "pause"}]))
    assert a["outcome"] == "clear_only"


def test_audit_suspended_when_catch_rate_far_below_permit():
    a = game.audit(played_run([{"threshold": 0.8}] + [safe()] * 3))
    assert a["outcome"] == "suspended"


def test_audit_suspended_when_city_trust_collapses():
    run = played_run([safe()] * 4)
    run["state"]["city_trust"] = 10
    assert game.audit(run)["outcome"] == "suspended"


def test_permit_threshold_is_rounded_down_so_it_always_meets_the_floor():
    for stack in ("vision", "hybrid", "fusion"):
        for fog_data in range(5):
            t = game.permit_threshold(stack, fog_data)
            assert t <= engine.threshold_for_recall(stack, fog_data)
            assert round(engine.operating_point(stack, t, fog_data)["recall"], 3) >= engine.PERMIT_RECALL


def test_expert_who_follows_the_numbers_renews_for_all_weather():
    """Set the threshold the screen says meets the floor and staff for the flags it creates, every quarter."""
    import math
    run = new_run()
    for q in range(1, 5):
        st = run["state"]
        p = game.preview(st["stack"], 0.5, st["fog_data"], 1, q)
        flags = game.preview(st["stack"], p["permit_threshold"], st["fog_data"], 1, q)["flags"]
        team = math.ceil(flags / engine.FLAGS_PER_OPERATOR_NIGHT)
        game.play_quarter(run, decision(threshold=p["permit_threshold"], team=team, measure="replay"))
    a = game.audit(run)
    assert a["outcome"] == "all_weather" and a["label"] == "Renewed for all weather", a["rows"]
    assert all(row["recall_ok"] and row["stalls_ok"] for row in a["rows"])
