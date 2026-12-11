"""The HTTP API end to end (fogline/app.py), with a fresh SQLite store per test and no network."""
import pytest

from fogline import config, engine, speech, store
from fogline.scenario import CHARACTERS, EVIDENCE_CARDS, GREETINGS, QUARTERS
from helpers import ADMIN_KEY, decision

ADMIN = {"X-Admin-Key": ADMIN_KEY}


def start(client, to="story") -> str:
    """Create a run and walk it forward to phase `to`."""
    rid = client.post("/api/runs", json={"first_name": "Tess", "last_name": "Student", "course": "45-884"}).json()["id"]
    order = ["story", "pre", "briefing", "investigate", "quarter"]
    steps = {
        "pre": lambda: client.post(f"/api/runs/{rid}/phase", json={"to": "pre"}),
        "briefing": lambda: client.post(f"/api/runs/{rid}/pre", json={"answers": {"q2": 1}}),
        "investigate": lambda: client.post(f"/api/runs/{rid}/phase", json={"to": "investigate"}),
        "quarter": lambda: (rate_all(client, rid), client.post(f"/api/runs/{rid}/plan", json={"choice": "team", "why": "x"})),
    }
    for phase in order[1:order.index(to) + 1]:
        steps[phase]()
    return rid


def rate_all(client, rid):
    for c in EVIDENCE_CARDS:
        client.post(f"/api/runs/{rid}/evidence/{c['id']}", json={"rating": c["key"], "why": "x"})


def play_all(client, rid, **d):
    for _ in QUARTERS:
        r = client.post(f"/api/runs/{rid}/quarter", json=decision(**d))
        assert r.status_code == 200, r.text
    return r.json()


# ---------- scenario and runs ----------

def test_scenario_lists_content_and_voice_flags(client):
    s = client.get("/api/scenario").json()
    assert len(s["quarters"]) == 4 and len(s["characters"]) == len(CHARACTERS)
    assert s["voice_enabled"] is False and s["mentor_voice"] is False   # no ElevenLabs key in tests
    assert "key" not in s["evidence"][0]                                  # answers stay on the server
    assert all("answer" not in item for item in s["pre"] + s["post"] + s["forms"]["A"] + s["forms"]["B"] + s["post_only"])
    assert s["engine_ready"] is True


@pytest.mark.parametrize("first,last", [("", "Student"), ("Tess", ""), ("T3ss", "Student"), ("Tess", "x" * 41), ("<b>", "Student")])
def test_name_is_validated(client, first, last):
    assert client.post("/api/runs", json={"first_name": first, "last_name": last}).status_code in (400, 422)


def test_name_sign_in_labels_the_run(client):
    rid = start(client)
    view = client.get(f"/api/runs/{rid}").json()
    assert view["student"] == "Tess Student" and "andrew_id" not in view


def test_accented_and_hyphenated_names_are_allowed(client):
    r = client.post("/api/runs", json={"first_name": "José", "last_name": "O'Neill-Núñez"})
    assert r.status_code == 200


# ---------- class codes ----------

def test_class_code_signs_in_without_a_name_and_resumes(client):
    codes = client.post("/api/admin/codes", headers=ADMIN, json={"course": "45-884", "count": 3}).json()
    assert codes["course"] == "45-884" and len(codes["codes"]) == 3
    code = codes["codes"][1]["code"]
    assert codes["codes"][1]["link"].endswith(f"/#code={code}")
    assert client.get(f"/api/codes/{code}").status_code == 404
    first = client.post("/api/runs", json={"code": code.lower()}).json()
    assert first["resumed"] is False
    view = client.get(f"/api/runs/{first['id']}").json()
    assert view["student"] == codes["codes"][1]["participant"] and view["course"] == "45-884"
    assert view["uses_class_code"] and code not in str(view)
    again = client.post("/api/runs", json={"code": f"  {code} "}).json()
    assert again == {"id": first["id"], "resumed": True}          # the code is the student's login


def test_forged_or_malformed_codes_are_rejected(client):
    good = client.post("/api/admin/codes", headers=ADMIN, json={"course": "45-884", "count": 1}).json()["codes"][0]["code"]
    forged = good[:-1] + ("A" if good[-1] != "A" else "B")
    for bad in (forged, "45884-01", "nonsense", "45884-01-0000"):
        assert client.post("/api/runs", json={"code": bad}).status_code == 400


def test_making_codes_needs_the_admin_key_and_sane_sizes(client):
    assert client.post("/api/admin/codes", json={"course": "45-884", "count": 3}).status_code == 403
    assert client.post("/api/admin/codes", headers=ADMIN, json={"course": "45-884", "count": 0}).status_code == 422
    assert client.post("/api/admin/codes", headers=ADMIN, json={"course": "--", "count": 2}).status_code == 400


# ---------- invitation requests ----------

def test_invitation_request_flow(client):
    assert client.post("/api/invites", json={"email": "not-an-email"}).status_code == 400
    assert client.post("/api/invites", json={"email": "Pat@Example.edu", "name": "Pat Lee", "role": "instructor"}).json() == {"ok": True}
    assert client.get("/api/admin/invites").status_code == 403
    invites = client.get("/api/admin/invites", headers=ADMIN).json()["invites"]
    assert len(invites) == 1 and invites[0]["email"] == "pat@example.edu" and invites[0]["status"] == "pending"
    ok = client.post(f"/api/admin/invites/{invites[0]['id']}/approve", headers=ADMIN).json()
    assert ok["link"].endswith(f"#code={ok['code']}") and ok["mailto"].startswith("mailto:pat%40example.edu?subject=")
    assert client.post("/api/runs", json={"code": ok["code"]}).status_code == 200
    again = client.post(f"/api/admin/invites/{invites[0]['id']}/approve", headers=ADMIN).json()
    assert again["code"] == ok["code"]                              # approving twice keeps the same code
    assert client.get("/api/admin/invites", headers=ADMIN).json()["invites"][0]["status"] == "approved"


def test_honeypot_requests_are_ignored(client):
    assert client.post("/api/invites", json={"email": "bot@spam.com", "website": "http://spam"}).json() == {"ok": True}
    assert client.get("/api/admin/invites", headers=ADMIN).json()["invites"] == []


def test_invites_never_appear_as_runs(client):
    client.post("/api/invites", json={"email": "pat@example.edu"})
    start(client)
    assert len(client.get("/api/admin/summary", headers=ADMIN).json()["runs"]) == 1
    assert len(client.get("/api/admin/export.csv", headers=ADMIN).text.strip().splitlines()) == 2


def test_unknown_or_malformed_run_is_404(client):
    assert client.get("/api/runs/" + "f" * 32).status_code == 404
    assert client.get("/api/runs/not-a-run").status_code == 404


def test_only_allowed_phase_steps(client):
    rid = start(client)
    assert client.post(f"/api/runs/{rid}/phase", json={"to": "quarter"}).status_code == 400
    assert client.post(f"/api/runs/{rid}/phase", json={"to": "pre"}).json()["phase"] == "pre"
    assert client.post(f"/api/runs/{rid}/phase", json={"to": "pre"}).status_code == 400


# ---------- investigation ----------

def test_evidence_rating_is_validated_and_scored(client):
    rid = start(client, "investigate")
    assert client.post(f"/api/runs/{rid}/evidence/nope", json={"rating": "rely"}).status_code == 400
    assert client.post(f"/api/runs/{rid}/evidence/ops_pilot", json={"rating": "maybe"}).status_code == 400
    r = client.post(f"/api/runs/{rid}/evidence/ops_pilot", json={"rating": "rely", "why": "own data"}).json()
    assert r["match"] is True and r["note"] and r["advisor"] == "marco"


def test_plan_needs_every_card_and_a_valid_choice(client):
    rid = start(client, "investigate")
    assert client.post(f"/api/runs/{rid}/plan", json={"choice": "team"}).status_code == 400
    rate_all(client, rid)
    assert client.post(f"/api/runs/{rid}/plan", json={"choice": "magic"}).status_code == 400
    assert client.post(f"/api/runs/{rid}/plan", json={"choice": "team", "why": "x"}).json()["phase"] == "quarter"


def test_chat_is_gated_by_phase_and_character(client):
    rid = start(client, "pre")
    assert client.post(f"/api/runs/{rid}/chat/marco", json={"message": "hi"}).status_code == 400
    rid = start(client, "investigate")
    assert client.post(f"/api/runs/{rid}/chat/nobody", json={"message": "hi"}).status_code == 404
    r = client.post(f"/api/runs/{rid}/chat/marco", json={"message": "How many flags can one operator answer on a fog night?"}).json()
    assert r["revealed"] == ["op_capacity"] and r["index"] == 1
    assert r["view"]["known"]["capacity_per_operator"] == engine.FLAGS_PER_OPERATOR_NIGHT


def test_preview_hides_capacity_until_marco_is_asked(client):
    rid = start(client, "investigate")
    assert client.get(f"/api/runs/{rid}/preview?threshold=0.2&team=4").json()["capacity"] is None
    client.post(f"/api/runs/{rid}/chat/marco", json={"message": "How many flags can one operator answer on a fog night?"})
    p = client.get(f"/api/runs/{rid}/preview?threshold=0.2&team=4").json()
    assert p["capacity"] == 4 * engine.FLAGS_PER_OPERATOR_NIGHT and p["operators_needed_at_permit"] > 4


def test_curves_add_sensor_comparison_once_dana_explains(client):
    rid = start(client, "investigate")
    assert "compare" not in client.get(f"/api/runs/{rid}/curves").json()
    client.post(f"/api/runs/{rid}/chat/dana", json={"message": "To flag 95% of fog hazards how many flags would cameras radar lidar sensors raise?"})
    assert len(client.get(f"/api/runs/{rid}/curves").json()["compare"]) == 2


def test_distributions_validate_stack(client):
    assert client.get("/api/distributions?stack=warp").status_code == 400
    assert len(client.get("/api/distributions?stack=fusion").json()["x"]) == 60


@pytest.mark.parametrize("who,role,key", [("marco", "character", "chats"), ("mentor", "mentor", "mentor")])
def test_greeting_is_stored_once(client, who, role, key):
    rid = start(client, "investigate")
    first = client.post(f"/api/runs/{rid}/greet/{who}").json()
    assert first["greeted"] is True and first["audio"].startswith(f"/audio/greet-{who}-")
    history = first["view"][key][who] if key == "chats" else first["view"][key]
    assert history[0]["role"] == role and history[0]["text"] in GREETINGS[who]
    assert client.post(f"/api/runs/{rid}/greet/{who}").json()["greeted"] is False
    assert client.post(f"/api/runs/{rid}/greet/nobody").status_code == 404


def test_audio_routes_without_voice(client):
    rid = start(client, "investigate")
    client.post(f"/api/runs/{rid}/chat/marco", json={"message": "hi"})
    assert client.get(f"/api/runs/{rid}/chat/marco/audio?i=0").status_code == 404   # that's the student's turn
    assert client.get(f"/api/runs/{rid}/chat/marco/audio?i=1").status_code == 503   # no ElevenLabs key
    assert client.get(f"/api/runs/{rid}/mentor/audio?i=0").status_code == 404
    assert client.post(f"/api/runs/{rid}/stt", content=b"").status_code == 400
    assert client.post(f"/api/runs/{rid}/stt", content=b"abc", headers={"content-type": "audio/webm"}).status_code == 503


def test_audio_route_streams_voice_when_configured(client, monkeypatch):
    rid = start(client, "investigate")
    client.post(f"/api/runs/{rid}/chat/marco", json={"message": "hi"})
    monkeypatch.setattr(speech, "tts", lambda voice, text, run=None, purpose="": b"mp3-bytes")
    r = client.get(f"/api/runs/{rid}/chat/marco/audio?i=1")
    assert r.status_code == 200 and r.headers["content-type"] == "audio/mpeg" and r.content == b"mp3-bytes"


def test_mentor_route_answers_offline(client):
    rid = start(client, "investigate")
    assert "offline" in client.post(f"/api/runs/{rid}/mentor", json={"message": "help", "screen": "x"}).json()["reply"]


# ---------- quarters, debrief, final ----------

def test_quarter_is_validated(client):
    rid = start(client, "investigate")
    assert client.post(f"/api/runs/{rid}/quarter", json=decision()).status_code == 400   # not in the quarter phase yet
    rid = start(client, "quarter")
    for bad in [{"invest": "x"}, {"measure": "x"}, {"fog_service": "x"}, {"main_lever": "x"}, {"main_stage": "x"}]:
        assert client.post(f"/api/runs/{rid}/quarter", json=decision(**bad)).status_code == 400
    assert client.post(f"/api/runs/{rid}/quarter", json=decision(threshold=2)).status_code == 422


def test_quarter_hides_unflagged_until_the_audit(client):
    rid = start(client, "quarter")
    q = client.post(f"/api/runs/{rid}/quarter", json=decision(measure="incidents")).json()["quarter"]
    assert q["results"]["counts"]["fn"] is None
    q = client.post(f"/api/runs/{rid}/quarter", json=decision(measure="replay")).json()["quarter"]
    assert q["results"]["counts"]["fn"] is not None


def test_full_game_to_final_screen(client):
    rid = start(client, "quarter")
    last = play_all(client, rid, threshold=0.21, team=7)
    assert last["view"]["phase"] == "debrief" and last["view"]["audit"]["outcome"]
    assert last["quarter"]["results"]["counts"]["fn"] is not None   # the reveal: true numbers after Q4
    assert client.post(f"/api/runs/{rid}/quarter", json=decision()).status_code == 400
    assert client.get(f"/api/runs/{rid}/final").status_code == 400
    phase = None
    for answer in ["", "a1", "a2", "a3", "a4", "a5"]:
        phase = client.post(f"/api/runs/{rid}/debrief", json={"answer": answer}).json()["phase"]
    assert phase == "post"
    assert client.post(f"/api/runs/{rid}/debrief", json={"answer": "late"}).status_code == 400
    client.post(f"/api/runs/{rid}/post", json={"answers": {"q6": "yes with conditions"}})
    f = client.get(f"/api/runs/{rid}/final").json()
    assert f["code"].startswith("FOG-") and len(f["code"]) == 11 and f["student"] == "Tess Student"
    assert set(f["objectives"]) == {"1", "2", "3", "4", "5"}
    assert f["unflagged_true"] >= f["unflagged_seen"] and f["facts_total"] == sum(len(c["secrets"]) for c in CHARACTERS)
    assert f["pre"]["max"] == 6 and f["post"]["max"] == 6


# ---------- instructor ----------

def test_admin_routes_need_the_key(client):
    for path in ["/api/admin/summary", "/api/admin/export.csv", "/api/admin/runs/" + "0" * 32]:
        assert client.get(path).status_code == 403
        assert client.get(path, headers={"X-Admin-Key": "wrong"}).status_code == 403


def test_admin_routes_are_closed_when_no_key_is_configured(client, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_KEY", "")
    assert client.get("/api/admin/summary", headers={"X-Admin-Key": ""}).status_code == 403


def test_admin_summary_totals_calls_and_costs(client):
    rid = start(client, "investigate")
    run = store.load(rid)
    run["api_log"] = [{"t": 1.0, "vendor": "anthropic", "purpose": "interview:marco", "model": "claude-sonnet-5-5",
                       "status": "end_turn", "ms": 900, "cost": 0.004, "input_tokens": 1500, "output_tokens": 100},
                      {"t": 2.0, "vendor": "elevenlabs", "purpose": "tts:marco", "model": "eleven_flash_v2_5",
                       "status": "error 401", "ms": 100, "cost": 0.0, "characters": 40}]
    store.save(run)
    s = client.get("/api/admin/summary", headers=ADMIN).json()
    assert s["total_calls"] == 2 and s["total_cost"] == pytest.approx(0.004)
    by = {b["purpose"]: b for b in s["by_purpose"]}
    assert by["interview"]["input_tokens"] == 1500 and by["tts"]["errors"] == 1
    assert s["runs"][0]["student"] == "Tess Student" and s["runs"][0]["cost"] == pytest.approx(0.004)
    assert s["recent"][0]["purpose"] == "tts:marco" and s["recent"][0]["run"] == rid[:8]


def test_admin_run_shows_every_conversation(client):
    rid = start(client, "investigate")
    client.post(f"/api/runs/{rid}/chat/marco", json={"message": "hi"})
    client.post(f"/api/runs/{rid}/mentor", json={"message": "help"})
    d = client.get(f"/api/admin/runs/{rid}", headers=ADMIN).json()
    assert d["student"] == "Tess Student" and len(d["chats"]["Marco Ruiz"]) == 2 and len(d["mentor"]) == 2


def test_export_csv_only_accepts_the_admin_header(client):
    rid = start(client, "quarter")
    play_all(client, rid)
    by_header = client.get("/api/admin/export.csv", headers=ADMIN).text.splitlines()
    assert client.get(f"/api/admin/export.csv?key={ADMIN_KEY}").status_code == 403
    assert by_header[0].endswith("completion_code,api_calls,api_cost_usd")
    assert by_header[1].split(",")[1] == "Tess Student" and by_header[0].startswith("run_id,student,class_code,course")


def test_export_skips_runs_from_before_the_redesign(client):
    store.save({"id": "a" * 32, "name": "old", "state": {}, "quarters": []})
    assert len(client.get("/api/admin/export.csv", headers=ADMIN).text.splitlines()) == 1


# ---------- storage ----------

def test_sqlite_store_round_trip():
    store.save({"id": "b" * 32, "x": 1})
    assert store.load("b" * 32)["x"] == 1 and store.load("c" * 32) is None
    assert [r["id"] for r in store.all_runs()] == ["b" * 32]


def test_admin_prompts_show_every_character_and_need_the_key(client, monkeypatch):
    from fogline import config
    monkeypatch.setattr(config, "ADMIN_KEY", "k")
    assert client.get("/api/admin/prompts").status_code in (401, 403)
    d = client.get("/api/admin/prompts", headers={"X-Admin-Key": "k"}).json()
    assert {c["id"] for c in d["characters"]} == {"ingrid", "marco", "dana", "priya", "yuki"}
    marco = next(c for c in d["characters"] if c["id"] == "marco")
    assert "You are Marco Ruiz" in marco["prompt"] and marco["secrets"] and marco["greetings"]
    assert "Sam Whitaker" in d["mentor"]["prompt"] and "board" in d["board"]["prompt"]
