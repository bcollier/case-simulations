"""Take the README screenshots: the game (local and live test runs), the opening slides,
and the instructor screen with sample analytics.

    FOG_ADMIN_KEY=localtest uv run --no-project --with playwright python scripts/make_screenshots.py \
        --local http://localhost:8770 --live https://case-simulations.vercel.app \
        --finished <live run id in the final phase> --planning <live run id in a quarter>

Writes JPEGs to docs/screenshots/. The local server needs FOG_ADMIN_KEY (to make a class
code). Test runs' placeholder names are shown as "Demo Student".
"""
import argparse
import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_demo  # noqa: E402  (slides and the API helper)

OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
VIEW = {"width": 1440, "height": 900}
DEMO_NAME = """document.querySelectorAll('.cert-top div').forEach((el) => {
  if (el.children.length === 0 && / minutes$/.test(el.textContent)) el.textContent = 'Demo Student · 45-884 · ' + el.textContent.split(' · ').pop(); })"""


async def shot(page, name: str, selector: str = None, full: bool = False):
    path = OUT / f"{name}.png"
    if selector:
        await page.locator(selector).first.screenshot(path=str(path))
    else:
        await page.screenshot(path=str(path), full_page=full)
    jpg = OUT / f"{name}.jpg"
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "-Z", "2000", str(path), "--out", str(jpg)],
                   check=True, capture_output=True)
    path.unlink()
    print(f"  {jpg.name}  {jpg.stat().st_size // 1024} KB")


async def _to_jpg(name: str):
    """Convert a PNG screenshot already saved in OUT to the README's JPEG format."""
    png, jpg = OUT / f"{name}.png", OUT / f"{name}.jpg"
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "-Z", "2000", str(png), "--out", str(jpg)],
                   check=True, capture_output=True)
    png.unlink()
    print(f"  {jpg.name}  {jpg.stat().st_size // 1024} KB")


async def quiet(page):
    """Hide the mentor's tour bar and the floating mentor button for clean shots."""
    await page.evaluate("typeof clearCoach === 'function' && clearCoach()")
    await page.add_style_tag(content=".coachbar,.coach-ring{display:none!important}")


async def game_local(page, a):
    codes = make_demo.api(a.local, "/api/admin/codes", {"course": "45-884", "count": 99}, a.admin)["codes"]
    code = codes[int(time.time()) % len(codes)]["code"]
    await page.goto(f"{a.local}/index.html")
    await page.evaluate("localStorage.clear()")
    await page.goto(f"{a.local}/index.html?code={code}")
    await page.wait_for_selector("#code")
    await page.wait_for_timeout(1200)
    await shot(page, "01-title")
    await page.click("#byCode button[type=submit]")
    await page.wait_for_selector("#go")
    await page.wait_for_timeout(600)
    await shot(page, "02-before-we-start")
    await page.click("#go")
    await page.wait_for_selector("#slide")
    await page.wait_for_timeout(2500)
    if await page.locator("#tap:visible").count():
        await page.click("#tapbtn")
    await page.click("#next", force=True)
    await page.wait_for_timeout(800)
    await page.click("#next", force=True)
    await page.wait_for_timeout(2500)
    await page.click("#pause")
    await page.wait_for_timeout(500)
    await shot(page, "03-intro")
    await page.click("#skip")
    await page.wait_for_selector("#submit, #t")
    if await page.locator("#submit").count():
        run = await page.evaluate("V.id")
        response = await page.request.post(f"{a.local}/api/runs/{run}/pre", data={"answers": {}})
        if not response.ok:
            raise RuntimeError("Could not submit the screenshot run's warm-up.")
        await page.evaluate("(async () => { V = await api('/api/runs/' + V.id); route(); })()")
    await page.wait_for_selector("#t")
    await page.wait_for_function("typeof COACH !== 'undefined' && COACH && COACH.i === 0")
    await page.evaluate("goStep(1)")
    await page.evaluate("""(() => { const s = document.querySelector('#t'); const team = Number(document.querySelector('#team').textContent);
        let t = 1; while (t > 0 && practiceNight(PRACTICE.cameras, t, team, PRACTICE.capacityPerOperator).recall < 0.955) t -= 0.005;
        s.value = t; s.dispatchEvent(new Event('input')); })()""")
    await page.wait_for_timeout(700)
    await page.evaluate("window.scrollTo(0, 0)")
    await page.wait_for_timeout(300)
    await shot(page, "04-practice")


async def game_live(page, a):
    finished = await make_demo.browser_sign_in(page, a.live, os.environ["FOG_SCREENSHOT_FINISHED_CODE"])
    if a.finished and finished != a.finished:
        raise RuntimeError("The finished code opens a different run.")
    a.finished = finished
    await page.goto(f"{a.live}/index.html?run={a.finished}")
    await page.wait_for_selector(".cert")
    await page.evaluate("localStorage.setItem('fog_mode', 'text'); localStorage.setItem('fog_notes', 'show')")
    # The investigation, as it looked: mission, checklist and leads.
    await page.evaluate("investigate()")
    await page.wait_for_selector(".decisions")
    await quiet(page)
    await page.wait_for_timeout(600)
    await shot(page, "05-mission")
    await page.evaluate("document.querySelector('#leads').scrollIntoView({ block: 'start' }); window.scrollBy(0, -110)")
    await page.wait_for_timeout(500)
    await shot(page, "06-investigate")
    # An interview with the notes open beside it.
    await page.evaluate("openDrawer({ kind: 'character', id: 'dana' })")
    await page.wait_for_selector("#dchat .msg")
    await page.wait_for_timeout(900)
    await page.evaluate("highlightNotes(['op_capacity'])")
    await page.wait_for_timeout(700)
    await shot(page, "07-interview")
    await page.evaluate("closeDrawer()")
    # A quarter's results.
    await page.evaluate("results(V.quarters[0])")
    await page.wait_for_selector("#next")
    await quiet(page)
    await page.evaluate("window.scrollTo(0, 0)")
    await page.wait_for_timeout(500)
    await shot(page, "09-results")
    # The audit and the board debrief.
    await page.evaluate("debriefView()")
    await page.wait_for_selector("#turns .msg")
    await page.evaluate("window.scrollTo(0, 0)")
    await page.wait_for_timeout(600)
    await shot(page, "10-debrief")
    # The certificate.
    await page.goto(f"{a.live}/index.html?run={a.finished}")
    await page.wait_for_selector(".cert")
    await page.evaluate(DEMO_NAME)
    await quiet(page)
    await page.wait_for_timeout(500)
    await shot(page, "11-certificate", ".cert")
    # A decision screen, mid-game.
    planning = await make_demo.browser_sign_in(page, a.live, os.environ["FOG_SCREENSHOT_PLANNING_CODE"])
    if a.planning and planning != a.planning:
        raise RuntimeError("The planning code opens a different run.")
    a.planning = planning
    await page.goto(f"{a.live}/index.html?run={a.planning}")
    await page.wait_for_selector("#t, #next")
    if await page.locator("#next").count():   # the last quarter's results come first
        await page.click("#next")
    await page.wait_for_selector("#t")
    await page.wait_for_timeout(2500)
    await quiet(page)
    await page.evaluate("window.scrollTo(0, 0)")
    await page.wait_for_timeout(400)
    await shot(page, "08-decision")


async def slides(page):
    for name, (make, _) in make_demo.SLIDES.items():
        await page.set_content(make(), wait_until="networkidle")
        await page.evaluate("document.fonts.ready")
        await page.wait_for_timeout(6500)   # let every animation finish
        await shot(page, name)


async def instructor(page, a):
    await page.goto(f"{a.local}/instructor.html")
    await page.evaluate("sessionStorage.clear()")
    await page.fill("#key", a.admin)
    await page.evaluate("document.querySelector('#login').requestSubmit()")
    await page.wait_for_selector(".an-chapter")
    await page.wait_for_timeout(1500)
    await shot(page, "20-analytics-top")
    await page.add_style_tag(content="body > header, header.bar, .sample-band { position: static !important; }")   # no sticky bars in crops
    chapters = await page.locator(".an-chapter").count()
    for i in range(chapters):
        title = (await page.locator(".an-chapter h3").nth(i).inner_text()).strip().lower()
        slug = "".join(ch if ch.isalnum() else "-" for ch in title).strip("-")
        await shot(page, f"2{i + 1}-analytics-{slug}", f".an-chapter >> nth={i}")
    for card in ("#access", "#models"):
        await shot(page, f"30-instructor-{card[1:]}", card)
    # Class codes: make a set for a section, as an instructor would before class.
    await page.fill("#ccourse", "45-884")
    await page.fill("#ccount", "40")
    await page.click("#cgo")
    await page.wait_for_selector("#ccopy")
    await page.evaluate("document.querySelector('#cout').style.maxHeight = '420px'; document.querySelector('#cout').style.overflow = 'hidden'")
    await shot(page, "31-instructor-codes", "#codes")
    await shot(page, "32-instructor-invites", "#invites")
    runs = page.locator(".card", has_text="Runs").filter(has=page.locator("[data-run]")).first
    await runs.evaluate("el => { el.style.maxHeight = '620px'; el.style.overflow = 'hidden'; }")
    await runs.screenshot(path=str(OUT / "33-instructor-runs.png"))
    await _to_jpg("33-instructor-runs")
    # One student's conversations, opened from the runs table.
    await page.evaluate("""() => {   // the student who found the most facts, so the transcript has interviews in it
        const rows = [...document.querySelectorAll('[data-run]')].map((b) => [b, Number(b.closest('tr').children[4].textContent)]);
        rows.sort((a, b) => b[1] - a[1]); rows[0][0].click(); }""")
    await page.wait_for_selector("#runbox")
    await page.evaluate("window.scrollTo(0, 0)")
    await page.evaluate("document.querySelector('#runbox').style.maxHeight = '900px'; document.querySelector('#runbox').style.overflow = 'hidden'")
    await shot(page, "34-instructor-transcript", "#runbox")
    await page.click("#closerun")

    await page.evaluate("document.querySelector('#prompts details').open = true")
    await page.evaluate("document.querySelector('#prompts pre.prompt').style.maxHeight = '360px'")
    await shot(page, "30-instructor-prompts", "#prompts details")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default="http://localhost:8770")
    ap.add_argument("--live", default="https://case-simulations.vercel.app")
    ap.add_argument("--finished", default="", help="Optional expected ID for FOG_SCREENSHOT_FINISHED_CODE")
    ap.add_argument("--planning", default="", help="Optional expected ID for FOG_SCREENSHOT_PLANNING_CODE")
    ap.add_argument("--admin", default=os.environ.get("FOG_ADMIN_KEY", ""))
    ap.add_argument("--only", default="local,live,slides,instructor")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True, args=["--mute-audio", "--hide-scrollbars",
                                                                                 "--autoplay-policy=no-user-gesture-required"])
        for part in a.only.split(","):
            print(part)
            ctx = await browser.new_context(viewport=VIEW if part != "slides" else make_demo.VIEW, device_scale_factor=2 if part != "slides" else 1.25,
                                            bypass_csp=True)
            page = await ctx.new_page()
            if part == "local":
                await game_local(page, a)
            elif part == "live":
                await game_live(page, a)
            elif part == "slides":
                await slides(page)
            elif part == "instructor":
                await instructor(page, a)
            await ctx.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
