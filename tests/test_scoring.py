"""Learning measures (fogline/scoring.py): the pre/post check and G1-G4."""
import pytest

from fogline import scoring
from fogline.scenario import CHECK_ITEMS, EVIDENCE_CARDS
from helpers import new_run, permit_threshold, played_run

PERFECT_A = {"q1": {"precision": "0.4", "recall": "0.8"}, "q2": 1,
             "q3": ["Prediction", "Judgment", "Data", "Action"], "q4": 2, "q5": 1}


def test_check_perfect_score():
    s = scoring.score_check("A", PERFECT_A)
    graded = [i for i in CHECK_ITEMS["A"] if i["kind"] != "text"]
    assert s["total"] == s["max"] == len(graded)
    assert sum(hits for hits, _ in s["by_lo"].values()) == s["total"]


@pytest.mark.parametrize("precision,recall,ok", [("0.41", "0.79", 1), ("40", "80", 1), ("0.45", "0.8", 0), ("", "0.8", 0), ("x", "y", 0)])
def test_numbers_accept_tolerance_and_percentages(precision, recall, ok):
    s = scoring.score_check("A", {"q1": {"precision": precision, "recall": recall}})
    assert s["items"]["q1"] == ok


def test_wrong_and_missing_answers_score_zero():
    s = scoring.score_check("A", {"q2": 0, "q3": ["Data", "Data", "Data", "Data"]})
    assert s["items"]["q2"] == 0 and s["items"]["q3"] == 0 and s["items"]["q4"] == 0 and s["total"] == 0


def test_text_items_are_not_auto_scored():
    s = scoring.score_check("B", {"q6": "Yes with conditions"})
    assert "q6" not in s["items"]


def test_g1_rewards_meeting_95_without_overflagging():
    t = permit_threshold()
    assert scoring.g1_threshold(played_run([{"threshold": t, "team": 12}] * 4))["status"] == "shown"
    assert scoring.g1_threshold(played_run([{"threshold": 0.0, "team": 12}] * 4))["status"] == "not yet"   # flags everything
    assert scoring.g1_threshold(played_run([{"threshold": 0.7}] * 4))["status"] == "not yet"               # misses the floor


def test_g1_ignores_paused_quarters():
    g = scoring.g1_threshold(played_run([{"fog_service": "pause"}] * 4))
    assert g["of"] == 0 and g["status"] == "not yet"


@pytest.mark.parametrize("lever,stage,ok", [("team", "Action", 1), ("threshold", "Judgment", 1), ("invest", "Data", 1),
                                            ("invest", "Prediction", 1), ("measure", "Outcome", 1), ("team", "Judgment", 0)])
def test_g2_stage_tags(lever, stage, ok):
    g = scoring.g2_stages(played_run([{"main_lever": lever, "main_stage": stage}]))
    assert g["hits"] == ok


def test_g3_only_tests_quarters_where_threshold_alone_cannot_work():
    roomy = scoring.g3_curve(played_run([{"threshold": permit_threshold(), "team": 12}]))
    assert roomy["of"] == 0 and roomy["status"] == "shown"


def test_g3_credits_upgrading_and_penalizes_dodging_the_floor():
    up = scoring.g3_curve(played_run([{"threshold": permit_threshold(), "team": 4, "invest": "radar"}]))
    dodge = scoring.g3_curve(played_run([{"threshold": 0.7, "team": 4}]))
    assert up["hits"] == 1 and dodge["hits"] == 0 and dodge["of"] == 1


def test_g4_combines_folder_ratings_and_replay_quarters():
    right = {c["id"]: {"rating": c["key"]} for c in EVIDENCE_CARDS}
    run = played_run([{"measure": "replay"}, {"measure": "replay"}])
    run["evidence"] = right
    assert scoring.g4_evaluation(run)["status"] == "shown"
    run["evidence"] = {}
    assert scoring.g4_evaluation(run)["status"] == "partly"
    assert scoring.g4_evaluation(new_run())["status"] == "not yet"


@pytest.mark.parametrize("avg,status", [(None, "not yet"), (1.5, "not yet"), (2, "partly"), (4, "shown"), (6, "shown")])
def test_objective_5_from_rubric(avg, status):
    assert scoring.objective_status(new_run(), avg)["objectives"][5] == status


def test_objective_status_maps_measures_to_objectives():
    s = scoring.objective_status(new_run())
    assert set(s["objectives"]) == {1, 2, 3, 4, 5} and set(s["measures"]) == {"G1", "G2", "G3", "G4"}


def test_g1_needs_the_false_alarm_side_too():
    """Meeting the catch-rate floor while flooding the team with stalls is not LO1."""
    swamped = played_run([{"threshold": permit_threshold(), "team": 2}] * 4)
    assert all(q["results"]["recall"] >= 0.95 for q in swamped["quarters"])
    assert sum(q["results"]["counts"]["stalls"] for q in swamped["quarters"]) > 1000
    assert scoring.g1_threshold(swamped)["status"] != "shown"
