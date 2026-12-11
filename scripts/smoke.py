"""Smoke test a deployed Fog Line: plays a full run through the API.

    python3 scripts/smoke.py https://your-deployment.vercel.app [--ai]

Without --ai it never calls Claude (no interviews, mentor or debrief) and
stops before the board debrief. With --ai it runs two interviews, one mentor
question and the full debrief (roughly $0.30-0.50). Standard library only.
"""
import json
from http.cookiejar import CookieJar
import os
import sys
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
AI = "--ai" in sys.argv
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def call(path: str, body: dict = None) -> dict:
    """GET (no body) or POST JSON to the deployment; returns the parsed JSON."""
    req = urllib.request.Request(BASE + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "X-Admin-Key": os.environ.get("FOG_ADMIN_KEY", "")})
    with OPENER.open(req, timeout=120) as r:
        return json.loads(r.read())


def main():
    """Play one full run against the deployment and print what happened at each step."""
    sc = call("/api/scenario")
    print(f"scenario ok: {len(sc['quarters'])} quarters, {len(sc['characters'])} characters, voice {'on' if sc['voice_enabled'] else 'off'}")
    html = urllib.request.urlopen(BASE + "/", timeout=30).read().decode()
    assert "The Fog Line" in html, "index.html not served"
    print("index page ok")
    rid = call("/api/runs", {"first_name": "Smoke", "last_name": "Test", "course": "smoke"})["id"]
    call(f"/api/runs/{rid}/phase", {"to": "pre"})
    call(f"/api/runs/{rid}/pre", {"answers": {}})
    call(f"/api/runs/{rid}/phase", {"to": "investigate"})
    if AI:
        for cid, q in [("marco", "Hi Marco."), ("marco", "How many flags can one operator answer on a fog night, and what does an operator cost?")]:
            r = call(f"/api/runs/{rid}/chat/{cid}", {"message": q})
            print(f"  {cid}: {r['reply'][:110]}  revealed={r['revealed']}")
        print("  mentor:", call(f"/api/runs/{rid}/mentor", {"message": "What should I do first?", "screen": "investigate"})["reply"][:110])
    for c in sc["evidence"]:
        call(f"/api/runs/{rid}/evidence/{c['id']}", {"rating": "caution", "why": "smoke"})
    call(f"/api/runs/{rid}/plan", {"choice": "team", "why": "smoke"})
    for i in range(4):
        r = call(f"/api/runs/{rid}/quarter", {"threshold": 0.21, "team": 7 if i == 0 else 4, "fog_service": "operate",
                                             "invest": "radar" if i == 0 else "none", "measure": "replay",
                                             "main_lever": "team", "main_stage": "Action", "note": "smoke test"})
        q = r["quarter"]["results"]
        print(f"  {r['quarter']['name']}: recall {q['recall']}, stalls/night {q['per_night']['stalls']}, close calls {q['counts']['incidents']}, cash {r['view']['state']['cash'] / 1e6:.1f}M")
    v = call(f"/api/runs/{rid}")
    print(f"audit: {v['audit']['label']}; phase {v['phase']}")
    if not AI:
        print("stopped before the AI debrief (add --ai to test Claude calls)")
        return
    for ans in ["", "Replay review showed our real catch rate.", "The city counts every unflagged hazard.", "Radar cut false alarms in half.", "Riders and residents bear different errors.", "Sample 1 in 10 fog nights by replay; act below 95%."]:
        t = call(f"/api/runs/{rid}/debrief", {"answer": ans})
        print(f"  board [{t['turn']['stage']}]: {t['turn']['text'][:100]}")
    call(f"/api/runs/{rid}/post", {"answers": {"q6": "Yes with conditions."}})
    f = call(f"/api/runs/{rid}/final")
    print(f"final: code {f['code']}, objectives {f['objectives']}")


if __name__ == "__main__":
    main()
