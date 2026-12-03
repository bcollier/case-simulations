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


def record(text: str) -> bytes:
    body = json.dumps({"text": text, "model_id": MODEL,
                       "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.15}}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{MENTOR_VOICE_ID}?output_format=mp3_44100_128",
                                 data=body, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    tours = json.load(open(os.path.join(ROOT, "public", "tours.json")))
    out = os.path.join(ROOT, "public", "audio")
    manifest = {}
    for tour, steps in tours.items():
        if tour == "speaker":
            continue
        for step in steps:
            name = f"tour-{tour}-{step['id']}"
            open(os.path.join(out, f"{name}.mp3"), "wb").write(record(step["text"]))
            manifest[name] = len(step["text"])
            print(name)
    json.dump(manifest, open(os.path.join(out, "tour-manifest.json"), "w"))


if __name__ == "__main__":
    main()
