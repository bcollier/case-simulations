"""Regression coverage for sessions, assessment integrity, storage and billing."""
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi.testclient import TestClient

from fogline import access, budget, config, engine, game, llm, scoring, speech, store
from fogline.app import app
from fogline.scenario import QUARTERS
from helpers import ADMIN_KEY, decision, new_run, played_run

ADMIN = {"X-Admin-Key": ADMIN_KEY}
NAME = {"first_name": "Test", "last_name": "Student"}


def test_session_is_required_and_resume_is_one_time(client):
    response = client.post("/api/runs", json=NAME)
    run_id = response.json()["id"]
    assert "HttpOnly" in response.headers["set-cookie"]
    url = f"/api/runs/{run_id}"
    assert client.get(url).headers["cache-control"] == "no-store"
    with TestClient(app) as other:
        assert other.get(url).status_code == 404
        token = client.post(url + "/resume-link").json()["token"]
        assert client.post(url + "/exit").status_code == 200
        assert client.get(url).status_code == 404
        assert other.post(url + "/resume", json={"token": token}).status_code == 200
        assert other.get(url).status_code == 200
        assert client.post(url + "/resume", json={"token": token}).status_code == 403


def test_revoking_a_code_also_revokes_existing_student_sessions(client):
    code = client.post("/api/admin/codes", json={"course": "45-884", "count": 1}, headers=ADMIN).json()["codes"][0]["code"]
    run_id = client.post("/api/runs", json={"code": code}).json()["id"]
    url = f"/api/runs/{run_id}"
    assert client.get(url).status_code == 200
    assert client.post("/api/admin/codes/revoke", json={"code": code}, headers=ADMIN).status_code == 200
    assert client.get(url).status_code == 404
    response = client.post(f"/api/admin/runs/{run_id}/replacement-code", headers=ADMIN)
    assert client.post("/api/runs", json={"code": response.json()["code"]}).json() == {"id": run_id, "resumed": True}


def test_legacy_run_can_be_recovered_without_the_old_code(client):
    from fogline.routes.game import _blank_run
    run = _blank_run("Class code LEGACY", "45-884")
    run["class_code"] = "LEGACY"
    store.save(run)
    result = client.post(f"/api/admin/runs/{run['id']}/replacement-code", headers=ADMIN).json()
    assert client.post("/api/runs", json={"code": result["code"]}).json()["id"] == run["id"]
    assert "LEGACY" not in client.get(f"/api/runs/{run['id']}").text


def test_sign_in_failures_are_throttled_across_clients():
    with TestClient(app) as first, TestClient(app) as second:
        for _ in range(access.LOGIN_LIMIT):
            assert first.post("/api/runs", json={"code": "unissued"}).status_code == 400
        assert second.post("/api/runs", json={"code": "unissued"}).status_code == 429


def test_phase_guards_reject_incomplete_finish_and_preserve_progress(client):
    run_id = client.post("/api/runs", json=NAME).json()["id"]
    url = f"/api/runs/{run_id}"
    assert client.post(url + "/post", json={"answers": {}}).status_code == 400
    assert client.post(url + "/pre", json={"answers": {}}).status_code == 400
    assert client.get(url + "/final").status_code == 400
    assert store.load(run_id)["phase"] == "story"


def test_briefing_feedback_does_not_let_student_replace_initial_rating(client):
    from test_api import start
    run_id = start(client, "investigate")
    url = f"/api/runs/{run_id}/evidence/ops_pilot"
    assert client.post(url, json={"rating": "set_aside"}).json()["match"] is False
    assert client.post(url, json={"rating": "rely"}).json()["match"] is False
    assert store.load(run_id)["evidence"]["ops_pilot"]["rating"] == "set_aside"


def test_stale_update_is_rejected():
    store.save({"id": "versioned", "quarters": []})
    a, b = store.load("versioned"), store.load("versioned")
    a["quarters"].append({"number": 1})
    store.save(a)
    b["other"] = True
    with pytest.raises(store.Conflict):
        store.save(b)
    assert store.load("versioned")["quarters"] == [{"number": 1}]


def test_concurrent_budget_reservations_are_atomic(monkeypatch):
    monkeypatch.setattr(config, "DAILY_BUDGET", 1.0)

    def reserve(_):
        try:
            return budget.reserve({"id": "run"}, "anthropic", "test", "model", 0.11)
        except budget.Unavailable:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        reservations = [entry for entry in pool.map(reserve, range(20)) if entry]
    assert len(reservations) == 9 and budget.spent_today() == pytest.approx(0.99)
    budget.finish(reservations[0], "ok", 0.02)
    assert budget.spent_today() == pytest.approx(0.90)


def test_unavailable_ledger_falls_back_before_a_paid_call(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "test-key")

    def store_down():
        raise OSError("test")

    def never(*args, **kwargs):
        pytest.fail("A paid request was sent without a reservation.")

    monkeypatch.setattr(store, "_db", store_down)
    monkeypatch.setattr(httpx, "post", never)
    with pytest.raises(llm.Unavailable):
        llm.json_call("system", [], {"type": "object"}, "model", run={"id": "test"})


def test_early_incident_results_hide_both_counts_used_to_infer_misses():
    run = played_run([{"measure": "incidents"}])
    before_audit = game.visible(run["quarters"][0])["results"]
    assert all(before_audit["counts"][key] is None for key in ("fn", "hazards", "tn"))
    assert before_audit["per_night"]["hazards"] is None
    assert run["quarters"][0]["results"]["counts"]["hazards"] > 0


def test_actual_fog_varies_from_forecast_but_retries_do_not_reroll():
    choice = decision(threshold=0.21, team=7)
    nominal = game.play_quarter(new_run(), choice)["results"]
    one = game.play_quarter({**new_run(), "fog_seed": 100}, choice)["results"]
    retry = game.play_quarter({**new_run(), "fog_seed": 100}, choice)["results"]
    another = game.play_quarter({**new_run(), "fog_seed": 300}, choice)["results"]
    assert one["counts"] != nominal["counts"] and one["counts"] != another["counts"]
    assert one == retry
    assert one["counts"]["tp"] + one["counts"]["fn"] == one["counts"]["hazards"]


def test_pause_has_no_stalls_or_billable_replays():
    run = played_run([{"fog_service": "pause", "measure": "replay", "team": 0}])
    result = run["quarters"][0]["results"]
    assert result["per_night"]["stalls"] == result["costs"]["replay_review"] == 0
    assert result["permit"]["stalls_ok"]
    assert scoring.g4_evaluation(run)["replay_quarters"] == 0


def test_retrofit_preview_matches_fleet_in_engine():
    state = {**new_run()["state"], "stack": "fusion", "retrofit": True}
    preview = game.preview("fusion", 0.22, 0, 7, 1, state)
    _, result = engine.step(state, decision(threshold=0.22, team=7), QUARTERS[0])
    assert round(preview["flags"], 1) == result["per_night"]["flags"]
    assert preview["recall_ok"] == result["permit"]["recall_ok"]
    assert game.preview("vision", 0.22, 0, 7, 1)["recall_ok"] is False


def test_transcription_upload_is_bounded(client):
    run_id = client.post("/api/runs", json=NAME).json()["id"]
    response = client.post(f"/api/runs/{run_id}/stt", content=b"x" * (speech.MAX_AUDIO_BYTES + 1))
    assert response.status_code == 413
