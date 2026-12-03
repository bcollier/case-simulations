"""Robustness, privacy and storage tests.

- Fuzzing: every API route (found from the app itself, so new routes are covered automatically)
  is sent malformed input and must answer with a 4xx, never a 500. (503 is allowed: it is the
  deliberate "voice isn't configured" answer from the speech routes.)
- Privacy: a student's name, and the class code that stands in for it, never reach any prompt
  sent to Claude, in interviews, the mentor or the board debrief.
- Storage: the Supabase path (production) sends the right REST calls; tests otherwise use SQLite.
"""
import json
import re

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from fogline import config, debrief, llm, mentor, store
from fogline.app import app
from helpers import ADMIN_KEY

ADMIN = {"X-Admin-Key": ADMIN_KEY}
BAD_BODIES = [None, "", "not json", "[]", "null", "123", '"text"', "{}", '{"x": 1}',
              json.dumps({"threshold": "NaN", "team": -5, "message": None, "answers": "all"}),
              json.dumps({"first_name": "<script>alert(1)</script>", "last_name": "x" * 5000, "code": "' OR 1=1 --"}),
              json.dumps({"message": "x" * 100_000}), json.dumps({"to": "final"}), json.dumps({"rating": "rely", "why": ["a"]}),
              json.dumps({"threshold": 1e309, "team": 10**12, "fog_service": "fly", "invest": "warp", "measure": 0})]
BAD_IDS = ["0" * 32, "../../etc/passwd", "x" * 300, "%00", "nonexistent", "café"]
BAD_QUERIES = ["", "?threshold=abc&team=x", "?threshold=-1&team=-1", "?threshold=1e309&team=99999", "?i=-1",
               "?i=999999", "?stack=warp&fog_data=-3", "?source=sample&course=%3Cb%3E", "?i=abc"]


def _routes():
    """Every API route, read from the route modules (FastAPI wraps included routers, so app.routes hides them)."""
    from fogline.routes import admin, ai, game, invites
    return sorted((sorted(r.methods)[0], r.path) for m in (game, ai, admin, invites)
                  for r in m.router.routes if isinstance(r, APIRoute))


def _fill(path: str, run_id: str, bad: str) -> list:
    """Concrete URLs for a route: path parameters filled with a real run id and with bad values."""
    params = re.findall(r"{(\w+)}", path)
    if not params:
        return [path]
    out = []
    for value in (run_id, bad):
        url = path
        for p in params:
            url = url.replace("{" + p + "}", value if p == "run_id" else ("marco" if p == "cid" else bad))
        out.append(url)
    return out


@pytest.fixture
def fuzz_client():
    return TestClient(app, raise_server_exceptions=False)


def test_every_route_is_listed():
    assert len(_routes()) >= 34


@pytest.mark.parametrize("method,path", _routes())
def test_no_route_ever_returns_500_on_bad_input(fuzz_client, method, path):
    run_id = fuzz_client.post("/api/runs", json={"first_name": "Fuzz", "last_name": "Tester"}).json()["id"]
    failures = []
    for bad in BAD_IDS:
        for url in _fill(path, run_id, bad):
            for headers in ({}, ADMIN):
                if method == "GET":
                    for q in BAD_QUERIES:
                        r = fuzz_client.get(url + q, headers=headers)
                        if r.status_code >= 500 and r.status_code != 503:
                            failures.append(f"GET {url}{q} -> {r.status_code}")
                else:
                    for body in BAD_BODIES:
                        r = fuzz_client.post(url, content=body if body is not None else b"",
                                             headers={**headers, "Content-Type": "application/json"})
                        if r.status_code >= 500 and r.status_code != 503:
                            failures.append(f"POST {url} {str(body)[:40]} -> {r.status_code}")
    assert not failures, "\n".join(sorted(set(failures))[:20])


def test_html_in_a_name_is_stored_as_text_not_markup(client):
    """The server keeps names verbatim; the browser escapes them (esc() in core.js) before display."""
    rid = client.post("/api/runs", json={"first_name": "Ann", "last_name": "Smith"}).json()["id"]
    assert client.get(f"/api/runs/{rid}").json()["student"] == "Ann Smith"
    r = client.post("/api/runs", json={"first_name": "<img src=x>", "last_name": "Smith"})
    assert r.status_code == 400          # names are letters only, so markup never gets stored


# ----------------------------------------------------------------------------- privacy

NAME, LAST = "Zebulon", "Quixote"


@pytest.fixture
def captured(monkeypatch):
    """Record every payload sent to Claude, answering with a plausible reply for each caller."""
    calls = []

    def fake(system, messages, schema, model, **kw):
        calls.append(json.dumps([system, messages]))
        props = schema.get("properties", {})
        reply = {"reply": "Noted.", "revealed": [], "points_to": [], "wrap_up": False, "send_to": ""}
        if "question" in props or "verdict" in props or "scores" in props:
            reply = {k: ("x" if v.get("type") == "string" else 3 if v.get("type") in ("integer", "number")
                         else [] if v.get("type") == "array" else {} if v.get("type") == "object" else False)
                     for k, v in props.items()}
        return {k: reply.get(k, "x") for k in props} if props else reply
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(llm, "json_call", fake)
    return calls


def test_student_name_never_reaches_the_ai(client, captured):
    rid = client.post("/api/runs", json={"first_name": NAME, "last_name": LAST, "course": "45-884"}).json()["id"]
    client.post(f"/api/runs/{rid}/phase", json={"to": "pre"})
    client.post(f"/api/runs/{rid}/pre", json={"answers": {}})
    client.post(f"/api/runs/{rid}/phase", json={"to": "investigate"})
    client.post(f"/api/runs/{rid}/chat/marco", json={"message": "I'm sizing the team. How many checks can one operator clear?"})
    client.post(f"/api/runs/{rid}/mentor", json={"message": "What should I do next?", "screen": "investigate"})
    run = store.load(rid)
    mentor.context(run, "investigate")
    sent = "\n".join(captured) + debrief.run_facts(run) + mentor.context(run, "investigate")
    assert captured, "the AI was never called"
    assert NAME not in sent and LAST not in sent


def test_class_code_never_reaches_the_ai(client, captured):
    code = client.post("/api/admin/codes", json={"course": "45-884", "count": 1}, headers=ADMIN).json()["codes"][0]["code"]
    rid = client.post("/api/runs", json={"code": code}).json()["id"]
    client.post(f"/api/runs/{rid}/phase", json={"to": "pre"})
    client.post(f"/api/runs/{rid}/pre", json={"answers": {}})
    client.post(f"/api/runs/{rid}/phase", json={"to": "investigate"})
    client.post(f"/api/runs/{rid}/chat/dana", json={"message": "How many checks would cameras send at 95%?"})
    sent = "\n".join(captured) + debrief.run_facts(store.load(rid))
    assert code not in sent and code.split("-")[-1] not in sent


# ----------------------------------------------------------------------------- Supabase storage

class _Resp:
    def __init__(self, data=None):
        self.status_code = 200
        self._data = data if data is not None else []

    def raise_for_status(self):
        return None

    def json(self):
        return self._data


@pytest.fixture
def supabase(monkeypatch):
    """Pretend Supabase is configured and record the REST calls store.py makes."""
    calls = {"post": [], "get": []}
    monkeypatch.setattr(config, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(config, "SUPABASE_KEY", "service-key")

    def post(url, **kw):
        calls["post"].append((url, kw))
        return _Resp([{"id": "abc"}])

    def get(url, **kw):
        calls["get"].append((url, kw))
        if kw["params"].get("id") == "eq.abc":
            return _Resp([{"data": {"id": "abc", "phase": "story"}}])
        if "id" in kw["params"]:
            return _Resp([])
        return _Resp([{"id": "abc", "data": {"id": "abc"}}, {"id": "def", "data": {"id": "def"}}])
    monkeypatch.setattr(store.httpx, "post", post)
    monkeypatch.setattr(store.httpx, "get", get)
    return calls


def test_supabase_save_inserts_with_the_service_key(supabase):
    store.save({"id": "abc", "phase": "story"})
    url, kw = supabase["post"][0]
    assert url == "https://example.supabase.co/rest/v1/fog_runs"
    assert kw["headers"]["Prefer"] == "return=representation"
    assert kw["headers"]["Authorization"] == "Bearer service-key"
    assert kw["json"]["id"] == "abc" and "updated" in kw["json"]["data"]


def test_supabase_load_and_list(supabase):
    assert store.load("abc") == {"id": "abc", "phase": "story", "updated": 0}
    assert store.load("missing") is None
    assert [r["id"] for r in store.all_runs()] == ["abc", "def"]


def test_sqlite_round_trip():
    store.save({"id": "r1", "phase": "story", "nested": {"a": [1, 2]}})
    assert store.load("r1")["nested"] == {"a": [1, 2]}
    assert store.load("nope") is None
    assert any(r["id"] == "r1" for r in store.all_runs())


# ----------------------------------------------------------------------------- bugs found by the clean-code review

def test_results_notes_quote_the_real_numbers():
    """The retrofit note once said 'a quarter of the fleet' (it's 8%) and the labeling note said '$300K' (it's $150K)."""
    from fogline import engine
    from fogline.scenario import QUARTERS, START_STATE
    d = {"threshold": 0.3, "team": 4, "fog_service": "pause", "invest": "fog_data", "measure": "incidents"}
    _, r = engine.step({**START_STATE, "retrofit": True}, d, QUARTERS[0])
    notes = " ".join(r["notes"])
    assert f"About {engine.RETROFIT_DOWNTIME:.0%} of the fleet" in notes
    assert f"${engine.LABEL_COST // 1000}K was not spent" in notes


def test_offline_board_ends_by_stage_not_by_wording():
    """A student answer quoting the verdict instruction must not end the offline debrief early."""
    from fogline import debrief
    assert debrief._offline("followup")["verdict"] == ""
    assert debrief._offline("verdict")["verdict"]


def test_out_of_turns_reply_has_the_usual_shape(client):
    from fogline import characters
    run = {"chats": {"marco": [{"role": "student", "text": "q"}] * characters.MAX_TURNS}, "notebook": []}
    out = characters.chat(run, "marco", "one more?")
    assert out["turns_left"] == 0 and out["revealed_labels"] == [] and out["points_to"] == []


def test_infinity_in_a_body_is_a_422_not_a_crash(client):
    run_id = client.post("/api/runs", json={"first_name": "Tess", "last_name": "Test"}).json()["id"]
    r = client.post(f"/api/runs/{run_id}/quarter", content='{"threshold": Infinity}', headers={"Content-Type": "application/json"})
    assert r.status_code == 422 and r.json()["detail"]
