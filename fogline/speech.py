"""ElevenLabs text-to-speech (each character's voice) and speech-to-text (the
student's spoken question). Plain httpx, same endpoints as Faculty Twin.

TTS: POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128
     header xi-api-key, body {"text", "model_id"}; returns audio/mpeg.
STT: POST https://api.elevenlabs.io/v1/speech-to-text, multipart: file, model_id
     (scribe_v2; checked against elevenlabs.io/docs Dec 2026); JSON with "text".
The student's audio goes to ElevenLabs for transcription only; nothing else about them is sent.
"""
import re
import time

import httpx

from . import budget, config, settings, usage

TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
TIMEOUT = httpx.Timeout(45.0, connect=5.0)
TTS_OUTPUT_FORMAT = "mp3_44100_128"
MAX_TTS_CHARS = 600            # replies are short; this caps the cost of any one clip
MAX_AUDIO_BYTES = 4_000_000   # Vercel request limit is 4.5MB; ~2 minutes of opus audio
AUDIO_BYTES_PER_SECOND = 4000  # ~32 kbps opus; only used to estimate transcription cost
AUDIO_EXTENSIONS = (("webm", "webm"), ("mp4", "mp4"), ("ogg", "ogg"))


class SpeechError(RuntimeError):
    """Voice isn't configured, or ElevenLabs failed. The API turns this into a 503."""


def available() -> bool:
    """True when an ElevenLabs key is configured and today's spending limit isn't reached."""
    return bool(config.ELEVENLABS_API_KEY) and budget.allowed()


def _extension(content_type: str) -> str:
    """File extension ElevenLabs should see for the browser's recording format."""
    return next((ext for marker, ext in AUDIO_EXTENSIONS if marker in content_type), "wav")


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
    if not available() or not voice_id:
        raise SpeechError("Voice is not configured")
    started, text = time.time(), speakable(text)[:MAX_TTS_CHARS]
    try:
        r = httpx.post(TTS_URL.format(voice_id=voice_id), params={"output_format": TTS_OUTPUT_FORMAT},
                       headers={"xi-api-key": config.ELEVENLABS_API_KEY, "content-type": "application/json"},
                       json={"text": text, "model_id": voice_model}, timeout=TIMEOUT)
    except httpx.HTTPError as exc:
        usage.record(run, "elevenlabs", purpose, voice_model, started, f"error {type(exc).__name__}")
        raise SpeechError("Voice service unreachable") from exc
    ok = r.status_code == 200
    usage.record(run, "elevenlabs", purpose, voice_model, started, "ok" if ok else f"error {r.status_code}",
                 len(text) / 1000 * usage.TTS_PER_1K_CHARS if ok else 0.0, characters=len(text))
    if not ok:
        raise SpeechError(f"ElevenLabs TTS failed ({r.status_code})")
    return r.content


def stt(audio: bytes, content_type: str, run: dict = None) -> str:
    """Transcribe the student's recording; returns the text. Logs estimated audio length and cost on `run`."""
    if not available():
        raise SpeechError("Voice is not configured")
    if len(audio) > MAX_AUDIO_BYTES:
        raise SpeechError("Recording too long; keep questions under a minute")
    started = time.time()
    ext = _extension(content_type)
    try:
        r = httpx.post(STT_URL, headers={"xi-api-key": config.ELEVENLABS_API_KEY},
                       data={"model_id": config.ELEVENLABS_STT_MODEL, "language_code": "en"},
                       files={"file": (f"question.{ext}", audio, content_type or "application/octet-stream")}, timeout=TIMEOUT)
    except httpx.HTTPError as exc:
        usage.record(run, "elevenlabs", "stt", config.ELEVENLABS_STT_MODEL, started, f"error {type(exc).__name__}")
        raise SpeechError("Voice service unreachable") from exc
    ok = r.status_code == 200
    seconds = len(audio) / AUDIO_BYTES_PER_SECOND
    usage.record(run, "elevenlabs", "stt", config.ELEVENLABS_STT_MODEL, started, "ok" if ok else f"error {r.status_code}",
                 seconds / 3600 * usage.STT_PER_HOUR if ok else 0.0, audio_seconds=round(seconds, 1))
    if not ok:
        raise SpeechError(f"ElevenLabs transcription failed ({r.status_code})")
    return (r.json().get("text") or "").strip()
