"""Fixes from the December playtest review: flagged vs. answered, permit stakes, the same-recall
comparison, what the board is told, the common debrief questions and counterbalanced checks."""
import pytest

from fogline import debrief, engine, game
from fogline.scenario import QUARTERS
from helpers import decision, new_run, permit_threshold, played_run


def test_answered_share_separates_flagged_from_answered():
    swamped = played_run([{"threshold": permit_threshold(), "team": 4}])["quarters"][0]["results"]
    staffed = played_run([{"threshold": permit_threshold(), "team": 8}])["quarters"][0]["results"]
    assert swamped["recall"] >= 0.95                     # the model met its recall target...
    assert swamped["answered"]["share"] < 0.6            # ...but the team answered barely half the flags
    assert swamped["answered"]["people"] < swamped["counts"]["tp"]
    assert staffed["answered"]["share"] == 1.0 and staffed["answered"]["people"] == staffed["counts"]["tp"]


def test_paused_quarter_has_no_answered_share():
    r = played_run([{"fog_service": "pause"}])["quarters"][0]["results"]
    assert r["answered"] is None


@pytest.mark.parametrize("outcome,cost", [
    ("all_weather", 0), ("conditions", 4 * engine.REPLAY_COST + 20 * engine.FLEET * engine.FOG_NIGHT_REVENUE_PER_CAR),
    ("clear_only", sum(q["fog_nights"] for q in QUARTERS) * engine.FLEET * engine.FOG_NIGHT_REVENUE_PER_CAR),
    ("suspended", engine.FLEET * engine.REVENUE_PER_CAR)])
def test_permit_stakes_price_each_outcome(outcome, cost):
    assert game.permit_stakes(outcome)["cost"] == cost


def test_audit_carries_stakes_and_adjusted_cash():
    run = played_run([{"fog_service": "pause"}] * 4)
    a = game.audit(run)
    assert a["outcome"] == "clear_only"
    assert a["cash_after_stakes"] == round(run["state"]["cash"] - a["stakes"]["cost"])


def test_same_recall_comparison_matches_the_engine():
    run = played_run([{"threshold": permit_threshold(), "team": 8}])
    c = game.same_recall_comparison(run)
    rows = {r["stack"]: r for r in c["rows"]}
    assert set(rows) == {"vision", "hybrid", "fusion"}
    assert rows["vision"]["current"] and rows["vision"]["upgrade_cost"] == 0
    assert rows["hybrid"]["upgrade_cost"] == engine.RETROFIT_PER_CAR["radar"] * engine.FLEET
    # Moving the curve: same recall, far fewer checks and operators.
    assert rows["vision"]["flags"] > rows["hybrid"]["flags"] > rows["fusion"]["flags"]
    assert rows["vision"]["operators"] == 8 and rows["hybrid"]["operators"] == 4
    for r in c["rows"]:
        assert r["running_cost"] == r["seats_cost"] + r["check_delay_cost"]
        assert engine.meets_recall(engine.operating_point(r["stack"], r["threshold"], 0)["recall"])


def test_comparison_hides_downgrades():
    run = played_run([{"threshold": permit_threshold(), "team": 8, "invest": "radar"}])
    game.play_quarter(run, decision(threshold=permit_threshold(run["state"]), team=4))
    rows = {r["stack"]: r for r in game.same_recall_comparison(run)["rows"]}
    assert rows["vision"]["upgrade_cost"] is None and rows["hybrid"]["current"]


def test_board_sees_capacity_costs_and_the_comparison():
    run = played_run([{"threshold": permit_threshold(), "team": 6}])
    run["audit"] = game.audit(run)
    facts = debrief.run_facts(run)
    assert "capacity 3,600" in facts and "6 operators" in facts
    assert "Costs: operators $240,000" in facts
    assert "answered in time" in facts
    assert "Same-recall comparison" in facts and "What that permit costs next year" in facts


def test_common_questions_are_asked_word_for_word(monkeypatch):
    monkeypatch.setattr(debrief, "_call", lambda user, run, stage: {
        "text": f"Board line at {stage}.", "question_type": "none", "scores": [], "verdict": "v"})
    run = played_run([{}])
    first = debrief.next_step(run)
    assert first["text"].endswith(debrief.COMPARE_QUESTION) and first["question_type"] == "comparison"
    turns = [first]
    for answer in ["a1", "a2", "a3", "a4"]:
        run["debrief"]["turns"].append({"role": "student", "text": answer})
        turns.append(debrief.next_step(run))
    monitor = turns[-1]
    assert monitor["stage"] == "monitor" and monitor["text"].endswith(debrief.MONITOR_QUESTION)


def test_new_runs_get_counterbalanced_forms():
    from fogline.routes.game import _blank_run
    seen = {tuple(sorted(_blank_run("x", "c")["forms"].items())) for _ in range(60)}
    assert seen == {(("post", "B"), ("pre", "A")), (("post", "A"), ("pre", "B"))}
    assert game.check_forms(new_run()) == {"pre": "A", "post": "B"}   # older runs without forms


def test_cutting_corners_does_not_beat_doing_it_right():
    """Lean play on incident reports (conditions) must not out-earn radar in Q1 once next year's permit is priced."""
    lean = played_run([{"threshold": 0.3, "team": 4}] * 4)
    radar = played_run([{"threshold": 0.21, "team": 8, "invest": "radar"}] + [{"threshold": 0.388, "team": t} for t in (4, 6, 4)])
    la, ra = game.audit(lean), game.audit(radar)
    assert la["outcome"] == "conditions" and ra["outcome"] == "all_weather"
    assert la["cash_after_stakes"] < ra["cash_after_stakes"]
