"""End-to-end API flow on whichever engine is active (placeholder until engine.py exists).
The debrief runs in offline mode (no API key) so tests never spend money."""
import os

os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["SUPABASE_URL"] = ""
os.environ["FOG_SQLITE"] = "/tmp/fogline-test.db"

from fastapi.testclient import TestClient  # noqa: E402

from fogline import config, scoring  # noqa: E402
from fogline.app import app  # noqa: E402
from fogline.scenario import CHECK_ITEMS, EVIDENCE_CARDS  # noqa: E402

config.ANTHROPIC_API_KEY = ""
config.SUPABASE_URL = ""
config.SQLITE_PATH = "/tmp/fogline-test.db"
client = TestClient(app)


def test_full_run():
    rid = client.post("/api/runs", json={"name": "Test Student", "course": "45-884"}).json()["id"]
    assert client.post(f"/api/runs/{rid}/pre", json={"answers": {"q2": 2}}).status_code == 200
    ratings = {c["id"]: {"rating": c["key"], "why": "x"} for c in EVIDENCE_CARDS}
    assert client.post(f"/api/runs/{rid}/evidence", json={"ratings": ratings, "stated_ratio": 20, "stack": "vision"}).status_code == 200
    for i in range(4):
        r = client.post(f"/api/runs/{rid}/quarter", json={"clear_threshold": 0.6, "fog_threshold": 0.3, "invest": "fog_data" if i == 0 else "none",
                                                         "telemetry": "airbag", "expect_stage": "Judgment", "expect_text": "fewer misses in fog"})
        assert r.status_code == 200
        assert "fn_true" not in r.json()["quarter"]["results"]["fog"]   # hidden until the reveal
    assert client.get(f"/api/runs/{rid}").json()["phase"] == "debrief"
    phase = None
    for ans in ["", "a1", "a2", "a3", "a4"]:
        phase = client.post(f"/api/runs/{rid}/debrief", json={"answer": ans}).json()["phase"]
    assert phase == "post"
    assert client.post(f"/api/runs/{rid}/post", json={"answers": {"q6": "yes with conditions"}}).status_code == 200
    f = client.get(f"/api/runs/{rid}/final").json()
    assert f["code"].startswith("FOG-") and set(f["objectives"]) == {"1", "2", "3", "4", "5"}
    assert f["missed_true"] >= f["missed_logged"]


def test_check_scoring():
    a = {"q1": {"precision": "0.4", "recall": "80"}, "q2": 2, "q3": ["Prediction", "Judgment", "Data", "Action"], "q4": 2, "q5": 1}
    s = scoring.score_check("A", a)
    assert s["total"] == s["max"] == len([i for i in CHECK_ITEMS["A"] if i["kind"] != "text"])
