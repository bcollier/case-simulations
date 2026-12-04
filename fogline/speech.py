"""ElevenLabs text-to-speech (each character's voice) and speech-to-text (the
student's spoken question). Plain httpx, same endpoints as Faculty Twin.

TTS: POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128
     header xi-api-key, body {"text", "model_id"}; returns audio/mpeg.
STT: POST https://api.elevenlabs.io/v1/speech-to-text, multipart: file, model_id
     (scribe_v2; checked against elevenlabs.io/docs Dec 2026); JSON with "text".
The student's audio goes to ElevenLabs for transcription only; nothing else about them is sent.
"""
import io
import re
import wave

import httpx

from . import budget, calllog, config, settings, usage

TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
TIMEOUT = httpx.Timeout(45.0, connect=5.0)
TTS_OUTPUT_FORMAT = "mp3_44100_128"
MAX_TTS_CHARS = 600            # replies are short; this caps the cost of any one clip
SAMPLE_RATE = 16_000
MAX_AUDIO_SECONDS = 75
MAX_AUDIO_BYTES = SAMPLE_RATE * 2 * MAX_AUDIO_SECONDS + 44


class SpeechError(RuntimeError):
    """Voice isn't configured, or ElevenLabs failed. The API turns this into a 503."""


def available() -> bool:
    """True when an ElevenLabs key is configured and today's spending limit isn't reached."""
    return bool(config.ELEVENLABS_API_KEY) and budget.allowed()


_UNITS = {"K": "thousand", "M": "million", "B": "billion"}
_MONEY_SHORT = re.compile(r"(\$)?(\d+(?:[.,]\d+)?)\s?([KMB])\b")


def speakable(text: str) -> str:
    """Spell out shorthand a voice would read letter by letter: "$2.1M" -> "2.1 million dollars"."""
    def expand(match: re.Match) -> str:
        dollar, number, unit = match.groups()
        return f"{number} {_UNITS[unit]}" + (" dollars" if dollar else "")
    return _MONEY_SHORT.sub(expand, text)


def tts(voice_id: str, text: str, run: dict = None, purpose: str = "tts") -> bytes:
    """Speak `text` in `voice_id`; returns MP3 bytes. Logs characters and cost on `run`."""
    voice_model = settings.model_for("voice_model")
    if not config.ELEVENLABS_API_KEY or not voice_id:
        raise SpeechError("Voice is not configured")
    text = speakable(text)[:MAX_TTS_CHARS]
    cost = len(text) / 1000 * usage.TTS_PER_1K_CHARS
    ticket = _reserve(run, purpose, voice_model, cost)
    sent = {"kind": "tts", "voice_id": voice_id, "model": voice_model, "text": text}
    try:
        r = httpx.post(TTS_URL.format(voice_id=voice_id), params={"output_format": TTS_OUTPUT_FORMAT},
                       headers={"xi-api-key": config.ELEVENLABS_API_KEY, "content-type": "application/json"},
                       json={"text": text, "model_id": voice_model}, timeout=TIMEOUT)
    except httpx.HTTPError as exc:
        calllog.record(ticket, sent, {"error": f"Voice service unreachable ({type(exc).__name__})"})
        budget.finish(ticket, f"error {type(exc).__name__}")
        raise SpeechError("Voice service unreachable") from exc
    ok = r.status_code == 200
    calllog.record(ticket, sent, {"status": r.status_code, "audio_bytes": len(r.content or b"")} if ok
                   else {"error": f"ElevenLabs answered {r.status_code}", "status": r.status_code, "body": _error_text(r)})
    budget.finish(ticket, "ok" if ok else f"error {r.status_code}",
                  cost if ok else _failure_cost(r.status_code), characters=len(text))
    if not ok:
        raise SpeechError(f"ElevenLabs TTS failed ({r.status_code})")
    return r.content


def stt(audio: bytes, content_type: str, run: dict = None) -> str:
    """Transcribe validated PCM; reserve using the measured duration and configured rate."""
    if not config.ELEVENLABS_API_KEY:
        raise SpeechError("Voice is not configured")
    audio, seconds = _pcm_audio(audio, content_type)
    cost = seconds / 3600 * usage.STT_PER_HOUR
    ticket = _reserve(run, "stt", config.ELEVENLABS_STT_MODEL, cost)
    sent = {"kind": "stt", "model": config.ELEVENLABS_STT_MODEL, "language": "en", "seconds": seconds, "bytes": len(audio)}
    try:
        r = httpx.post(STT_URL, headers={"xi-api-key": config.ELEVENLABS_API_KEY},
                       data={"model_id": config.ELEVENLABS_STT_MODEL, "language_code": "en"},
                       files={"file": ("question.wav", audio, "audio/wav")}, timeout=TIMEOUT)
    except httpx.HTTPError as exc:
        calllog.record(ticket, sent, {"error": f"Voice service unreachable ({type(exc).__name__})"})
        budget.finish(ticket, f"error {type(exc).__name__}")
        raise SpeechError("Voice service unreachable") from exc
    ok = r.status_code == 200
    if ok:
        try:
            transcript = r.json().get("text")
        except (AttributeError, ValueError):
            transcript = None
        calllog.record(ticket, sent, {"status": 200, "transcript": transcript})
    else:
        calllog.record(ticket, sent, {"error": f"ElevenLabs answered {r.status_code}", "status": r.status_code,
                                      "body": _error_text(r)})
    if not ok:
        budget.finish(ticket, f"error {r.status_code}", _failure_cost(r.status_code))
        raise SpeechError(f"ElevenLabs transcription failed ({r.status_code})")
    try:
        text = r.json()["text"].strip()
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        budget.finish(ticket, "error malformed transcript", cost, audio_seconds=seconds)
        raise SpeechError("Voice service returned an unreadable transcript.") from exc
    budget.finish(ticket, "ok", cost, audio_seconds=seconds)
    return text


def _error_text(response) -> str | None:
    """An error response's body as text (ElevenLabs explains failures in JSON)."""
    try:
        return response.text
    except Exception:
        return None


def _failure_cost(status: int) -> float | None:
    return 0 if 400 <= status < 500 else None


def _reserve(run: dict | None, purpose: str, model: str, cost: float) -> tuple:
    try:
        return budget.reserve(run, "elevenlabs", purpose, model, cost)
    except budget.Unavailable as exc:
        raise SpeechError(str(exc)) from exc


def _pcm_audio(audio: bytes, content_type: str) -> tuple[bytes, float]:
    if len(audio) > MAX_AUDIO_BYTES or content_type.split(";")[0].lower() != "audio/wav":
        raise SpeechError("Use a WAV recording under 75 seconds.")
    try:
        with wave.open(io.BytesIO(audio), "rb") as source:
            frames = source.getnframes()
            if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, SAMPLE_RATE):
                raise SpeechError("Use a mono 16 kHz WAV recording.")
            if not 0 < frames <= MAX_AUDIO_SECONDS * SAMPLE_RATE:
                raise SpeechError("Use a recording under 75 seconds.")
            pcm = source.readframes(frames)
            if len(pcm) != frames * 2:
                raise SpeechError("The recording is incomplete.")
    except (EOFError, wave.Error) as exc:
        raise SpeechError("The recording is unreadable.") from exc
    out = io.BytesIO()
    with wave.open(out, "wb") as target:
        target.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        target.writeframes(pcm)
    return out.getvalue(), frames / SAMPLE_RATE
