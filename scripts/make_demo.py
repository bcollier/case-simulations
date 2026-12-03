"""Record a demo of the game: drive Chrome through the beginning, middle and end, capture
full-HD frames with Chrome's own screen capture, then cut them together with transitions.

    uv run --no-project --with playwright --with imageio-ffmpeg python scripts/make_demo.py \
        --local http://localhost:8770 --live https://case-simulations.vercel.app --run <live run id> \
        [--clips title,intro,practice,...] [--out ~/Downloads/fog-line-demo.mp4]

The beginning is recorded on a local server (no AI needed). The middle and end are recorded
on the live site with a test run, so the interviews and the board debrief are real AI replies.
FOG_ADMIN_KEY must be set for the local server (to make a class code). A visible cursor and
short captions are drawn into the page; capture pauses while the AI is thinking.
"""
import argparse
import asyncio
import base64
import json
import os
import shutil
import subprocess
import time
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

from playwright.async_api import async_playwright

VIEW = {"width": 1536, "height": 864}   # a laptop-sized page...
SCALE = 1.25                             # ...captured at 1920 x 1080
FPS = 30
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
XFADE = 0.6
# Playback speed per clip, so about 90 seconds of play fit (typing and waiting are sped up most).
SPEED = {"01-title": 1.3, "05-evidence": 1.4, "06-decision": 2.0, "07-debrief": 1.3}   # voiced clips play at 1.0

OVERLAY_JS = r"""
(() => {
  if (document.getElementById('demo-cursor') || !document.body) return;
  const css = document.createElement('style');
  css.textContent = `
    #demo-cursor { position: fixed; left: 0; top: 0; width: 26px; height: 26px; z-index: 2147483647; pointer-events: none;
      transform: translate(-3px, -2px); transition: left .55s cubic-bezier(.3,.7,.3,1), top .55s cubic-bezier(.3,.7,.3,1);
      filter: drop-shadow(0 2px 3px rgba(0,0,0,.45)); }
    .demo-ripple { position: fixed; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%; z-index: 2147483646; pointer-events: none;
      border: 3px solid #C41230; animation: demoRipple .55s ease-out forwards; }
    @keyframes demoRipple { to { transform: scale(3.4); opacity: 0; } }
    #demo-cap { position: fixed; right: 40px; top: 92px; z-index: 2147483645; pointer-events: none; max-width: 620px;
      background: rgba(10,10,10,.86); color: #fff; border-left: 6px solid #C41230; border-radius: 6px; padding: 14px 20px 15px;
      font-family: 'Source Serif 4', Georgia, serif; box-shadow: 0 18px 40px -16px rgba(0,0,0,.6);
      opacity: 0; transform: translateY(-12px); transition: opacity .45s ease, transform .45s ease; }
    #demo-cap.on { opacity: 1; transform: none; }
    #demo-cap .k { font: 700 12px 'Open Sans', sans-serif; letter-spacing: .04em; color: #ff9aa9; margin-bottom: 4px; }
    #demo-cap .t { font-size: 24px; font-weight: 700; line-height: 1.2; }`;
  document.documentElement.appendChild(css);
  const c = document.createElement('div');
  c.id = 'demo-cursor';
  c.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M4 2l15 11-6.5 1.2L16 21l-3 1.4-3.4-6.8L4 20z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  c.style.left = (innerWidth * 0.62) + 'px'; c.style.top = (innerHeight * 0.55) + 'px';
  document.documentElement.appendChild(c);
  const cap = document.createElement('div'); cap.id = 'demo-cap';
  document.documentElement.appendChild(cap);
  window.demoMove = (x, y) => { c.style.left = x + 'px'; c.style.top = y + 'px'; };
  window.demoJump = (x, y) => { c.style.transition = 'none'; window.demoMove(x, y); c.offsetWidth; c.style.transition = ''; };
  window.demoRipple = (x, y) => { const r = document.createElement('div'); r.className = 'demo-ripple';
    r.style.left = x + 'px'; r.style.top = y + 'px'; document.documentElement.appendChild(r); setTimeout(() => r.remove(), 700); };
  window.demoCaption = (k, t) => { if (!t) { cap.classList.remove('on'); return; }
    cap.innerHTML = '<div class="k">' + k + '</div><div class="t">' + t + '</div>'; requestAnimationFrame(() => cap.classList.add('on')); };
})();
"""


# ----------------------------------------------------------------------------- recording

class Recorder:
    """Collects screencast frames for one clip at a time; can pause while the AI thinks."""

    def __init__(self, page, cdp, root: Path):
        self.page, self.cdp, self.root = page, cdp, root
        self.frames, self.dir, self.paused_at, self.offset, self.started = [], None, None, 0.0, 0.0
        self.events = []   # (clip time, audio file) for the soundtrack
        cdp.on("Page.screencastFrame", lambda p: asyncio.ensure_future(self._frame(p)))

    async def _frame(self, p):
        try:
            await self.cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
        except Exception:
            return
        if self.dir is None or self.paused_at is not None:
            return
        t = time.time() - self.offset
        path = self.dir / f"{len(self.frames):05d}.jpg"
        path.write_bytes(base64.b64decode(p["data"]))
        self.frames.append((t, path))

    async def start(self, name: str):
        self.dir = self.root / name
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True)
        self.frames, self.offset, self.paused_at, self.started, self.events = [], 0.0, None, time.time(), []
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        await self.nudge()

    async def nudge(self):
        """Screencast only sends frames when the page repaints; nudging the demo cursor by a pixel forces one."""
        await self.page.evaluate("""(() => { const c = document.getElementById('demo-cursor'); if (!c) return;
            c.style.transition = 'none'; c.style.left = (parseFloat(c.style.left || 0) + (c.dataset.n = c.dataset.n === '1' ? '' : '1') ? 1 : -1) + 'px';
            c.offsetWidth; c.style.transition = ''; })()""")

    def mark(self, audio: str):
        """Note that `audio` starts playing now (in clip time), for the soundtrack."""
        now = self.paused_at if self.paused_at is not None else time.time()
        self.events.append((now - self.offset - self.started, audio))

    def pause(self):
        self.paused_at = time.time()

    async def resume(self):
        if self.paused_at is not None:
            self.offset += time.time() - self.paused_at
            self.paused_at = None
            await self.nudge()

    async def stop(self) -> dict:
        end = time.time() - self.offset
        await self.cdp.send("Page.stopScreencast")
        clip = {"name": self.dir.name, "frames": [(t - self.started, str(p)) for t, p in self.frames], "end": end - self.started,
                "events": self.events}
        (self.dir / "clip.json").write_text(json.dumps(clip))
        self.dir = None
        return clip


class Demo:
    """Cursor, captions and pacing helpers on top of a Playwright page."""

    def __init__(self, page, rec: Recorder):
        self.page, self.rec = page, rec

    async def ensure(self):
        """Draw the cursor and caption layer (again after each page load)."""
        await self.page.evaluate(OVERLAY_JS)

    async def wait(self, s: float):
        await asyncio.sleep(s)

    async def caption(self, kicker: str, text: str = ""):
        await self.ensure()
        await self.page.evaluate("([k, t]) => window.demoCaption && window.demoCaption(k, t)", [kicker, text])

    async def point(self, selector: str, dx: float = 0.5, dy: float = 0.5):
        await self.ensure()
        el = self.page.locator(selector).first
        await el.scroll_into_view_if_needed()
        box = await el.bounding_box()
        x, y = box["x"] + box["width"] * dx, box["y"] + box["height"] * dy
        await self.page.evaluate("([x, y]) => window.demoMove(x, y)", [x, y])
        await asyncio.sleep(0.6)
        return x, y

    async def click(self, selector: str, pause: float = 0.35):
        x, y = await self.point(selector)
        await self.page.evaluate("([x, y]) => window.demoRipple(x, y)", [x, y])
        await self.page.locator(selector).first.click()
        await asyncio.sleep(pause)

    async def type(self, selector: str, text: str, delay: int = 38):
        await self.click(selector, 0.15)
        await self.page.locator(selector).first.press_sequentially(text, delay=delay)

    async def slide(self, selector: str, to: float, seconds: float = 1.4, start: float = None):
        """Drag a range input to `to` (0-1), moving the cursor with the thumb."""
        await self.ensure()
        el = self.page.locator(selector).first
        await el.scroll_into_view_if_needed()
        box = await el.bounding_box()
        lo, hi = float(await el.get_attribute("min") or 0), float(await el.get_attribute("max") or 1)
        val = float(await el.input_value()) if start is None else start
        xof = lambda v: box["x"] + 10 + (box["width"] - 20) * (v - lo) / (hi - lo)
        y = box["y"] + box["height"] / 2
        await self.page.evaluate("([x, y]) => window.demoMove(x, y)", [xof(val), y])
        await asyncio.sleep(0.6)
        await self.page.mouse.move(xof(val), y)
        await self.page.mouse.down()
        steps = int(seconds * 30)
        for i in range(1, steps + 1):
            v = val + (to - val) * (1 - (1 - i / steps) ** 2)
            await self.page.mouse.move(xof(v), y)
            await self.page.evaluate("([x, y]) => { const c = document.getElementById('demo-cursor'); c.style.transition = 'none'; window.demoMove(x, y); }", [xof(v), y])
            await asyncio.sleep(1 / 30)
        await self.page.mouse.up()
        await self.page.evaluate("document.getElementById('demo-cursor').style.transition = ''")

    async def scroll_to(self, selector: str, block: str = "start", offset: int = -90):
        await self.page.evaluate("""([s, b, o]) => { const el = document.querySelector(s); if (!el) return;
            const y = el.getBoundingClientRect().top + scrollY + o; window.scrollTo({ top: b === 'start' ? y : y - innerHeight / 3, behavior: 'smooth' }); }""",
                                 [selector, block, offset])
        await asyncio.sleep(0.9)

    async def scroll_by(self, dy: int, wait: float = 0.9):
        await self.page.evaluate("dy => window.scrollBy({ top: dy, behavior: 'smooth' })", dy)
        await asyncio.sleep(wait)

    async def think(self, until_js: str, timeout: float = 90):
        """Pause capture until the AI's answer is on screen (cut out the wait)."""
        self.rec.pause()
        await self.page.wait_for_function(until_js, timeout=timeout * 1000)
        await asyncio.sleep(0.3)
        await self.rec.resume()


HOOK_JINGLE = """(() => { if (window.__jingleHook) return; window.__jingles = 0; const play = window.playJingle;
  window.playJingle = function () { window.__jingles++; return play.apply(this, arguments); }; window.__jingleHook = true; })()"""


async def watch(d: "Demo", expr: str, stop: asyncio.Event):
    """Poll a page expression that names the audio now playing; mark each change for the soundtrack.
    The expression returns an audio file stem (e.g. 'intro-0'), 'jingle:<n>', or '' for silence."""
    last = None
    while not stop.is_set():
        try:
            now = await d.page.evaluate(expr)
        except Exception:
            now = last
        if now != last:
            for item in (now or "").split("|"):
                first_jingle_reading = last is None and item.startswith("jingle:")
                if item and item not in (last or "").split("|") and not first_jingle_reading:
                    d.rec.mark(item.split(":")[0])
            last = now
        await asyncio.sleep(0.08)


def api(base: str, path: str, body=None, admin: str = "") -> dict:
    req = urllib.request.Request(base + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "X-Admin-Key": admin})
    with OPENER.open(req, timeout=180) as r:
        return json.loads(r.read())


# ----------------------------------------------------------------------------- the clips

async def clip_title(d: Demo, a):
    """The title screen; a student enters their class code."""
    codes = api(a.local, "/api/admin/codes", {"course": "45-884", "count": 99}, a.admin)["codes"]
    code = codes[int(time.time()) % len(codes)]["code"]   # a fresh code (a used one would resume its game)
    await d.page.goto(f"{a.local}/index.html")
    await d.page.evaluate("localStorage.clear(); localStorage.setItem('fog_mode', 'text')")
    await d.page.reload()
    await d.page.wait_for_selector("#code")
    await d.ensure()
    await d.page.evaluate("window.demoJump(innerWidth * .7, innerHeight * .62)")
    await d.rec.start("01-title")
    await d.wait(1.6)
    await d.type("#code", code, delay=55)
    await d.wait(0.9)
    await d.click("#byCode button[type=submit]")
    await d.page.wait_for_selector("#go", timeout=15000)   # the sound check
    await d.wait(1.4)
    await d.click("#go")
    await d.wait(0.6)
    return await d.rec.stop()


async def clip_intro(d: Demo, a):
    """Ingrid's narrated introduction: her first scene in full, with captions and her recorded voice."""
    await d.page.wait_for_selector("#slide", timeout=20000)
    await d.page.wait_for_timeout(600)
    if await d.page.locator("#tap:visible").count():
        await d.page.click("#tapbtn")
    stop = asyncio.Event()
    await d.page.click("#chips li:nth-child(1) button", force=True)   # restart scene 1 so the voice lines up
    await d.rec.start("02-intro")
    d.rec.mark("intro-0")
    await d.caption("The beginning", "Your new boss explains the job")
    await d.wait(3.2)
    await d.caption("")
    await d.page.wait_for_function("document.querySelector('#chips li:nth-child(2)').className === 'now'", timeout=30000)
    await d.wait(0.4)
    clip = await d.rec.stop()
    await d.page.click("#skip")
    return clip


async def clip_practice(d: Demo, a):
    """The practice round: Sam explains the city's rule (in his voice); the student meets it, then staffs for it.
    Each celebration plays the jingle. Capture pauses while Sam explains the step in between."""
    if await d.page.locator("#submit").count():          # the warm-up questions: answer them off camera
        run = await d.page.evaluate("V.id")
        response = await d.page.request.post(f"{a.local}/api/runs/{run}/pre", data={"answers": {}})
        if not response.ok:
            raise RuntimeError("Could not submit the demo warm-up.")
        await d.page.evaluate("(async () => { V = await api('/api/runs/' + V.id); route(); })()")
    await d.page.wait_for_selector("#t", timeout=20000)
    await d.page.wait_for_function("typeof COACH !== 'undefined' && COACH && COACH.i === 0", timeout=20000)
    await d.page.evaluate(HOOK_JINGLE)
    await d.page.evaluate("goStep(1)")
    await d.page.evaluate("window.scrollTo(0, 0)")
    await d.rec.start("03-practice")
    stop = asyncio.Event()
    watcher = asyncio.ensure_future(watch(d, """(COACH ? 'tour-practice-' + COACH.steps[COACH.i].id : '') + '|jingle:' + window.__jingles""", stop))
    await d.caption("Practice round", "Sam, your mentor, walks you through one foggy night")
    await d.wait(3.0)
    await d.caption("")
    await d.wait(3.6)
    t95 = await d.page.evaluate("""(() => { const team = Number(document.querySelector('#team').textContent);
        let t = 1; while (t > 0 && practiceNight(PRACTICE.cameras, t, team, PRACTICE.capacityPerOperator).recall < 0.955) t -= 0.005; return t; })()""")
    await d.slide("#t", t95, seconds=2.0)
    await d.wait(3.2)                                      # celebration
    d.rec.pause()
    await d.page.evaluate("goStep(3)")
    await d.wait(0.6)
    await d.rec.resume()
    await d.wait(6.5)                                      # Sam: "One fix is more operators..."
    need = await d.page.evaluate("""(() => { let n = Number(document.querySelector('#team').textContent);
        const t = Number(document.querySelector('#t').value);
        let k = 0; while (practiceNight(PRACTICE.cameras, t, n + k, PRACTICE.capacityPerOperator).stalls > 10 && k < 12) k++; return k; })()""")
    for _ in range(need):
        await d.click("#plus", 0.3)
    await d.wait(3.0)                                      # celebration
    stop.set()
    await watcher
    return await d.rec.stop()


async def clip_interview(d: Demo, a):
    """The investigation: mission, then a real interview with Yuki while the notes sit beside the chat."""
    await d.page.goto(f"{a.live}/index.html?run={a.run}")
    await d.page.evaluate("localStorage.setItem('fog_mode', 'text'); localStorage.setItem('fog_notes', 'show')")
    await d.page.reload()
    await d.page.wait_for_selector(".decisions", timeout=30000)
    await d.page.evaluate("clearCoach && clearCoach()")
    await d.rec.start("04-interview")
    await d.caption("The middle", "Interview the people who hold the numbers")
    await d.wait(2.2)
    await d.scroll_to("#leads", offset=-120)
    await d.wait(0.8)
    await d.caption("")
    await d.click('[data-talk="yuki"]')
    await d.page.wait_for_selector("#dmsg", timeout=30000)
    await d.wait(1.6)
    await d.type("#dmsg", "I'm deciding whether to retrofit radar before Q1. What would it cost for our 140 cars?", delay=24)
    await d.click("#dsend")
    await d.think("!document.querySelector('#typing') && document.querySelectorAll('#dchat .msg').length >= 3")
    await d.wait(3.6)
    await d.caption("Notes beside the chat", "What you learn lands in What I know")
    await d.wait(3.0)
    clip = await d.rec.stop()
    await d.page.evaluate("closeDrawer()")
    return clip


async def clip_evidence(d: Demo, a):
    """Judging a claim in the briefing folder (the first three are rated off camera)."""
    cards = api(a.live, "/api/scenario")["evidence"]
    for c in cards[:-1]:
        api(a.live, f"/api/runs/{a.run}/evidence/{c['id']}", {"rating": "caution", "why": "demo"})
    await d.page.goto(f"{a.live}/index.html?run={a.run}")
    await d.page.wait_for_selector(".rate3", timeout=30000)
    await d.page.evaluate("clearCoach && clearCoach()")
    await d.scroll_to("#folder", offset=-110)
    await d.rec.start("05-evidence")
    await d.caption("Check the claims", "Who measured it? What does it count? Under what conditions?")
    await d.wait(3.2)
    await d.caption("")
    await d.click('.rate3 [data-r="set_aside"]')
    await d.type("#why", "Counts reported crashes, not near-misses in fog.", delay=26)
    await d.click("#rate")
    await d.page.wait_for_selector("#nextcard", timeout=30000)
    await d.wait(3.4)
    await d.click("#nextcard")
    await d.wait(0.8)
    return await d.rec.stop()


async def clip_decision(d: Demo, a):
    """Planning Q1: how cautious the cars are, staffing, the sensor suite, then the results."""
    if api(a.live, f"/api/runs/{a.run}")["phase"] == "investigate":
        options = api(a.live, "/api/scenario")["opening_plan"]["options"]
        api(a.live, f"/api/runs/{a.run}/plan", {"choice": list(options)[2], "why": "Radar halves the false alarms."})
    await d.page.goto(f"{a.live}/index.html?run={a.run}")
    await d.page.wait_for_selector("#t", timeout=30000)
    await d.wait(2.0)
    await d.page.evaluate("clearCoach && clearCoach()")
    await d.scroll_to("#dThreshold", offset=-110)
    await d.rec.start("06-decision")
    await d.caption("Q1 decisions", "Set how cautious the cars are, then staff for it")
    await d.slide("#t", 0.21, seconds=1.8)
    await d.wait(1.4)
    await d.caption("")
    for _ in range(4):
        await d.click("#plus", 0.25)
    await d.wait(1.0)
    await d.scroll_to("#inv", offset=-140)
    await d.click('#inv [data-k="radar"]')
    await d.wait(1.0)
    await d.click('#meas [data-k="replay"]')
    await d.wait(0.6)
    await d.scroll_to("#dNote", offset=-120)
    await d.point("#ml")
    await d.page.select_option("#ml", "invest")
    await d.wait(0.5)
    await d.point("#ms")
    await d.page.select_option("#ms", "Prediction")
    await d.wait(0.4)
    await d.type("#note", "Radar should cut false alarms enough for four operators to keep up at 95%.", delay=18)
    await d.wait(0.4)
    await d.scroll_to("#go", block="center")
    await d.click("#go")
    await d.think("!!document.querySelector('#next')", timeout=60)
    await d.page.evaluate("window.scrollTo(0, 0)")
    await d.caption("Quarter results", "What happened on nine fog nights")
    await d.wait(3.0)
    await d.scroll_by(420, 1.4)
    await d.wait(1.6)
    return await d.rec.stop()


async def clip_debrief(d: Demo, a):
    """Q2-Q4 played off camera; then the city's audit and the board debrief (real AI)."""
    plan = [(0.39, 4, "none"), (0.39, 6, "none"), (0.39, 4, "none")]
    for thr, team, inv in plan:
        if api(a.live, f"/api/runs/{a.run}")["phase"] != "quarter":
            break
        api(a.live, f"/api/runs/{a.run}/quarter", {"threshold": thr, "team": team, "fog_service": "operate", "invest": inv,
                                                     "measure": "replay", "main_lever": "threshold", "main_stage": "Judgment",
                                                     "note": "Held 95% with replay review; radar let us run a smaller team."})
    await d.page.goto(f"{a.live}/index.html?run={a.run}")
    await d.page.wait_for_selector("#next, #turns", timeout=30000)
    if await d.page.locator("#next").count():
        await d.page.click("#next")
    await d.page.wait_for_selector("#turns", timeout=30000)
    await d.page.wait_for_function("document.querySelectorAll('#turns .msg').length >= 1", timeout=120000)
    await d.page.evaluate("window.scrollTo(0, 0)")
    await d.rec.start("07-debrief")
    await d.caption("The end", "The city audits the year, then the board asks you to defend it")
    await d.wait(3.6)
    await d.caption("")
    before = await d.page.evaluate("document.querySelectorAll('#turns .msg').length")
    await d.type("#ans", "We kept recall at or above 95% every quarter and measured it with replay review, "
                          "not incident counts. Radar cut false alarms, so a team of four could keep up.", delay=14)
    await d.click("#send")
    await d.think(f"document.querySelectorAll('#turns .msg').length >= {before + 2} && !document.querySelector('#turns .typing')", timeout=150)
    await d.page.evaluate("document.querySelector('#turns').scrollTop = 1e6")
    await d.wait(5.5)
    return await d.rec.stop()


async def clip_reply(d: Demo, a):
    """The board's live reply to the student's answer, shown from the saved debrief."""
    await d.page.goto(f"{a.live}/index.html?run={a.run}")
    await d.page.wait_for_selector(".cert", timeout=30000)
    await d.page.evaluate("debriefView()")
    await d.page.wait_for_selector("#turns .msg", timeout=30000)
    await d.page.evaluate("""(() => { const t = document.querySelector('#turns'); const me = [...t.querySelectorAll('.msg.me')][0];
        t.scrollTop = me ? me.offsetTop - 20 : 1e6; window.scrollTo(0, 0); })()""")
    await d.ensure()
    await d.page.evaluate("window.demoJump(innerWidth * .55, innerHeight * .7)")
    await d.rec.start("07b-reply")
    await d.caption("The board pushes back", "Real AI follow-ups, grounded in this student's numbers")
    await d.wait(1.0)
    await d.page.evaluate("document.querySelector('#turns').scrollBy({ top: 260, behavior: 'smooth' })")
    await d.wait(5.5)
    return await d.rec.stop()


async def clip_final(d: Demo, a):
    """The completion certificate."""
    for _ in range(4):   # finish the debrief and the last check off camera
        v = api(a.live, f"/api/runs/{a.run}")
        if v["phase"] != "debrief":
            break
        api(a.live, f"/api/runs/{a.run}/debrief", {"answer": "Replay review showed the true rate; incident logs would have hidden the misses."})
    if api(a.live, f"/api/runs/{a.run}")["phase"] == "post":
        api(a.live, f"/api/runs/{a.run}/post", {"answers": {"q6": "Yes, with conditions."}})
    await d.page.goto(f"{a.live}/index.html?run={a.run}")
    await d.page.wait_for_selector(".cert", timeout=30000)
    await d.page.evaluate("""document.querySelectorAll('.cert-top div').forEach((el) => {   // a test run's placeholder name
        if (el.children.length === 0 && / minutes$/.test(el.textContent)) el.textContent = 'Demo Student · 45-884 · ' + el.textContent.split(' · ').pop(); })""")
    await d.rec.start("08-final")
    await d.caption("Results", "A certificate students upload to Canvas")
    await d.wait(2.6)
    await d.scroll_by(380, 1.6)
    await d.wait(2.4)
    return await d.rec.stop()


# ----------------------------------------------------------------------------- opening slides

SLIDE_HEAD = """<html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600;8..60,700&display=swap">
<style>
  * { box-sizing: border-box; }
  body { margin: 0; width: 1536px; height: 864px; overflow: hidden; font-family: 'Open Sans', sans-serif; color: #fff;
    background: radial-gradient(120% 90% at 80% 0%, #2b2b2b 0%, #0d0d0d 55%, #050505 100%); }
  .wrap { position: absolute; inset: 0; padding: 56px 80px; display: flex; flex-direction: column; justify-content: center; }
  .rule { width: 84px; height: 6px; background: #C41230; margin-bottom: 22px; }
  .kick { font-weight: 700; color: #ff8a9b; font-size: 18px; margin-bottom: 8px; }
  h1 { font-family: 'Source Serif 4', serif; font-size: 52px; line-height: 1.1; margin: 0 0 34px; letter-spacing: -.5px; }
  .up { opacity: 0; transform: translateY(18px); animation: up .7s cubic-bezier(.2,.7,.2,1) forwards; }
  @keyframes up { to { opacity: 1; transform: none; } }
</style></head><body>"""

OBJECTIVES = [
    ("Metric trade-off", "Choose", "a threshold that meets a required recall at the lowest false-alarm workload, and explain precision and recall."),
    ("Strategic framework", "Apply", "the Prediction Machines framework to separate what the model predicts from the judgment the company owns."),
    ("Move the curve, or move along it", "Decide", "when to pay to improve the model instead of retuning the threshold."),
    ("Honest evaluation", "Evaluate", "a safety metric by checking what its numerator and denominator count, and design monitoring for drift."),
    ("Recommend and defend", "Defend", "an AI deployment decision to executives, naming who bears the cost of each error."),
]


def slide_objectives() -> str:
    cards = "".join(f"""<div class="obj up" style="animation-delay:{0.5 + 0.35 * i:.2f}s"><div class="n">{i + 1}</div>
        <div class="lab">{lab}</div><p><b>{verb}</b> {text}</p></div>""" for i, (lab, verb, text) in enumerate(OBJECTIVES))
    return SLIDE_HEAD + f"""<style>
      .grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 18px; }}
      .obj {{ background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12); border-top: 5px solid #C41230; border-radius: 14px; padding: 22px 20px 24px; min-height: 360px; }}
      .n {{ width: 46px; height: 46px; border-radius: 50%; background: #C41230; display: grid; place-items: center; font: 800 22px 'Open Sans'; margin-bottom: 18px; }}
      .lab {{ font-family: 'Source Serif 4', serif; font-size: 25px; font-weight: 700; line-height: 1.2; margin-bottom: 14px; }}
      .obj p {{ font-size: 18px; line-height: 1.5; color: #d9d9d9; margin: 0; }}
      .obj b {{ color: #ff8a9b; }}
      .foot {{ margin-top: 30px; color: #9b9b9b; font-size: 17px; }}
    </style><div class="wrap"><div class="rule up"></div><div class="kick up" style="animation-delay:.1s">Learning objectives</div>
      <h1 class="up" style="animation-delay:.2s">By the end of the game, students will be able to…</h1>
      <div class="grid">{cards}</div>
      <div class="foot up" style="animation-delay:2.6s">Measured with a pre/post check, in-game decisions, and an AI board debrief.</div></div></body></html>"""


def slide_framework() -> str:
    stages = [("Data", "Sensors and labeled fog footage", "Upgrade the sensor suite", "#1f7a6b"),
              ("Prediction", "Is that shape a person? A confidence score", "Gets sharper with better sensors and data", "#2f5f9e"),
              ("Judgment", "How sure must the car be before it asks?", "How cautious the cars are", "#C41230"),
              ("Action", "Slow down and ask a remote operator", "Staff the remote-assist team", "#8a5a00"),
              ("Outcome", "Misses, false alarms, cash, rider trust", "Replay review or incident reports", "#5b5b5b")]
    boxes = "".join(f"""<div class="st up" style="animation-delay:{0.6 + 0.45 * i:.2f}s"><div class="bar" style="background:{c}"></div>
        <div class="nm">{n}</div><div class="ds">{d}</div><div class="lv"><span>{'What changes it' if n == 'Prediction' else 'Your lever'}</span>{l}</div></div>
        {'<div class="arr up" style="animation-delay:%.2fs">→</div>' % (0.8 + 0.45 * i) if i < 4 else ''}""" for i, (n, d, l, c) in enumerate(stages))
    return SLIDE_HEAD + f"""<style>
      .row {{ display: flex; align-items: stretch; gap: 10px; margin-top: 18px; }}
      .st {{ flex: 1; background: #fff; color: #111; border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; }}
      .bar {{ height: 8px; }}
      .nm {{ font-family: 'Source Serif 4', serif; font-weight: 700; font-size: 30px; padding: 18px 18px 6px; }}
      .ds {{ padding: 0 18px; font-size: 18px; line-height: 1.45; color: #444; flex: 1; }}
      .lv {{ margin: 16px 12px 14px; background: #f3f1ee; border-radius: 10px; padding: 10px 12px; font-weight: 700; font-size: 16px; line-height: 1.35; }}
      .lv span {{ display: block; font-weight: 600; font-size: 13px; color: #C41230; margin-bottom: 2px; }}
      .arr {{ align-self: center; font-size: 34px; color: #C41230; font-weight: 800; }}
      .loop {{ margin-top: 26px; font-size: 20px; color: #cfcfcf; }}
      .loop b {{ color: #fff; }}
    </style><div class="wrap"><div class="rule up"></div><div class="kick up" style="animation-delay:.1s">The framework students apply</div>
      <h1 class="up" style="animation-delay:.2s">Every decision touches one part of the AI system</h1>
      <div class="row">{boxes}</div>
      <div class="loop up" style="animation-delay:3.2s">Prediction Machines (Agrawal, Gans and Goldfarb): <b>the model predicts; the company owns the judgment.</b></div></div></body></html>"""


def slide_curves() -> str:
    """Checks per fog night against the share of people double-checked, for each sensor suite (from the game's engine)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from fogline import engine
    W, H, L, R, T, B = 1000, 520, 90, 40, 30, 70
    x0, x1, y1 = 0.80, 1.0, 9000
    X = lambda r: L + (r - x0) / (x1 - x0) * (W - L - R)
    Y = lambda f: T + (1 - f / y1) * (H - T - B)
    series = [("vision", "Cameras only", "#C41230"), ("hybrid", "Cameras + radar", "#2f5f9e"), ("fusion", "Cameras + lidar", "#1f7a6b")]
    paths, labels, dots = [], [], []
    for i, (stack, name, color) in enumerate(series):
        pts = []
        for k in range(400):
            t = k / 399
            op = engine.operating_point(stack, t)
            flags = 800 * (op["recall"] + engine.LOOKALIKES_PER_HAZARD * op["fpr"])
            if x0 <= op["recall"] <= x1 and flags <= y1:
                pts.append((X(op["recall"]), Y(flags)))
        pts.sort()
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        paths.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="5" stroke-linecap="round" class="draw" style="animation-delay:{0.8 + 0.5 * i:.1f}s"/>')
        op = engine.operating_point(stack, engine.threshold_for_recall(stack, 0))
        f95 = 800 * (op["recall"] + engine.LOOKALIKES_PER_HAZARD * op["fpr"])
        dots.append(f'<g class="pop" style="animation-delay:{2.4 + 0.3 * i:.1f}s"><circle cx="{X(0.95):.1f}" cy="{Y(f95):.1f}" r="9" fill="{color}" stroke="#fff" stroke-width="3"/>'
                    f'<text x="{X(0.95) - 16:.1f}" y="{Y(f95) + 6:.1f}" text-anchor="end" fill="#fff" font-size="20" font-weight="700">{name}: {f95:,.0f}</text></g>')
    grid = "".join(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="rgba(255,255,255,.1)"/><text x="{L - 12}" y="{Y(v) + 6:.1f}" text-anchor="end" fill="#9b9b9b" font-size="16">{v:,}</text>'
                   for v in range(0, y1 + 1, 2000))
    xt = "".join(f'<text x="{X(v):.1f}" y="{H - B + 28}" text-anchor="middle" fill="#9b9b9b" font-size="16">{round(v * 100)}%</text>' for v in (0.80, 0.85, 0.90, 0.95, 1.0))
    cap = 2400
    svg = f"""<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">{grid}{xt}
      <line x1="{X(0.95):.1f}" x2="{X(0.95):.1f}" y1="{T}" y2="{H - B}" stroke="#fff" stroke-dasharray="6 6" stroke-width="2"/>
      <text x="{X(0.95) + 10:.1f}" y="{T + 18}" fill="#fff" font-size="17" font-weight="700">City rule: 95%</text>
      <line x1="{L}" x2="{W - R}" y1="{Y(cap):.1f}" y2="{Y(cap):.1f}" stroke="#e0b04a" stroke-width="2" class="pop" style="animation-delay:3.4s"/>
      <text x="{L + 12}" y="{Y(cap) - 10:.1f}" fill="#e0b04a" font-size="17" font-weight="700" class="pop" style="animation-delay:3.4s">What 4 operators can clear: 2,400</text>
      {''.join(paths)}{''.join(dots)}
      <text x="{(L + W - R) / 2}" y="{H - 8}" text-anchor="middle" fill="#cfcfcf" font-size="17">Share of real people the cars double-check (recall)</text>
      <text transform="translate(22,{(T + H - B) / 2}) rotate(-90)" text-anchor="middle" fill="#cfcfcf" font-size="17">Checks per fog night</text></svg>"""
    return SLIDE_HEAD + f"""<style>
      .draw {{ stroke-dasharray: 2600; stroke-dashoffset: 2600; animation: draw 1.6s ease forwards; }}
      @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
      .pop {{ opacity: 0; animation: up .5s ease forwards; }}
      .side {{ position: absolute; right: 80px; top: 250px; width: 330px; font-size: 21px; line-height: 1.5; color: #d9d9d9; }}
      .side b {{ color: #fff; }}
      .side p {{ margin: 0 0 22px; }}
    </style><div class="wrap"><div class="rule up"></div><div class="kick up" style="animation-delay:.1s">The core trade-off</div>
      <h1 class="up" style="animation-delay:.2s">Move along the curve, or pay to move the curve</h1>
      <div class="up" style="animation-delay:.4s">{svg}</div>
      <div class="side"><p class="up" style="animation-delay:3.8s"><b>The slider</b> moves you along a curve: more caution means more checks.</p>
        <p class="up" style="animation-delay:4.4s"><b>Better sensors</b> move the whole curve: the same 95% with far fewer false alarms.</p></div></div></body></html>"""


SLIDES = {"slide-objectives": (slide_objectives, 8.0), "slide-framework": (slide_framework, 7.0), "slide-curves": (slide_curves, 8.0)}


async def record_slides(page, rec: Recorder):
    for name, (make, seconds) in SLIDES.items():
        await page.set_content(make(), wait_until="networkidle")
        await page.evaluate("document.fonts.ready")
        await page.evaluate("document.querySelectorAll('.up,.draw,.pop').forEach(e => { e.style.animationPlayState = 'paused'; })")
        await rec.start(name)
        await page.evaluate("document.querySelectorAll('.up,.draw,.pop').forEach(e => { e.style.animationPlayState = 'running'; })")
        await asyncio.sleep(seconds)
        await rec.stop()


CLIPS = {"slides": None, "title": clip_title, "intro": clip_intro, "practice": clip_practice, "interview": clip_interview,
         "evidence": clip_evidence, "decision": clip_decision, "debrief": clip_debrief, "reply": clip_reply, "final": clip_final}
LOCAL_CLIPS = {"slides", "title", "intro", "practice"}


async def browser_sign_in(page, base, code):
    """Give this browser context its own session for the named test run."""
    response = await page.request.post(f"{base}/api/runs", data={"code": code})
    if not response.ok:
        raise RuntimeError("The demo class code could not sign in.")
    return (await response.json())["id"]


async def record(a):
    root = Path(a.frames).resolve()
    root.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required", "--mute-audio",
                                                                                 "--hide-scrollbars"])
        ctx = await browser.new_context(viewport=VIEW, device_scale_factor=SCALE, bypass_csp=True)
        page = await ctx.new_page()
        clips = a.clips.split(",")
        if any(name not in LOCAL_CLIPS for name in clips):
            if not a.code:
                raise RuntimeError("Set FOG_DEMO_CLASS_CODE for recordings that use the live test run.")
            run_id = api(a.live, "/api/runs", {"code": a.code})["id"]
            if a.run and run_id != a.run:
                raise RuntimeError("The demo class code does not belong to the requested run.")
            a.run = run_id
            await browser_sign_in(page, a.live, a.code)
        cdp = await ctx.new_cdp_session(page)
        demo = Demo(page, Recorder(page, cdp, root))
        for name in clips:
            print("recording", name, flush=True)
            if name == "slides":
                await record_slides(page, demo.rec)
                continue
            try:
                clip = await CLIPS[name](demo, a)
            except Exception:
                await page.screenshot(path=str(root / f"failed-{name}.png"))
                raise
            print(f"  {len(clip['frames'])} frames, {clip['end']:.1f}s", flush=True)
            await page.screenshot(path=str(root / f"after-{name}.png"))
        await browser.close()


# ----------------------------------------------------------------------------- editing

def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def clip_to_mp4(clip_dir: Path) -> tuple:
    """Frames with timestamps -> a constant 30 fps 1920x1080 clip, played at the clip's speed. Returns (path, seconds).

    The capture's frame times are irregular (about 50 a second while the page moves, none while it's still).
    Each output frame shows the latest capture at its moment. (ffmpeg's concat of single images rounds every
    duration up to 1/25 s, which stretched clips, so the sequence is built here instead.)"""
    import bisect
    import tempfile
    clip = json.loads((clip_dir / "clip.json").read_text())
    times = [t for t, _ in clip["frames"]]
    paths = [str(Path(p).resolve()) for _, p in clip["frames"]]
    speed = SPEED.get(clip_dir.name, 1.0)
    seconds = clip["end"] / speed
    seq = Path(tempfile.mkdtemp(prefix=f"fog-{clip_dir.name}-"))
    for k in range(max(1, round(seconds * FPS))):
        i = max(0, bisect.bisect_right(times, k * speed / FPS) - 1)
        os.symlink(paths[i], seq / f"{k:05d}.jpg")
    out = clip_dir.parent / f"{clip_dir.name}.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(seq / "%05d.jpg"),
                    "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black,format=yuv420p",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-r", str(FPS), str(out)], check=True)
    shutil.rmtree(seq, ignore_errors=True)
    return out, seconds


def card_mp4(root: Path, name: str, html: str, seconds: float) -> tuple:
    """A title or end card, rendered from HTML with a slow push-in."""
    png = root / f"{name}.png"
    async def shot():
        async with async_playwright() as p:
            b = await p.chromium.launch(channel="chrome", headless=True)
            pg = await b.new_page(viewport={"width": 1920, "height": 1080})
            await pg.set_content(html, wait_until="networkidle")
            await pg.wait_for_timeout(600)
            await pg.screenshot(path=str(png))
            await b.close()
    asyncio.run(shot())
    out = root / f"{name}.mp4"
    frames = int(seconds * FPS)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-vf",
                    f"scale=3840:2160,zoompan=z='1+0.04*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS},format=yuv420p",
                    "-frames:v", str(frames), "-c:v", "libx264", "-preset", "slow", "-crf", "16", str(out)], check=True)
    return out, seconds


def assemble(parts: list, transitions: list, out: Path):
    """Join clips with xfade transitions into one silent H.264 video."""
    args = [ffmpeg(), "-y", "-loglevel", "error"]
    for path, _ in parts:
        args += ["-i", str(path)]
    chain, label, t = [], "[0:v]", 0.0
    for i in range(1, len(parts)):
        t += parts[i - 1][1] - XFADE
        nxt = f"[v{i}]"
        chain.append(f"{label}[{i}:v]xfade=transition={transitions[min(i - 1, len(transitions) - 1)]}:duration={XFADE}:offset={t:.3f}{nxt}")
        label = nxt
    args += ["-filter_complex", ";".join(chain), "-map", label, "-c:v", "libx264", "-preset", "slow", "-crf", "17",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    subprocess.run(args, check=True)


CARD = """<html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;700&family=Source+Serif+4:opsz,wght@8..60,700&display=swap">
<style>body{{margin:0;width:1920px;height:1080px;display:grid;place-items:center;color:#fff;font-family:'Open Sans',sans-serif;
background:linear-gradient(90deg,rgba(0,0,0,.88),rgba(0,0,0,.55)),url('{bg}') center/cover;}}
.box{{width:1500px}} h1{{font-family:'Source Serif 4',serif;font-size:132px;margin:0 0 6px;letter-spacing:-1px}}
.sub{{font-family:'Source Serif 4',serif;font-size:50px;color:#ff6b80;margin-bottom:34px}} p{{font-size:30px;max-width:1100px;line-height:1.45;color:#e8e8e8;margin:0}}
.bar{{width:120px;height:8px;background:#C41230;margin-bottom:34px}}</style></head>
<body><div class="box"><div class="bar"></div><h1>{title}</h1><div class="sub">{sub}</div><p>{body}</p></div></body></html>"""


def jingle_wav(path: Path):
    """The game's celebration jingle (celebrate.js: C5 E5 G5 C6 triangle-wave arpeggio), as a WAV file."""
    import math
    import struct
    import wave
    rate, notes = 44100, [523.25, 659.25, 783.99, 1046.5]
    n = int(rate * 1.0)
    buf = [0.0] * n
    for i, f in enumerate(notes):
        start, length = int(rate * (0.02 + i * 0.09)), (0.6 if i == len(notes) - 1 else 0.22)
        for k in range(int(rate * 0.7)):
            t = k / rate
            env = min(1, t / 0.02) * (0.22 * (0.0001 / 0.22) ** max(0, (t - 0.02) / (length - 0.02)) if t > 0.02 else 0.22 * t / 0.02)
            tri = 2 / math.pi * math.asin(math.sin(2 * math.pi * f * t))
            if start + k < n:
                buf[start + k] += env * tri
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32000)) for v in buf))


def media_seconds(path: Path) -> float:
    out = subprocess.run([ffmpeg(), "-i", str(path)], capture_output=True, text=True).stderr
    h, m, sec = out.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def soundtrack(root: Path, timeline: list, video: Path, out: Path):
    """Place each clip's recorded voices and jingles at their moment in the edit, then mux with the video."""
    audio_dir = Path(__file__).resolve().parent.parent / "public" / "audio"
    jingle = root / "jingle.wav"
    jingle_wav(jingle)
    cues = []   # (start, max length, file, volume)
    for name, start, end in timeline:
        info = root / name / "clip.json"
        if not info.exists():
            continue
        clip = json.loads(info.read_text())
        speed = SPEED.get(name, 1.0)
        events = sorted(clip.get("events", []))
        voices = [(t, f) for t, f in events if f != "jingle"]
        for t, f in events:
            at = start + t / speed
            if f == "jingle":
                cues.append((at, 1.0, jingle, 0.9))
                continue
            nxt = [u for u, _ in voices if u > t]
            limit = min((nxt[0] - t) / speed if nxt else 1e9, end - at - 0.2)
            path = root / f"{f}.mp3" if (root / f"{f}.mp3").exists() else audio_dir / f"{f}.mp3"   # a live reply saved for the video, or a game recording
            if path.exists() and limit > 0.3:
                cues.append((at, min(limit, media_seconds(path)), path, 1.0))
    if not cues:
        shutil.copy(video, out)
        return
    args = [ffmpeg(), "-y", "-loglevel", "error", "-i", str(video)]
    parts = []
    for i, (at, length, path, vol) in enumerate(cues):
        args += ["-i", str(path)]
        ms = int(at * 1000)
        parts.append(f"[{i + 1}:a]atrim=0:{length:.3f},afade=t=out:st={max(0, length - 0.25):.3f}:d=0.25,volume={vol},"
                     f"aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(cues)))
    parts.append(f"{mix}amix=inputs={len(cues)}:normalize=0,apad[aout]")
    args += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", str(out)]
    subprocess.run(args, check=True)
    print(f"soundtrack: {len(cues)} cues")


def edit(a):
    root = Path(a.frames).resolve()
    photo = Path(__file__).resolve().parent.parent / "public/img/photo/bridge.jpg"
    bg = "data:image/jpeg;base64," + base64.b64encode(photo.read_bytes()).decode()   # set_content pages can't load file:// images
    opener = card_mp4(root, "00-open", CARD.format(bg=bg, title="The Fog Line", sub="An AI Strategy Simulation",
                                                   body="Run a robotaxi company through a Pittsburgh winter, and decide how cautious your cars should be when they can't see."), 4.0)
    closer = card_mp4(root, "99-close", CARD.format(bg=bg, title="The Fog Line", sub="An AI Strategy Simulation",
                                                    body="Interview the people with the numbers. Make the call. Defend it to the board."), 4.0)
    parts = [opener] + [clip_to_mp4(root / name) for name in a.order.split(",")] + [closer]
    t = 0.0
    timeline = []
    for p, s in parts:
        timeline.append((Path(p).stem, t, t + s))
        print(f"  {Path(p).stem:18s} {t:6.1f}s -> {t + s:6.1f}s")
        t += s - XFADE
    (root / "timeline.json").write_text(json.dumps(timeline))
    # One transition per cut, in order: open card, 3 slides, then the game's beginning, middle and end.
    transitions = ["fade", "smoothleft", "smoothleft", "fadeblack", "circleopen", "smoothleft", "fadeblack",
                   "smoothleft", "smoothleft", "fadeblack", "fade", "circleopen", "fadeblack"]
    out = Path(os.path.expanduser(a.out))
    silent = root / "silent.mp4"
    assemble(parts, transitions, silent)
    soundtrack(root, timeline, silent, out)
    total = sum(s for _, s in parts) - XFADE * (len(parts) - 1)
    print(f"wrote {out} ({total:.1f}s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default="http://localhost:8770")
    ap.add_argument("--live", default="https://case-simulations.vercel.app")
    ap.add_argument("--run", default="", help="a live test run in the investigation phase")
    ap.add_argument("--admin", default=os.environ.get("FOG_ADMIN_KEY", ""))
    ap.add_argument("--clips", default=",".join(CLIPS))
    ap.add_argument("--frames", default="local/demo-frames")
    ap.add_argument("--order", default="slide-objectives,slide-framework,slide-curves,01-title,02-intro,03-practice,04-interview,05-evidence,06-decision,07-debrief,07b-reply,08-final")
    ap.add_argument("--out", default="~/Downloads/fog-line-demo.mp4")
    ap.add_argument("--edit-only", action="store_true")
    a = ap.parse_args()
    a.code = os.environ.get("FOG_DEMO_CLASS_CODE", "")
    if not a.edit_only:
        asyncio.run(record(a))
    edit(a)


if __name__ == "__main__":
    main()
