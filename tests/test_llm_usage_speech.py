"""Paid API wrappers: the Claude call (fogline/llm.py), cost logging (fogline/usage.py)
and ElevenLabs speech (fogline/speech.py). httpx is mocked; nothing reaches the network."""
import io
import json
import wave

import httpx
import pytest

from fogline import budget, config, llm, speech, usage


def events():
    return budget.add_to_reports([{"id": "test-run"}])[0]["api_log"]


def wav(seconds=2):
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\x00" * (seconds * 32000))
    return data.getvalue()


class FakeResponse:
    def __init__(self, status=200, payload=None, content=b""):
        self.status_code, self._payload, self.content = status, payload or {}, content

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad", request=httpx.Request("POST", "http://x"), response=self)


def claude_reply(payload: dict, stop="end_turn", usage_=None):
    return FakeResponse(200, {"model": "claude-sonnet-5-5", "stop_reason": stop,
                              "usage": usage_ or {"input_tokens": 1000, "output_tokens": 100},
                              "content": [{"type": "text", "text": json.dumps(payload)}]})


# ---------- llm ----------

def test_json_call_needs_a_key():
    with pytest.raises(llm.Unavailable):
        llm.json_call("s", [], {}, "claude-sonnet-5-5")


def test_json_call_parses_and_logs_cost(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "k")
    sent = {}
    monkeypatch.setattr(httpx, "post", lambda url, **kw: sent.update(kw) or claude_reply({"reply": "hi"}))
    run = {"id": "test-run"}
    assert llm.json_call("sys", [{"role": "user", "content": "q"}], {"type": "object"}, "claude-sonnet-5-5",
                         run=run, purpose="mentor") == {"reply": "hi"}
    entry = events()[0]
    assert entry["purpose"] == "mentor" and entry["input_tokens"] == 1000 and entry["cost"] == pytest.approx(0.003)
    assert sent["json"]["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert sent["json"]["output_config"]["format"]["type"] == "json_schema"


def test_json_call_logs_provider_outage_and_enables_fallback(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: FakeResponse(529))
    run = {"id": "test-run"}
    with pytest.raises(llm.Unavailable):
        llm.json_call("s", [], {}, "claude-sonnet-5-5", run=run, purpose="x")
    assert events()[0]["status"] == "error 529" and budget.spent_today() > 0


def test_json_call_refusal_raises_unavailable(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: claude_reply({}, stop="refusal"))
    with pytest.raises(llm.Unavailable):
        llm.json_call("s", [], {}, "claude-sonnet-5-5")


def test_student_first_inserts_a_stage_direction_only_when_needed():
    assert llm.student_first([{"role": "user", "content": "q"}]) == [{"role": "user", "content": "q"}]
    out = llm.student_first([{"role": "assistant", "content": "hi"}])
    assert out[0]["role"] == "user" and out[1]["content"] == "hi"
    assert llm.student_first([]) == []


# ---------- usage ----------

def test_anthropic_cost_counts_cache_reads_and_writes():
    cost = usage.anthropic_cost("claude-opus-5-5", {"input_tokens": 1_000_000, "output_tokens": 1_000_000,
                                                   "cache_creation_input_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000})
    assert cost == pytest.approx(4 + 20 + 4 * 1.25 + 0.20)


def test_unknown_model_is_priced_conservatively():
    assert usage.anthropic_cost("mystery", {"input_tokens": 1_000_000}) == pytest.approx(usage.FALLBACK_PRICE[0])   # priced like the most expensive model


def test_log_retains_older_events():
    run = {"id": "test-run"}
    for index in range(405):
        ticket = budget.reserve(run, "anthropic", f"p{index}", "model", .02)
        budget.finish(ticket, "ok", .01)
    assert len(events()) == 405
    assert budget.spent_today() == pytest.approx(4.05)


# ---------- speech ----------

def test_speech_unavailable_without_key():
    assert not speech.available()
    with pytest.raises(speech.SpeechError):
        speech.tts("voice", "hi")
    with pytest.raises(speech.SpeechError):
        speech.stt(b"x", "audio/webm")


@pytest.fixture
def voice_key(monkeypatch):
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "k")


def test_tts_returns_audio_and_logs_characters(monkeypatch, voice_key):
    monkeypatch.setattr(httpx, "post", lambda url, **kw: FakeResponse(200, content=b"mp3"))
    run = {"id": "test-run"}
    assert speech.tts("voice", "hello there", run, "tts:marco") == b"mp3"
    assert events()[0]["characters"] == len("hello there") and events()[0]["cost"] > 0


def test_tts_needs_a_voice_and_reports_failures(monkeypatch, voice_key):
    with pytest.raises(speech.SpeechError):
        speech.tts("", "hi")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: FakeResponse(401))
    run = {"id": "test-run"}
    with pytest.raises(speech.SpeechError):
        speech.tts("voice", "hi", run)
    assert events()[0]["status"] == "error 401" and events()[0]["cost"] == 0


def test_network_errors_become_speech_errors(monkeypatch, voice_key):
    def boom(url, **kw):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(speech.SpeechError):
        speech.tts("voice", "hi", {})
    with pytest.raises(speech.SpeechError):
        speech.stt(wav(), "audio/wav", {})


def test_stt_returns_trimmed_text_and_logs_audio_seconds(monkeypatch, voice_key):
    sent = {}
    monkeypatch.setattr(httpx, "post", lambda url, **kw: sent.update(kw) or FakeResponse(200, {"text": "  how many flags? "}))
    run = {"id": "test-run"}
    assert speech.stt(wav(), "audio/wav", run) == "how many flags?"
    assert sent["files"]["file"][0] == "question.wav" and events()[0]["audio_seconds"] == 2.0


def test_stt_rejects_long_recordings(voice_key):
    with pytest.raises(speech.SpeechError):
        speech.stt(b"x" * (speech.MAX_AUDIO_BYTES + 1), "audio/webm")


def test_voice_reads_money_shorthand_in_full():
    from fogline.speech import speakable
    assert speakable("about $2.1M for your 140 cars") == "about 2.1 million dollars for your 140 cars"
    assert speakable("roughly $840K for the fleet") == "roughly 840 thousand dollars for the fleet"
    assert speakable("4,200 checks, 95%, Q2 and $15,000 per car") == "4,200 checks, 95%, Q2 and $15,000 per car"
