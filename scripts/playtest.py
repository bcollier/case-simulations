"""Play many complete games through the API and check that every results screen adds up.

    python3 scripts/playtest.py http://localhost:8770 [--games 20] [--seed 7]

Each game uses a different strategy (thresholds above or below the permit line, team
sizes, upgrades, pausing fog nights, incident reports vs. replay review), interviews a few
characters, plays all four quarters, the debrief, the post-check and the final screen.
It then checks the final screen against the quarter-by-quarter records. Prints one line
per game and the run ids (open /index.html?run=<id> to see the final screen). Exits 1 on
any failed check. Standard library only.
"""
import json
from http.cookiejar import CookieJar
import os
import random
import sys
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "http://localhost:8770"
GAMES = int(sys.argv[sys.argv.index("--games") + 1]) if "--games" in sys.argv else 20
SEED = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 7
START_CASH = 10_000_000   # START_STATE["cash"] in fogline/scenario.py (this script uses only the HTTP API)
LEVER_STAGE = {"threshold": "Judgment", "team": "Action", "invest": "Prediction", "measure": "Outcome", "fog_service": "Judgment"}
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def call(path, body=None):
    """GET or POST JSON to the game API."""
    req = urllib.request.Request(BASE + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "X-Admin-Key": os.environ.get("FOG_ADMIN_KEY", "")})
    with OPENER.open(req, timeout=120) as r:
        return json.loads(r.read())


def strategy(rng: random.Random, n: int) -> dict:
    """A varied but plausible plan for one game."""
    return {
        "offset": rng.choice([-0.12, -0.05, 0.0, 0.0, 0.03, 0.08, 0.2]),     # threshold vs. the permit line
        "team": [rng.choice([3, 4, 5, 7, 8]) for _ in range(4)],
        "invest": rng.choice([["none"] * 4, ["radar", "none", "none", "none"], ["none", "lidar", "none", "none"],
                              ["radar", "fog_data", "none", "fog_data"], ["fog_data", "fog_data", "fog_data", "none"]]),
        "pause": [rng.random() < 0.12 for _ in range(4)],
        "measure": rng.choice(["incidents", "replay", "mixed"]),
        "interviews": rng.sample(["marco", "dana", "ingrid", "yuki", "priya"], k=rng.randint(0, 4)),
        "name": f"Tester {'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[(n - 1) % 26]}",
    }


QUESTIONS = {
    "marco": "I'm sizing the team for Q1. How many flags can one operator answer on a fog night, and what does an operator cost?",
    "dana": "How many flags do the cameras send at 95%, and what would radar or lidar change in false alarms?",
    "ingrid": "What would pausing fog nights cost us, and how will the board judge the year?",
    "yuki": "What does a radar retrofit cost per car, and what is the lidar price now?",
    "priya": "How will the city audit the 95% rule? Do incident reports count everything?",
}


def play(rng: random.Random, n: int) -> dict:
    """Play one full game; return the final screen, the full run, and the strategy."""
    plan = strategy(rng, n)
    rid = call("/api/runs", {"first_name": "Player", "last_name": plan["name"], "course": "playtest"})["id"]
    call(f"/api/runs/{rid}/phase", {"to": "pre"})
    call(f"/api/runs/{rid}/pre", {"answers": {"q2": rng.randint(0, 3), "q4": rng.randint(0, 3)}})
    call(f"/api/runs/{rid}/phase", {"to": "investigate"})
    for cid in plan["interviews"]:
        call(f"/api/runs/{rid}/greet/{cid}", {})
        call(f"/api/runs/{rid}/chat/{cid}", {"message": QUESTIONS[cid]})
    scenario = call("/api/scenario")
    for card in scenario["evidence"]:
        call(f"/api/runs/{rid}/evidence/{card['id']}", {"rating": rng.choice(["rely", "caution", "set_aside"]), "why": "playtest"})
    call(f"/api/runs/{rid}/plan", {"choice": rng.choice(list(scenario["opening_plan"]["options"])), "why": "playtest"})
    for q in range(4):
        team = plan["team"][q]
        permit_t = call(f"/api/runs/{rid}/preview?threshold=0.5&team={team}")["permit_threshold"]
        lever = rng.choice(list(LEVER_STAGE))
        measure = plan["measure"] if plan["measure"] != "mixed" else rng.choice(["incidents", "replay"])
        call(f"/api/runs/{rid}/quarter", {
            "threshold": round(min(1, max(0, permit_t + plan["offset"])), 3), "team": team,
            "fog_service": "pause" if plan["pause"][q] else "operate", "invest": plan["invest"][q], "measure": measure,
            "main_lever": lever, "main_stage": LEVER_STAGE[lever], "note": "playtest"})
    for answer in ["", "We measured with replays.", "The city counts every unflagged hazard.", "Radar moved the curve.", "Riders bear stalls.", "Sample every fog night; trigger below 95%."]:
        call(f"/api/runs/{rid}/debrief", {"answer": answer})
    call(f"/api/runs/{rid}/post", {"answers": {"q6": "Yes, with conditions."}})
    return {"id": rid, "final": call(f"/api/runs/{rid}/final"), "run": call(f"/api/runs/{rid}"), "plan": plan}


def check(game: dict) -> list:
    """Every number on the final screen must match the quarter records. Returns failures."""
    f, run = game["final"], game["run"]
    qs = run["quarters"]
    fails = []

    def expect(ok: bool, what: str) -> None:
        if not ok:
            fails.append(what)

    expect(len(qs) == 4, "four quarters played")
    expect(f["unflagged_true"] == sum(q["results"]["counts"]["fn"] for q in qs), "hazards never flagged = sum of quarters")
    seen = sum(q["results"]["counts"]["fn"] if q["decision"]["measure"] == "replay" else q["results"]["counts"]["incidents"] for q in qs)
    expect(f["unflagged_seen"] == seen, "hazards seen = replay counts + reported close calls")
    expect(f["unflagged_seen"] <= f["unflagged_true"], "seen never exceeds true")
    expect(f["stalls"] == sum(q["results"]["counts"]["stalls"] for q in qs), "stalls = sum of quarters")
    expect(abs(f["state"]["cash"] - (START_CASH + sum(q["results"]["cash_change"] for q in qs))) <= 1, "cash = start + quarterly changes")
    expect(f["audit"]["violations"] == sum(0 if r["ok"] else 1 for r in f["audit"]["rows"]), "audit violation count")
    expect(f["audit"]["outcome"] in {"all_weather", "conditions", "clear_only", "suspended"}, "audit outcome is known")
    if qs[-1]["results"]["operated"] is False and f["audit"]["outcome"] != "suspended":
        expect(f["audit"]["outcome"] == "clear_only", "pausing in Q4 means clear weather only")
    expect(set(f["objectives"]) == {"1", "2", "3", "4", "5"} and set(f["objectives"].values()) <= {"shown", "partly", "not yet", "no evidence"}, "objectives 1-5")
    expect(f["code"].startswith("FOG-") and len(f["code"]) == 11, "completion code format")
    expect(f["student"] == f"Player {game['plan']['name']}", "student name on the final screen")
    expect(0 <= f["facts_found"] <= f["facts_total"], "facts found within total")
    expect(1.0 <= f["state"]["rider_rating"] <= 5.0 and 0 <= f["state"]["city_trust"] <= 100, "rating and trust in range")
    return fails


def main():
    """Play GAMES games, print one line each, and exit 1 if any check failed."""
    rng = random.Random(SEED)
    failures = 0
    print(f"{'game':10} {'permit':34} {'cash':>8} {'rating':>6} {'trust':>5} {'missed':>6} {'seen':>4} {'stalls':>6} facts  checks")
    for n in range(1, GAMES + 1):
        game = play(rng, n)
        f, fails = game["final"], check(game)
        failures += bool(fails)
        print(f"{game['plan']['name']:10} {f['audit']['label'][:34]:34} {f['state']['cash'] / 1e6:7.2f}M {f['state']['rider_rating']:6.2f} "
              f"{f['state']['city_trust']:5.0f} {f['unflagged_true']:6} {f['unflagged_seen']:4} {f['stalls']:6} {f['facts_found']:2}/{f['facts_total']}  "
              f"{'ok' if not fails else 'FAIL: ' + '; '.join(fails)}  run={game['id']}")
    print(f"\n{GAMES - failures} of {GAMES} games passed every check")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
