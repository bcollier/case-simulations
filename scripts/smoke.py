"""Smoke test a deployed Fog Line: plays a full run through the API.

    python3 scripts/smoke.py https://your-deployment.vercel.app [--debrief]

Without --debrief it stops before the AI board (no API spend). Standard library only.
"""
import json
import sys
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
DEBRIEF = "--debrief" in sys.argv


def call(path, body=None):
    req = urllib.request.Request(BASE + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())


def main():
    sc = call("/api/scenario")
    print(f"scenario ok: {len(sc['quarters'])} quarters, engine ready = {sc['engine_ready']}")
    html = urllib.request.urlopen(BASE + "/", timeout=30).read().decode()  # follows the redirect on Vercel
    assert "The Fog Line" in html, "index.html not served"
    print("index page ok")
    rid = call("/api/runs", {"name": "Smoke Test", "course": "smoke"})["id"]
    call(f"/api/runs/{rid}/pre", {"answers": {}})
    ratings = {c["id"]: {"rating": "discount", "why": "smoke"} for c in sc["evidence"]}
    call(f"/api/runs/{rid}/evidence", {"ratings": ratings, "stated_ratio": 20, "stack": "vision"})
    for i in range(4):
        r = call(f"/api/runs/{rid}/quarter", {"clear_threshold": 0.55, "fog_threshold": 0.3, "invest": "radar" if i == 0 else "none",
                                             "telemetry": "full", "expect_stage": "Judgment", "expect_text": "smoke test"})
        fog = r["quarter"]["results"]["fog"]
        print(f"  {r['quarter']['name']}: fog stops {fog['tp']}, phantom {fog['fp']}, missed (logged) {fog['fn_logged']}; cash ${r['state']['cash']/1e6:.1f}M")
    print(f"saved and reloaded run {rid}: phase = {call(f'/api/runs/{rid}')['phase']}")
    if not DEBRIEF:
        print("stopped before the AI debrief (add --debrief to test it)")
        return
    for ans in ["", "We should have bought telemetry earlier.", "The city collects it.", "One miss is worth 20 phantom brakes.", "A rider deserves a straight answer."]:
        t = call(f"/api/runs/{rid}/debrief", {"answer": ans})
        print(f"  board [{t['turn']['stage']}]: {t['turn']['text'][:110]}")
    call(f"/api/runs/{rid}/post", {"answers": {"q6": "Yes with conditions."}})
    f = call(f"/api/runs/{rid}/final")
    print(f"final: code {f['code']}, objectives {f['objectives']}, verdict: {f['verdict']}")


if __name__ == "__main__":
    main()
