"""The "Recent API calls" popup: every paid call saves what it sent and what came back
(fogline/calllog.py), and the instructor reads it as plain text from /api/admin/calls/{id}.
httpx is mocked; nothing reaches the network."""
import httpx
import pytest

from fogline import budget, calllog, config, llm, speech, store
from helpers import ADMIN_KEY
from test_llm_usage_speech import FakeResponse, claude_reply, events, wav

ADMIN = {"X-Admin-Key": ADMIN_KEY}
SCHEMA = {"type": "object", "properties": {"reply": {"type": "string"}}, "required": ["reply"]}


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "sk-ant-secret-key")
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "xi-secret-key")


def claude_call():
    """One successful interview call; returns the ledger id the dashboard row carries."""
    llm.json_call("You are Dana, the operations lead.", [{"role": "user", "content": "How many flags a night?"}],
                  SCHEMA, "claude-sonnet-5-5", run={"id": "test-run"}, purpose="interview:dana")
    return events()[0]["id"]


def test_a_claude_call_saves_its_prompt_conversation_and_answer(monkeypatch, keys, client):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({"reply": "About 4,200 on a fog night."}))
    call_id = claude_call()
    d = client.get(f"/api/admin/calls/{call_id}", headers=ADMIN).json()
    assert "You are Dana, the operations lead." in d["sent"]
    assert "[STUDENT (user)]\nHow many flags a night?" in d["sent"]
    assert "claude-sonnet-5-5" in d["sent"] and "ANSWER FORMAT" in d["sent"]
    assert "About 4,200 on a fog night." in d["returned"] and "Stop reason: end_turn" in d["returned"]
    assert "Tokens in / out: 1000 / 100" in d["returned"]


def test_api_keys_are_never_saved(monkeypatch, keys):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({"reply": "hi"}))
    doc = calllog.load(claude_call())
    assert "secret" not in str(doc)


def test_a_failed_claude_call_saves_the_error(monkeypatch, keys, client):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: FakeResponse(529))
    with pytest.raises(llm.Unavailable):
        claude_call()
    d = client.get(f"/api/admin/calls/{events()[0]['id']}", headers=ADMIN).json()
    assert "HTTP status: 529" in d["returned"] and "error" in d["returned"]


def test_voice_calls_save_the_text_spoken_and_the_transcript(monkeypatch, keys, client):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: FakeResponse(200, content=b"mp3!"))
    speech.tts("voice-id", "Fog nights cost us $2.1M.", {"id": "test-run"}, "tts:dana")
    d = client.get(f"/api/admin/calls/{events()[0]['id']}", headers=ADMIN).json()
    assert "2.1 million dollars" in d["sent"] and "MP3, 4 bytes" in d["returned"]

    monkeypatch.setattr(httpx, "post", lambda url, **kw: FakeResponse(200, {"text": "how many flags?"}))
    speech.stt(wav(), "audio/wav", {"id": "test-run"})
    stt_event = next(e for e in events() if e["purpose"] == "stt")
    d = client.get(f"/api/admin/calls/{stt_event['id']}", headers=ADMIN).json()
    assert "2.0 seconds" in d["sent"] and "how many flags?" in d["returned"]


def test_the_popup_route_needs_the_admin_key_and_a_known_call(monkeypatch, keys, client):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({"reply": "hi"}))
    call_id = claude_call()
    assert client.get(f"/api/admin/calls/{call_id}").status_code == 403
    assert client.get("/api/admin/calls/" + "0" * 32, headers=ADMIN).status_code == 404
    assert client.get("/api/admin/calls/not-an-id", headers=ADMIN).status_code == 404


def test_saved_calls_never_show_up_as_runs(monkeypatch, keys):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({"reply": "hi"}))
    claude_call()
    assert all(doc.get("kind") != calllog.KIND for doc in store.all_runs())


def test_a_storage_failure_never_costs_the_student_the_reply(monkeypatch, keys):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({"reply": "still here"}))

    def broken(docs):
        raise RuntimeError("database down")
    monkeypatch.setattr(store, "insert_many", broken)
    assert llm.json_call("s", [{"role": "user", "content": "q"}], SCHEMA, "claude-sonnet-5-5",
                         run={"id": "test-run"}, purpose="x") == {"reply": "still here"}


def test_very_long_text_is_cut_with_a_note():
    out = calllog._clip({"system": "x" * (calllog.MAX_TEXT + 500), "messages": [{"content": "short"}]})
    assert out["system"].endswith("[cut: 500 more characters]") and out["messages"][0]["content"] == "short"


def test_the_ledger_row_carries_the_id_the_dashboard_links_to(monkeypatch, keys):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({"reply": "hi"}))
    call_id = claude_call()
    assert calllog.ID_PATTERN.match(call_id) and calllog.load(call_id)["call_id"] == call_id
    assert budget.add_to_reports([{"id": "test-run"}])[0]["api_log"][0]["id"] == call_id
