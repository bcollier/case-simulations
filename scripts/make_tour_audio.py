"""Record Sam's narration for the guided tours once, with his ElevenLabs voice.

    ELEVENLABS_API_KEY=... python3 scripts/make_tour_audio.py

Reads public/tours.json and writes public/audio/tour-<tour>-<step id>.mp3 plus
public/audio/tour-manifest.json (which clips exist and how long they are).
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fogline.scenario import MENTOR_VOICE_ID  # noqa: E402

MODEL = os.environ.get("ELEVENLABS_TTS_MODEL_NARRATION", "eleven_multilingual_v2")
VOICE_SETTINGS = {"stability": 0.55, "similarity_boost": 0.8, "style": 0.15}


def record(text: str) -> bytes:
    """One text-to-speech call in Sam's voice; returns MP3 bytes."""
    body = json.dumps({"text": text, "model_id": MODEL, "voice_settings": VOICE_SETTINGS}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{MENTOR_VOICE_ID}?output_format=mp3_44100_128",
                                 data=body, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    """Record every tour step and write the manifest the front end reads."""
    with open(os.path.join(ROOT, "public", "tours.json")) as f:
        tours = json.load(f)
    out = os.path.join(ROOT, "public", "audio")
    manifest = {}
    for tour, steps in tours.items():
        if tour == "speaker":   # names who narrates, not a tour
            continue
        for step in steps:
            name = f"tour-{tour}-{step['id']}"
            with open(os.path.join(out, f"{name}.mp3"), "wb") as f:
                f.write(record(step["text"]))
            manifest[name] = len(step["text"])
            print(name)
    with open(os.path.join(out, "tour-manifest.json"), "w") as f:
        json.dump(manifest, f)


if __name__ == "__main__":
    main()
