"""Instructor model settings (fogline/settings.py and /api/admin/settings)."""
from fogline import characters, config, debrief, llm, mentor, settings
from helpers import ADMIN_KEY

ADMIN = {"X-Admin-Key": ADMIN_KEY}


def test_defaults_come_from_the_environment():
    values = settings.get()
    assert values["interview_model"] == config.CHAT_MODEL and values["debrief_model"] == config.MODEL
    assert values["voice_model"] == config.ELEVENLABS_TTS_MODEL


def test_save_validates_and_applies_immediately():
    settings.save({"interview_model": "claude-haiku-5-5"})
    assert settings.model_for("interview_model") == "claude-haiku-5-5"
    settings.clear_cache()                                   # a fresh read comes back from the store
    assert settings.model_for("interview_model") == "claude-haiku-5-5"
    for bad in ({"interview_model": "gpt-9"}, {"nonsense": "claude-haiku-5-5"}, {"voice_model": "claude-opus-5-5"}):
        try:
            settings.save(bad)
            raise AssertionError("should have refused")
        except ValueError:
            pass


def test_admin_endpoints(client):
    assert client.get("/api/admin/settings").status_code == 403
    d = client.get("/api/admin/settings", headers=ADMIN).json()
    assert set(d["jobs"]) == {"interview_model", "mentor_model", "debrief_model", "voice_model"}
    opus = next(c for c in d["jobs"]["debrief_model"]["choices"] if c["id"] == "claude-opus-5-5")
    assert opus["price"] == {"input": 4.0, "output": 20.0}
    r = client.post("/api/admin/settings", headers=ADMIN, json={"debrief_model": "claude-fable-5-2"})
    assert r.status_code == 200 and r.json()["values"]["debrief_model"] == "claude-fable-5-2"
    assert client.post("/api/admin/settings", headers=ADMIN, json={"debrief_model": "nope"}).status_code == 400
    assert client.post("/api/admin/settings", json={"debrief_model": "claude-haiku-5-5"}).status_code == 403


def test_each_ai_job_uses_its_chosen_model(monkeypatch):
    used = []
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "set")
    monkeypatch.setattr(llm, "json_call", lambda system, messages, schema, model, **kw: used.append(model) or
                        {"reply": "hi", "revealed": [], "text": "t", "question_type": "none", "scores": [], "verdict": ""})
    settings.save({"interview_model": "claude-haiku-5-5", "mentor_model": "claude-sonnet-5-5", "debrief_model": "claude-fable-5-2"})
    run = {"id": "x", "phase": "investigate", "state": {"stack": "vision", "team": 4, "cash": 1, "city_trust": 70, "rider_rating": 4.6,
           "fog_data": 0}, "quarters": [], "chats": {}, "notebook": []}
    characters.chat(run, "marco", "hello")
    mentor.ask(run, "what next?", "investigate")
    debrief._call("facts", run, "summary_q1")
    assert used == ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-fable-5-2"]


def test_settings_never_show_up_as_a_run(client):
    settings.save({"interview_model": "claude-haiku-5-5"})
    assert client.get("/api/admin/summary", headers=ADMIN).json()["runs"] == []
