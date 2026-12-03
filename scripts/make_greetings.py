"""Record each character's greetings once with their ElevenLabs voice and save
them with the site (public/audio/greet-<character>-<n>.mp3).

    ELEVENLABS_API_KEY=... python3 scripts/make_greetings.py
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fogline.scenario import CHARACTERS, GREETINGS, MENTOR_VOICE_ID  # noqa: E402

MODEL = os.environ.get("ELEVENLABS_TTS_MODEL_NARRATION", "eleven_multilingual_v2")
VOICES = {c["id"]: c["voice_id"] for c in CHARACTERS} | {"mentor": MENTOR_VOICE_ID}
VOICE_SETTINGS = {"stability": 0.5, "similarity_boost": 0.8, "style": 0.2}


def record(voice_id: str, text: str) -> bytes:
    """One text-to-speech call; returns MP3 bytes."""
    body = json.dumps({"text": text, "model_id": MODEL, "voice_settings": VOICE_SETTINGS}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                                 data=body, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    """Record every greeting for every character (and Sam) into public/audio."""
    out = os.path.join(ROOT, "public", "audio")
    os.makedirs(out, exist_ok=True)
    for cid, lines in GREETINGS.items():
        for n, text in enumerate(lines):
            path = os.path.join(out, f"greet-{cid}-{n}.mp3")
            with open(path, "wb") as f:
                f.write(record(VOICES[cid], text))
            print(f"{cid} {n}: {len(text)} chars -> {os.path.basename(path)}")


if __name__ == "__main__":
    main()
