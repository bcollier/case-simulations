"""Record the intro narration once with ElevenLabs and save it with the site,
so every student hears a realistic voice at no per-student cost.

    ELEVENLABS_API_KEY=... python3 scripts/make_narration.py [--voice VOICE_ID]

Reads public/intro.json. Writes public/audio/intro-<n>.mp3 and
public/audio/intro-<n>.json (word start/end times for the captions), plus
public/audio/intro-manifest.json. The voice defaults to Ingrid's voice_id in
fogline/scenario.py. Uses POST /v1/text-to-speech/{voice_id}/with-timestamps
(JSON with audio_base64 and character alignment).
"""
import base64
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fogline.scenario import CHARACTERS  # noqa: E402

MODEL = os.environ.get("ELEVENLABS_TTS_MODEL_NARRATION", "eleven_multilingual_v2")
VOICE_SETTINGS = {"stability": 0.5, "similarity_boost": 0.8, "style": 0.15}


def words_from_alignment(alignment: dict) -> list:
    """Group ElevenLabs character timings into words: [{"w": word, "s": start, "e": end}] in seconds."""
    chars = alignment["characters"]
    starts, ends = alignment["character_start_times_seconds"], alignment["character_end_times_seconds"]
    words, word, word_start, word_end = [], "", None, None
    for ch, start, end in zip(chars, starts, ends):
        if ch.isspace():
            if word:
                words.append({"w": word, "s": round(word_start, 3), "e": round(word_end, 3)})
            word, word_start = "", None
            continue
        if word_start is None:
            word_start = start
        word, word_end = word + ch, end
    if word:   # the last word has no space after it
        words.append({"w": word, "s": round(word_start, 3), "e": round(word_end, 3)})
    return words


def record(voice: str, text: str) -> dict:
    """One text-to-speech call with timings; returns {"audio_base64", "alignment"}."""
    body = json.dumps({"text": text, "model_id": MODEL, "voice_settings": VOICE_SETTINGS}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128",
                                 data=body, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def main():
    """Record every intro scene and write the audio, caption timings and manifest."""
    with open(os.path.join(ROOT, "public", "intro.json")) as f:
        intro = json.load(f)
    voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else \
        next(c["voice_id"] for c in CHARACTERS if c["id"] == intro["speaker"])
    if not voice:
        sys.exit("No voice id: run scripts/pick_voices.py --add first, or pass --voice VOICE_ID")
    out = os.path.join(ROOT, "public", "audio")
    os.makedirs(out, exist_ok=True)
    manifest = []
    for n, sc in enumerate(intro["scenes"]):
        data = record(voice, sc["line"])
        with open(os.path.join(out, f"intro-{n}.mp3"), "wb") as f:
            f.write(base64.b64decode(data["audio_base64"]))
        words = words_from_alignment(data["alignment"])
        with open(os.path.join(out, f"intro-{n}.json"), "w") as f:
            json.dump({"words": words}, f)
        manifest.append({"n": n, "chars": len(sc["line"]), "seconds": words[-1]["e"] if words else 0})
        print(f"scene {n}: {len(sc['line'])} chars, {manifest[-1]['seconds']:.1f}s")
    with open(os.path.join(out, "intro-manifest.json"), "w") as f:
        json.dump({"voice": voice, "model": MODEL, "scenes": manifest}, f)


if __name__ == "__main__":
    main()
