"""Invite-only sign-in and the daily AI spending limit."""
import time

import pytest

from fogline import budget, config, llm, settings, speech, store
from helpers import ADMIN_KEY

ADMIN = {"X-Admin-Key": ADMIN_KEY}
NAME = {"first_name": "Tess", "last_name": "Student"}


def test_invite_only_blocks_name_sign_in_but_not_codes_or_the_instructor(client, monkeypatch):
    monkeypatch.setattr(config, "CODES_ONLY", True)
    r = client.post("/api/runs", json=NAME)
    assert r.status_code == 403 and "invite-only" in r.json()["detail"]
    code = client.post("/api/admin/codes", json={"course": "45-884", "count": 1}, headers=ADMIN).json()["codes"][0]["code"]
    assert client.post("/api/runs", json={"code": code}).status_code == 200
    assert client.post("/api/runs", json=NAME, headers=ADMIN).status_code == 200   # test scripts
    assert client.get("/api/scenario").json()["codes_only"] is True


def test_instructor_can_switch_invite_only_and_set_the_limit(client):
    assert client.post("/api/admin/access", json={"codes_only": True}).status_code == 403
    d = client.post("/api/admin/access", json={"codes_only": True, "daily_budget": 25}, headers=ADMIN).json()
    assert d["codes_only"] is True and d["daily_budget"] == 25
    assert client.post("/api/runs", json=NAME).status_code == 403
    assert client.post("/api/admin/access", json={"daily_budget": -1}, headers=ADMIN).status_code == 400
    assert settings.get()["interview_model"]   # saving access rules keeps the model choices


def test_spending_limit_stops_paid_calls(monkeypatch):
    store.save({"id": "a" * 32, "api_log": [{"t": time.time(), "cost": 30.0}], "state": {}})
    monkeypatch.setattr(config, "DAILY_BUDGET", 25.0)
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "x")
    budget.clear_cache()
    assert budget.spent_today() == pytest.approx(30.0) and not budget.allowed()
    with pytest.raises(llm.Unavailable):
        llm.json_call("s", [{"role": "user", "content": "hi"}], {"type": "object"}, "claude-sonnet-5-5")
    assert not speech.available()


def test_yesterdays_spending_does_not_count(monkeypatch):
    store.save({"id": "b" * 32, "api_log": [{"t": budget.day_start() - 60, "cost": 99.0}], "state": {}})
    monkeypatch.setattr(config, "DAILY_BUDGET", 25.0)
    budget.clear_cache()
    assert budget.spent_today() == 0 and budget.allowed()
