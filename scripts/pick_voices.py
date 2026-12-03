"""Pick an ElevenLabs Voice Library voice for each character, matched on gender,
age and accent, and add it to your ElevenLabs library so the API can use it.

    ELEVENLABS_API_KEY=... python3 scripts/pick_voices.py            # show the top matches
    ELEVENLABS_API_KEY=... python3 scripts/pick_voices.py --add      # add the best match per character

Prints the voice_id to put in fogline/scenario.py (CHARACTERS[i]["voice_id"]).
Docs: GET /v1/shared-voices (filters gender, age, accent, language, sort);
POST /v1/voices/add/{public_owner_id}/{voice_id} with {"new_name"}.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

API = "https://api.elevenlabs.io"
WANT = {
    "dana": {"gender": "female", "age": "middle_aged", "accents": ["british", "african"], "words": "warm precise professional"},
    "marco": {"gender": "male", "age": "middle_aged", "accents": ["latin american", "mexican", "spanish"], "words": "calm practical"},
    "priya": {"gender": "female", "age": "middle_aged", "accents": ["indian"], "words": "clear professional"},
    "yuki": {"gender": "female", "age": "middle_aged", "accents": ["japanese"], "words": "calm conversational"},
    "ingrid": {"gender": "female", "age": "old", "accents": ["swedish", "norwegian", "scandinavian", "danish"], "words": "calm authoritative"},
}


def get(path: str, params: dict) -> dict:
    """GET an ElevenLabs endpoint with query parameters."""
    req = urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(params)}", headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def search(cid: str) -> list:
    """Voice Library matches for a character: each accent in turn, with the preferred age first."""
    w = WANT[cid]
    for accent in w["accents"]:
        for age in (w["age"], None):
            params = {"gender": w["gender"], "accent": accent, "language": "en", "page_size": 5, "sort": "usage_character_count_1y"}
            if age:
                params["age"] = age
            voices = get("/v1/shared-voices", params).get("voices", [])
            if voices:
                return voices
    return []


def add(v: dict, cid: str) -> str:
    """Add a shared voice to the account library (needed before the API can use it); returns its voice_id."""
    body = json.dumps({"new_name": f"Fog Line {cid}"}).encode()
    req = urllib.request.Request(f"{API}/v1/voices/add/{v['public_owner_id']}/{v['voice_id']}", data=body, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read()).get("voice_id", v["voice_id"])


def main():
    """Print the top matches per character and, with --add, add the best one to the library."""
    for cid in WANT:
        voices = search(cid)
        if not voices:
            print(f"{cid}: no match found; pick one by hand at elevenlabs.io/voice-library")
            continue
        for v in voices[:3]:
            print(f"{cid}: {v['voice_id']}  {v.get('name')} · {v.get('gender')} · {v.get('age')} · {v.get('accent')} · {v.get('descriptive', '')}")
        if "--add" in sys.argv:
            print(f"{cid}: added as {add(voices[0], cid)}")
        print()


if __name__ == "__main__":
    main()
