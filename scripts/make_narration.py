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


def words_from_alignment(al: dict) -> list:
    """Group ElevenLabs character timings into words: [{"w": word, "s": start, "e": end}] in seconds."""
    chars, starts, ends = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, t0, t1 = [], "", None, None
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"w": cur, "s": round(t0, 3), "e": round(t1, 3)})
            cur, t0 = "", None
            continue
        if t0 is None:
            t0 = s
        cur, t1 = cur + ch, e
    if cur:
        words.append({"w": cur, "s": round(t0, 3), "e": round(t1, 3)})
    return words


def main():
    """Record every intro scene and write the audio, caption timings and manifest."""
    intro = json.load(open(os.path.join(ROOT, "public", "intro.json")))
    voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else \
        next(c["voice_id"] for c in CHARACTERS if c["id"] == intro["speaker"])
    if not voice:
        sys.exit("No voice id: run scripts/pick_voices.py --add first, or pass --voice VOICE_ID")
    out = os.path.join(ROOT, "public", "audio")
    os.makedirs(out, exist_ok=True)
    manifest = []
    for n, sc in enumerate(intro["scenes"]):
        body = json.dumps({"text": sc["line"], "model_id": MODEL,
                           "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.15}}).encode()
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128",
                                     data=body, method="POST",
                                     headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read())
        open(os.path.join(out, f"intro-{n}.mp3"), "wb").write(base64.b64decode(data["audio_base64"]))
        words = words_from_alignment(data["alignment"])
        json.dump({"words": words}, open(os.path.join(out, f"intro-{n}.json"), "w"))
        manifest.append({"n": n, "chars": len(sc["line"]), "seconds": words[-1]["e"] if words else 0})
        print(f"scene {n}: {len(sc['line'])} chars, {manifest[-1]['seconds']:.1f}s")
    json.dump({"voice": voice, "model": MODEL, "scenes": manifest}, open(os.path.join(out, "intro-manifest.json"), "w"))


if __name__ == "__main__":
    main()
