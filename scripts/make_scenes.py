"""Generate the game's photographic scene images with OpenAI's image API (gpt-image-2).

    OPENAI_API_KEY=... python3 scripts/make_scenes.py [scene ...]

Writes public/img/photo/<scene>.png (1536x1024); convert to JPEG afterwards (see README).
Everything shown is fictional: no real company logos, no readable text, no real people.
"""
import base64
import concurrent.futures
import json
import os
import sys
import urllib.error
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "img", "photo")
IMAGES_URL = "https://api.openai.com/v1/images/generations"
MODEL = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2")
PARALLEL_REQUESTS = 4   # each image takes minutes, so a few run at once

STYLE = ("Photorealistic cinematic photograph, shot on a full-frame camera with a 35mm lens, natural light, "
         "shallow depth of field, rich but restrained color grade with deep blacks, cool grays and a few warm accents, "
         "high production value like a premium documentary still. No readable text, no logos, no brand names, "
         "no watermarks. ")
ROBOTAXI = ("a sleek white fully electric autonomous robotaxi (a generic modern compact crossover, not any real brand) "
            "with a low-profile roof sensor pod, small cameras at the mirrors, and a thin crimson stripe along the side")

SCENES = {
    "hero": f"Dawn in Pittsburgh: {ROBOTAXI} crosses a steel arch truss bridge over the Monongahela River, thick river fog "
            "rolling over the water, the downtown skyline faint in the mist behind it, the sun just rising as an amber glow, "
            "headlights cutting soft beams through the fog. Wide establishing shot with calm dark space on the left third.",
    "office": "A modern startup office in a converted brick industrial building in Pittsburgh's Strip District at early morning, "
              "large steel-framed windows with fog outside, a long wooden table with laptops and coffee, city map on a screen "
              "(abstract, no text), warm lamp light, empty chairs waiting for a team meeting.",
    "fleet": f"Three of {ROBOTAXI.replace('a sleek', 'sleek')} lined up at a charging depot in Pittsburgh at blue hour, "
             "wet pavement reflecting the lights, brick warehouses and a hillside of houses in the background, light mist.",
    "bridge": f"Pre-dawn on a Pittsburgh steel truss bridge in dense fog: {ROBOTAXI} in the foreground with headlights on, "
              "and ahead of it, barely visible in the fog, a cyclist with a dim rear light. Tense, quiet, moody atmosphere, "
              "visibility only a few car lengths.",
    "city": "The facade of a stately early-twentieth-century city government building in downtown Pittsburgh on a gray, misty "
            "morning, granite columns, wet sidewalk, a few people in coats walking past, serious civic atmosphere.",
    "remote_ops": "A dim remote-operations center at night: two operators wearing headsets seen from behind, facing a wall of "
                  "monitors showing foggy street camera feeds with soft red bounding boxes around shapes, glowing screens "
                  "lighting the room, focused and calm.",
    "q1": f"Winter in Pittsburgh: {ROBOTAXI} drives along a riverside road in heavy fog, snow on the banks, bare trees, "
          "low pale sun, cold blue tones.",
    "q2": f"Spring in Pittsburgh: {ROBOTAXI} on a rain-soaked street in the evening, wet asphalt reflecting traffic lights, "
          "light mist, budding trees, a row of colorful old houses on a hill.",
    "q3": f"Late summer evening in Pittsburgh near the riverfront stadiums: crowds of people walking after a game, string "
          f"lights, warm golden light, a hint of mist over the river, {ROBOTAXI} waiting at a crosswalk.",
    "q4": f"A winter night in Pittsburgh: {ROBOTAXI} on a downtown street in thick fog, holiday lights in shop windows "
          "blurred by the mist, light snow, glowing streetlights, quiet and moody.",
}


def generate(name: str) -> str:
    """One image; returns a status line."""
    body = json.dumps({"model": MODEL, "prompt": STYLE + SCENES[name], "size": "1536x1024", "quality": "high", "n": 1}).encode()
    req = urllib.request.Request(IMAGES_URL, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=400) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        return f"{name}: FAILED HTTP {e.code} {e.read()[:200]!r}"
    with open(os.path.join(OUT, f"{name}.png"), "wb") as f:
        f.write(base64.b64decode(data["data"][0]["b64_json"]))
    return f"{name}: ok"


def main():
    """Generate the scenes named on the command line, or all of them."""
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(SCENES)
    with concurrent.futures.ThreadPoolExecutor(max_workers=PARALLEL_REQUESTS) as pool:
        for line in pool.map(generate, names):
            print(line, flush=True)


if __name__ == "__main__":
    main()
