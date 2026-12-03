"""'What I know' conclusions and hints (fogline/insights.py)."""
import math

from fogline import engine, insights

ALL = {"op_capacity", "sensor_effect", "op_cost", "check_cost", "radar_price", "pause_cost", "incident_undercount",
       "audit_method", "board_criteria", "stall_harm", "lidar_price_drop"}


def test_nothing_known_means_no_conclusions_and_four_questions():
    assert insights.conclusions(set()) == []
    qs = insights.open_questions(set())
    assert len(qs) == 4 and qs[0]["who"] == "marco"


def test_conclusions_never_use_facts_the_student_does_not_have():
    only_capacity = " ".join(insights.conclusions({"op_capacity"}))
    assert "2,400" in only_capacity
    for secret_number in ("$40", "4,2", "$3", "$420K", "$252K", "1 in 250"):
        assert secret_number not in only_capacity


def test_operator_math_matches_the_engine():
    text = " ".join(insights.conclusions({"op_capacity", "sensor_effect"}))
    flags = engine.night("vision", engine.threshold_for_recall("vision", 0), 0, 800, 1)["flags"]
    assert f"about {math.ceil(flags / engine.FLAGS_PER_OPERATOR_NIGHT)} operators" in text


def test_radar_payback_needs_every_ingredient():
    assert not any("pays for itself" in c for c in insights.conclusions(ALL - {"check_cost"}))
    assert any("pays for itself" in c for c in insights.conclusions(ALL))


def test_lidar_waiting_note_only_in_q1():
    assert any("Waiting until Q2" in c for c in insights.conclusions({"lidar_price_drop"}, 1))
    assert not any("Waiting until Q2" in c for c in insights.conclusions({"lidar_price_drop"}, 2))


def test_open_questions_drop_what_is_known():
    assert all(q["fact"] not in ALL for q in insights.open_questions(ALL))


def test_view_includes_insights(client):
    rid = client.post("/api/runs", json={"first_name": "Tess", "last_name": "Student"}).json()["id"]
    v = client.get(f"/api/runs/{rid}").json()
    assert v["insights"]["conclusions"] == [] and len(v["insights"]["open_questions"]) == 4
