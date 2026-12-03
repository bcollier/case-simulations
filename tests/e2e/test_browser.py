"""Browser tests: a real Chromium plays the game and opens the instructor screen.

These start the server on a free port (offline: no AI keys, a throwaway SQLite file) and drive
the pages the way a student and an instructor would. Every test fails on any JavaScript error
or console error, and the accessibility checks fail on unlabeled controls or images.

    pip install playwright && playwright install chromium        # once
    python -m pytest -q tests/e2e                                # FOG_E2E_CHANNEL=chrome uses installed Chrome

Skipped automatically when Playwright isn't installed, so the main suite stays fast.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[2]
ADMIN = "e2e-admin-key"


# ----------------------------------------------------------------------------- fixtures

@pytest.fixture(scope="session")
def server(tmp_path_factory):
    """The game server on a free port, offline, with its own database."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**os.environ, "ANTHROPIC_API_KEY": "", "ELEVENLABS_API_KEY": "", "SUPABASE_URL": "",
           "FOG_ADMIN_KEY": ADMIN, "FOG_SQLITE": str(tmp_path_factory.mktemp("db") / "e2e.db")}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(port)], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    for _ in range(60):
        try:
            urllib.request.urlopen(base + "/api/scenario", timeout=1)
            break
        except OSError:
            time.sleep(0.25)
    else:
        proc.kill()
        pytest.fail("server did not start")
    yield base
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="session")
def browser():
    with playwright.sync_playwright() as p:
        channel = os.environ.get("FOG_E2E_CHANNEL")
        b = p.chromium.launch(headless=True, args=["--mute-audio", "--autoplay-policy=no-user-gesture-required"],
                              **({"channel": channel} if channel else {}))
        yield b
        b.close()


@pytest.fixture
def page(browser):
    """A fresh page that records every JavaScript error and console error."""
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(f"pageerror: {e}"))
    pg.on("console", lambda m: m.type == "error" and pg.errors.append(f"console: {m.text}"))
    yield pg
    ctx.close()


def api(base, path, body=None, admin=False, opener=None):
    req = urllib.request.Request(base + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **({"X-Admin-Key": ADMIN} if admin else {})})
    with (opener or urllib.request.build_opener()).open(req, timeout=30) as r:
        return json.loads(r.read())


_used = set()


def fresh_code(base):
    """A class code nobody has used (a used code resumes its game)."""
    for c in api(base, "/api/admin/codes", {"course": "45-884", "count": 1}, admin=True)["codes"]:
        if c["code"] not in _used:
            _used.add(c["code"])
            return c["code"]
    raise AssertionError("out of codes")


def accessibility_problems(pg) -> list:
    """Visible images without alt text, controls without an accessible name, duplicate ids."""
    return pg.evaluate("""() => {
      const visible = (el) => el.offsetParent !== null || getComputedStyle(el).position === 'fixed';
      const named = (el) => (el.getAttribute('aria-label') || el.getAttribute('title') || el.textContent || el.value || '').trim()
        || (el.id && document.querySelector(`label[for="${el.id}"]`)) || el.closest('label') || el.getAttribute('placeholder');
      const out = [];
      document.querySelectorAll('img').forEach((i) => { if (visible(i) && !i.hasAttribute('alt')) out.push('img without alt: ' + i.src); });
      document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea').forEach((el) => {
        if (visible(el) && !named(el) && !el.closest('[aria-hidden=true]')) out.push('unnamed control: ' + el.outerHTML.slice(0, 90)); });
      const ids = {}; document.querySelectorAll('[id]').forEach((el) => { ids[el.id] = (ids[el.id] || 0) + 1; });
      Object.entries(ids).forEach(([k, n]) => { if (n > 1) out.push('duplicate id: ' + k); });
      return out; }""")


def check(pg, where):
    """Fail on errors and accessibility problems on the current screen."""
    assert not pg.errors, f"{where}: {pg.errors}"
    problems = accessibility_problems(pg)
    assert not problems, f"{where}: {problems}"


def hide_guide(pg):
    pg.evaluate("typeof clearCoach === 'function' && clearCoach()")


# ----------------------------------------------------------------------------- the game

def test_a_student_plays_through_q1(server, page):
    pg = page
    pg.goto(server + "/index.html")
    pg.wait_for_selector("#code")
    check(pg, "title screen")
    assert pg.locator("text=invite-only").count() >= 1           # strangers can't sign in by name

    pg.fill("#code", fresh_code(server))
    pg.click("#byCode button[type=submit]")
    pg.wait_for_selector("#go")
    check(pg, "before we start")
    pg.click("#go")

    pg.wait_for_selector("#slide")                                 # Ingrid's intro, with its controls
    for control in ("#back", "#pause", "#next", "#skip"):
        assert pg.locator(control).count() == 1
    check(pg, "intro")
    pg.click("#skip", force=True)

    pg.wait_for_selector("#submit")                                # the warm-up check
    check(pg, "warm-up")
    pg.evaluate("document.querySelectorAll('input[type=radio]').forEach((r, i, all) => { if (!all[i - 1] || all[i - 1].name !== r.name) r.click(); })")
    pg.evaluate("document.querySelectorAll('#main textarea').forEach((t) => { t.value = 'A written answer for the test.'; })")
    pg.click("#submit")

    pg.wait_for_selector("#t")                                     # the practice round
    pg.wait_for_function("typeof COACH !== 'undefined' && COACH")
    pg.evaluate("goStep(1)")
    pg.evaluate("""() => { const s = document.querySelector('#t'), team = Number(document.querySelector('#team').textContent);
        let t = 1; while (t > 0 && practiceNight(PRACTICE.cameras, t, team, PRACTICE.capacityPerOperator).recall < 0.955) t -= 0.005;
        s.value = t; s.dispatchEvent(new Event('input')); }""")
    pg.wait_for_selector(".cheer")                                  # meeting the 95% rule is celebrated
    check(pg, "practice")
    pg.click("#cbSkip")
    pg.wait_for_function("!document.querySelector('#go').disabled")
    pg.click("#go")

    pg.wait_for_selector(".decisions")                              # the investigation
    hide_guide(pg)
    check(pg, "investigation")
    pg.evaluate("localStorage.setItem('fog_mode', 'text'); localStorage.setItem('fog_notes', 'show')")
    pg.click('[data-talk="marco"] >> nth=0')
    pg.wait_for_selector("#dmsg")
    pg.fill("#dmsg", "I'm sizing the team for Q1. How many checks can one operator clear on a fog night?")
    pg.click("#dsend")
    pg.wait_for_function("document.querySelectorAll('#dchat .msg').length >= 3")
    pg.wait_for_selector("#notespane:not([hidden]) [data-fact]")   # the fact landed in the notes beside the chat
    check(pg, "interview")
    pg.evaluate("closeDrawer()")

    for _ in range(20):                                             # the briefing folder: example, then four claims
        if pg.locator("#reveal").count():
            pg.click("#reveal")
        elif pg.locator("#yourturn").count():
            pg.click("#yourturn")
        elif pg.locator("#nextcard").count():
            pg.click("#nextcard")
        elif pg.locator(".rate3 [data-r]").count():
            pg.click('.rate3 [data-r="caution"]')
            pg.fill("#why", "Checked who measured it.")
            pg.click("#rate")
            pg.wait_for_selector("#nextcard")
        else:
            break
    check(pg, "briefing folder")

    pg.locator("#plan [data-p]").nth(2).click()                   # the opening plan: upgrade sensors
    pg.fill("#pwhy", "Radar halves the false alarms.")
    pg.click("#startq")
    if "Click again" in pg.inner_text("#perr"):                     # open leads: the game asks once to confirm
        pg.click("#startq")

    pg.wait_for_selector("#t")                                      # the Q1 decision screen
    pg.wait_for_timeout(800)
    hide_guide(pg)
    check(pg, "decision")
    pg.select_option("#ml", "invest")
    pg.select_option("#ms", "Prediction")
    pg.fill("#note", "Radar should cut false alarms.")
    pg.click('#inv [data-k="radar"]')
    pg.click("#go")
    pg.wait_for_selector("#next")                                   # the quarter's results
    check(pg, "results")
    assert pg.locator("text=Permit check").count() >= 1

    pg.click("#saveBtn")                                            # save and exit, then continue
    pg.wait_for_selector("#exitGame")
    check(pg, "save box")
    pg.click("#copyLink")
    pg.wait_for_function("document.querySelector('#resumeLink').value.includes('#resume=')")
    link = pg.input_value("#resumeLink")
    pg.click("#exitGame")
    pg.wait_for_selector("#byCode")
    pg.goto(link)
    pg.wait_for_selector("#t")                                      # back where the student left off: planning Q2
    assert not pg.errors, pg.errors


def test_request_an_invitation(server, page):
    pg = page
    pg.goto(server + "/request.html")
    check(pg, "request page")
    pg.fill("#email", "ta@example.edu")
    pg.select_option("#role", "instructor")
    pg.locator("#req button[type=submit]").click()
    pg.wait_for_selector("#thanks:not([hidden])")
    assert any(i["email"] == "ta@example.edu" for i in api(server, "/api/admin/invites", admin=True)["invites"])


def test_no_sideways_scrolling_on_a_phone(server, browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    for path in ("/index.html", "/request.html", "/instructor.html"):
        pg.goto(server + path)
        pg.wait_for_timeout(600)
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), f"{path} scrolls sideways"
    ctx.close()


# ----------------------------------------------------------------------------- the instructor screen

def test_instructor_screen(server, page):
    pg = page
    pg.goto(server + "/instructor.html")
    pg.fill("#key", "wrong key")
    pg.evaluate("document.querySelector('#login').requestSubmit()")
    pg.wait_for_function("document.querySelector('#err').textContent.length > 0")
    pg.errors.clear()                                               # the refused request logs a 403, as it should

    pg.fill("#key", ADMIN)
    pg.evaluate("document.querySelector('#login').requestSubmit()")
    pg.wait_for_selector(".an-chapter")
    pg.wait_for_timeout(800)
    assert pg.locator(".an-chapter").count() >= 7                    # every analytics chapter renders
    assert pg.locator(".an-chapter svg").count() >= 15               # with its charts
    assert pg.locator(".sample-band").count() == 1                   # and says it's sample data
    for card in ("#access", "#models", "#prompts", "#invites"):
        assert pg.locator(card).count() == 1, card
    check(pg, "instructor")


def test_instructor_reads_a_transcript(server, page):
    """A student's conversations open from the runs table and read as normal paragraphs."""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    rid = api(server, "/api/runs", {"first_name": "Tess", "last_name": "Transcript"}, admin=True, opener=opener)["id"]
    for to in ("pre",):
        api(server, f"/api/runs/{rid}/phase", {"to": to}, opener=opener)
    api(server, f"/api/runs/{rid}/pre", {"answers": {}}, opener=opener)
    api(server, f"/api/runs/{rid}/phase", {"to": "investigate"}, opener=opener)
    api(server, f"/api/runs/{rid}/chat/marco", {"message": "How many checks can one operator clear on a fog night?"}, opener=opener)
    pg = page
    pg.goto(server + "/instructor.html")
    pg.fill("#key", ADMIN)
    pg.evaluate("document.querySelector('#login').requestSubmit()")
    pg.wait_for_selector(f'[data-run="{rid}"]')
    pg.click(f'[data-run="{rid}"]')
    pg.wait_for_selector("#runbox .bubble")
    narrowest = pg.evaluate("Math.min(...[...document.querySelectorAll('#runbox .msg:not(.me) .bubble')].map((b) => b.getBoundingClientRect().width))")
    assert narrowest > 300, f"a reply is squeezed to {narrowest}px (one word per line)"
    check(pg, "transcript")
