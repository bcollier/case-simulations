/**
 * Guided tours, narrated by Sam the mentor.
 *
 * The tour text lives in /tours.json; Sam's voice for each step was recorded once
 * (scripts/make_tour_audio.py). A fixed narration bar at the bottom of the screen shows
 * the text while Sam speaks, and a ring highlights the part of the page he's talking about.
 *
 *   - Explanation steps move on by themselves a moment after Sam finishes (or after
 *     reading time, with sound off). No clicking Next.
 *   - "Your turn" steps wait until the student does the thing, then celebrate.
 *   - Back, Pause/Play and Skip guide are always there.
 *   - The ring follows its target as the page changes, and the tour only scrolls when the
 *     target is off screen and the student isn't scrolling.
 */
"use strict";

const COACH_PAUSE_AFTER = 0.9;        // seconds of quiet after Sam finishes before the next step
const READING_WORDS_PER_SECOND = 3.3; // pacing with sound off (about 200 words a minute)
const USER_SCROLL_GRACE = 2000;       // ms after the student scrolls during which the tour won't scroll

let COACH = null;
let TOURS = null;
let lastUserScroll = 0;
["wheel", "touchmove", "keydown"].forEach((type) => window.addEventListener(type, () => { lastUserScroll = Date.now(); }, { passive: true }));

/** Load the tour scripts and the list of recorded clips (once). */
async function loadTours() {
  if (TOURS) return TOURS;
  TOURS = await api("/tours.json");
  try { TOURS.audio = await api("/audio/tour-manifest.json"); } catch (e) { TOURS.audio = {}; }
  return TOURS;
}

/**
 * Run a named tour from /tours.json. `behaviors` adds what the JSON can't hold, by step id:
 * until (a function that's true when the student has done the step), success (the
 * celebration message), displayText (text with live numbers) and onShow.
 */
async function coachTour(name, behaviors = {}, done) {
  const tours = await loadTours();
  const steps = tours[name].map((s) => ({ ...s, ...(behaviors[s.id] || {}), clip: `tour-${name}-${s.id}` }));
  coach(steps, done);
}

/** Start a tour with explicit steps. */
function coach(steps, done) {
  clearCoach();
  COACH = { steps, i: 0, done, paused: false, audio: null, timer: null, raf: 0, target: null };
  document.body.append(coachRing(), coachBar());
  trackRing();
  showStep();
}

/** Stop the tour and remove everything it drew (called on every screen change). */
function clearCoach() {
  if (COACH) { stopNarration(); cancelAnimationFrame(COACH.raf); }
  $$(".coachbar, .coach-ring").forEach((e) => e.remove());
  $$(".glow").forEach((e) => e.classList.remove("glow"));
  COACH = null;
}

/* ---------------------------------------------------------------- drawing */

function coachRing() { const ring = document.createElement("div"); ring.className = "coach-ring"; return ring; }

function coachBar() {
  const bar = document.createElement("div");
  bar.className = "coachbar";
  bar.setAttribute("role", "region");
  bar.setAttribute("aria-label", "Guide");
  bar.innerHTML = `${avatar("mentor", 48)}
    <div class="cb-body"><div class="cb-top"><span class="cb-who">Sam, your mentor</span><span class="cb-steps" id="cbSteps"></span></div>
      <p id="cbText" aria-live="polite"></p><div class="cb-turn" id="cbTurn" hidden>Your turn</div></div>
    <div class="cb-controls">
      <button class="btn ghost small" id="cbBack">Back</button>
      <button class="btn ghost small" id="cbPause">Pause</button>
      <button class="btn ghost small" id="cbSkip">Skip guide</button></div>`;
  bar.querySelector("#cbBack").onclick = () => goStep(COACH.i - 1);
  bar.querySelector("#cbPause").onclick = () => setCoachPaused(!COACH.paused);
  bar.querySelector("#cbSkip").onclick = finishTour;
  return bar;
}

/** Keep the ring on its target every frame, so it follows content that grows or moves. */
function trackRing() {
  if (!COACH) return;
  const ring = $(".coach-ring"), el = COACH.target;
  if (ring && el && el.isConnected) {
    const r = el.getBoundingClientRect();
    Object.assign(ring.style, { display: "block", left: r.left - 6 + "px", top: r.top - 6 + "px", width: r.width + 12 + "px", height: r.height + 12 + "px" });
  } else if (ring) {
    ring.style.display = "none";
  }
  COACH.raf = requestAnimationFrame(trackRing);
}

/** Scroll the target into view only if it's off screen and the student isn't scrolling. */
function bringIntoView(el) {
  const r = el.getBoundingClientRect(), barHeight = ($(".coachbar")?.offsetHeight || 0) + 24;
  const visible = r.top >= 70 && r.top < innerHeight - barHeight - 60;
  if (!visible && Date.now() - lastUserScroll > USER_SCROLL_GRACE) {
    window.scrollTo({ top: Math.max(0, scrollY + r.top - 110), behavior: "smooth" });
  }
}

/* ---------------------------------------------------------------- stepping */

function goStep(i) {
  if (!COACH) return;
  COACH.i = Math.max(0, i);
  showStep();
}

/** Show the current step: text, ring, narration, and (for explanation steps) the auto-advance. */
function showStep() {
  stopNarration();
  const s = COACH.steps[COACH.i];
  if (!s) return finishTour();
  COACH.target = $(s.target);
  if (COACH.target) bringIntoView(COACH.target);
  const waits = Boolean(s.until) && !s.until();
  $("#cbText").textContent = typeof s.displayText === "function" ? s.displayText() : s.text;
  $("#cbSteps").textContent = `${COACH.i + 1} of ${COACH.steps.length}`;
  $("#cbTurn").hidden = !waits;
  $("#cbBack").disabled = COACH.i === 0;
  if (s.onShow) s.onShow();
  narrate(s, waits);
}

/** Speak the step (or time it, with sound off). Explanation steps advance when Sam is done. */
function narrate(s, waits) {
  const advance = () => { if (!waits && COACH && !COACH.paused) goStep(COACH.i + 1); };
  const soundOn = loadSetting("fog_intro_muted") !== "1" && TOURS?.audio && s.clip in TOURS.audio;
  if (soundOn) {
    COACH.audio = new Audio(`/audio/${s.clip}.mp3`);
    COACH.audio.onended = () => { COACH && (COACH.timer = setTimeout(advance, COACH_PAUSE_AFTER * 1000)); };
    if (!COACH.paused) COACH.audio.play().catch(() => readingTimer(s, advance));   // autoplay blocked: fall back to reading time
  } else {
    readingTimer(s, advance);
  }
  $(".coachbar")?.classList.toggle("speaking", soundOn && !COACH.paused);
}

function readingTimer(s, advance) {
  const words = s.text.split(/\s+/).length;
  COACH.timer = setTimeout(advance, Math.max(4, words / READING_WORDS_PER_SECOND) * 1000);
}

function stopNarration() {
  if (!COACH) return;
  clearTimeout(COACH.timer);
  if (COACH.audio) { COACH.audio.onended = null; COACH.audio.pause(); COACH.audio = null; }
}

function setCoachPaused(paused) {
  COACH.paused = paused;
  $("#cbPause").textContent = paused ? "Play" : "Pause";
  if (paused) { clearTimeout(COACH.timer); COACH.audio?.pause(); $(".coachbar").classList.remove("speaking"); }
  else showStep();   // replay the current step from the start
}

function finishTour() {
  const done = COACH?.done;
  clearCoach();
  if (done) done();
}

/** Call after any student action: completes a "your turn" step whose condition is now met. */
function coachCheck() {
  if (!COACH) return;
  const s = COACH.steps[COACH.i];
  if (!(s && s.until && s.until())) return;
  if (s.success) celebrate(s.target, typeof s.success === "function" ? s.success() : s.success);
  stopNarration();
  COACH.i++;
  COACH.timer = setTimeout(showStep, s.success ? 1500 : 250);
}
