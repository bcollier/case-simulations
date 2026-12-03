"""Generate character avatars with OpenAI's image API (the model behind ChatGPT images).

    OPENAI_API_KEY=... python3 scripts/make_avatars.py [character_id ...]

Writes public/img/avatar-<id>.png (1024px), then the caller converts to 512px JPEG.
Fictional people only; prompts describe a consistent studio-headshot style.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "img")
IMAGES_URL = "https://api.openai.com/v1/images/generations"
MODELS = [os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-2")]   # tried in order; add a fallback model here if needed

STYLE = ("Professional corporate headshot photograph of a fictional person. Head and shoulders, centered, facing the camera "
         "with a slight turn, warm confident expression, natural skin texture, soft diffused studio key light, "
         "plain seamless background in muted blue-gray (#DCE3EA), shallow depth of field, 85mm lens, "
         "clean high-end editorial look, no text, no logos, no jewelry glare.")

PEOPLE = {
    "dana": "A Ghanaian-British woman in her late 30s, head of perception at a robotaxi company. Short natural coily hair, "
            "thin dark-rimmed glasses, charcoal crew-neck sweater over a white collar.",
    "marco": "A Mexican man in his early 40s, remote-assist operations lead. Short dark hair with a little gray at the temples, "
             "trimmed beard, navy work shirt with sleeves rolled, a slim headset resting around his neck.",
    "priya": "An Indian-American woman in her mid 40s, a city government permit officer. Shoulder-length dark hair, "
             "navy blazer over a light blouse, a simple city ID badge on a lanyard.",
    "yuki": "A Japanese woman in her mid 30s, a sensor-company sales engineer. Shoulder-length straight black hair, "
            "light gray tailored jacket over a white blouse, small silver earrings, friendly confident smile.",
    "ingrid": "A Norwegian woman in her late 50s, board chair of a startup. Silver-blond hair in a neat bob, "
              "black tailored blazer, small pearl earrings.",
    "sam": "A Black American man in his early 60s, a retired transportation-safety director who now mentors new executives. "
           "Warm, kind smile, short gray hair and a neatly trimmed gray beard, navy cardigan over a light blue oxford shirt.",
}


def generate(cid: str) -> str:
    """Generate one portrait (trying each model in MODELS) and save it; returns a status line."""
    prompt = f"{STYLE} Subject: {PEOPLE[cid]}"
    last = None
    for model in MODELS:
        body = json.dumps({"model": model, "prompt": prompt, "size": "1024x1024", "quality": "high", "n": 1}).encode()
        req = urllib.request.Request(IMAGES_URL, data=body, method="POST",
                                     headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.loads(r.read())
            path = os.path.join(OUT, f"avatar-{cid}.png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(data["data"][0]["b64_json"]))
            return f"{cid}: {model} -> {path}"
        except urllib.error.HTTPError as e:
            last = f"{model}: HTTP {e.code} {e.read()[:200]!r}"
    return f"{cid}: FAILED {last}"


def main():
    """Generate the characters named on the command line, or all of them."""
    os.makedirs(OUT, exist_ok=True)
    for cid in sys.argv[1:] or PEOPLE:
        print(generate(cid), flush=True)


if __name__ == "__main__":
    main()
