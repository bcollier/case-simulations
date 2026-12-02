"""End-to-end API flow. The debrief and interviews run offline (no API key) so tests never spend money."""
import os

os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["ELEVENLABS_API_KEY"] = ""
os.environ["SUPABASE_URL"] = ""
os.environ["FOG_SQLITE"] = "/tmp/fogline-test.db"

from fastapi.testclient import TestClient  # noqa: E402

from fogline import config, scoring  # noqa: E402
from fogline.app import app  # noqa: E402
from fogline.scenario import CHECK_ITEMS, EVIDENCE_CARDS  # noqa: E402

config.ANTHROPIC_API_KEY = ""
config.ELEVENLABS_API_KEY = ""
config.SUPABASE_URL = ""
config.SQLITE_PATH = "/tmp/fogline-test.db"
client = TestClient(app)


def test_full_run():
    assert client.post("/api/runs", json={"andrew_id": "bad id!"}).status_code == 400
    rid = client.post("/api/runs", json={"andrew_id": "tstudent", "course": "45-884"}).json()["id"]
    assert client.post(f"/api/runs/{rid}/phase", json={"to": "pre"}).status_code == 200
    assert client.post(f"/api/runs/{rid}/pre", json={"answers": {"q2": 1}}).json()["phase"] == "briefing"
    assert client.post(f"/api/runs/{rid}/phase", json={"to": "investigate"}).status_code == 200
    # Interviews: capacity is unknown until Marco is asked about it.
    assert client.get(f"/api/runs/{rid}/preview?threshold=0.2&team=4").json()["capacity"] is None
    hello = client.post(f"/api/runs/{rid}/chat/marco", json={"message": "hello"}).json()
    assert hello["revealed"] == []
    ask = client.post(f"/api/runs/{rid}/chat/marco", json={"message": "How many flags can one operator answer on a fog night?"}).json()
    assert "op_capacity" in ask["revealed"]
    assert client.get(f"/api/runs/{rid}/preview?threshold=0.2&team=4").json()["capacity"] == 120
    assert client.get(f"/api/runs/{rid}/chat/marco/audio?i=1").status_code == 503   # no voice key in tests
    # Plan needs every card rated.
    assert client.post(f"/api/runs/{rid}/plan", json={"choice": "team", "why": "x"}).status_code == 400
    for c in EVIDENCE_CARDS:
        r = client.post(f"/api/runs/{rid}/evidence/{c['id']}", json={"rating": c["key"], "why": "x"}).json()
        assert r["match"] and r["note"]
    assert client.post(f"/api/runs/{rid}/plan", json={"choice": "team", "why": "capacity"}).json()["phase"] == "quarter"
    for i in range(4):
        r = client.post(f"/api/runs/{rid}/quarter", json={"threshold": 0.21, "team": 7, "fog_service": "operate",
                                                          "invest": "radar" if i == 0 else "none", "measure": "incidents",
                                                          "main_lever": "team", "main_stage": "Action", "note": "staff to the permit"})
        assert r.status_code == 200, r.text
        if i < 3:
            assert r.json()["quarter"]["results"]["counts"]["fn"] is None   # hidden: incident reports only
    v = client.get(f"/api/runs/{rid}").json()
    assert v["phase"] == "debrief" and v["audit"]["outcome"]
    phase = None
    for ans in ["", "a1", "a2", "a3", "a4"]:
        phase = client.post(f"/api/runs/{rid}/debrief", json={"answer": ans}).json()["phase"]
    assert phase == "post"
    assert client.post(f"/api/runs/{rid}/post", json={"answers": {"q6": "yes with conditions"}}).status_code == 200
    f = client.get(f"/api/runs/{rid}/final").json()
    assert f["code"].startswith("FOG-") and f["andrew_id"] == "tstudent" and set(f["objectives"]) == {"1", "2", "3", "4", "5"}
    assert f["unflagged_true"] >= f["unflagged_seen"]


def test_check_scoring():
    a = {"q1": {"precision": "0.4", "recall": "80"}, "q2": 1, "q3": ["Prediction", "Judgment", "Data", "Action"], "q4": 2, "q5": 1}
    s = scoring.score_check("A", a)
    assert s["total"] == s["max"] == len([i for i in CHECK_ITEMS["A"] if i["kind"] != "text"])
