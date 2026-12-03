/**
 * Coach marks: the pop-out guide bubbles with a pulsing ring around the element they point at.
 */
"use strict";

let COACH = null;
/** Remove any guide bubble, ring and glow (called on every screen change). */
function clearCoach() { $$(".coach, .coach-ring").forEach((e) => e.remove()); $$(".glow").forEach((e) => e.classList.remove("glow")); if (COACH) COACH.dead = true; COACH = null; }
/**
 * Start a guided tour. Each step points at `target` and either waits for a button (`next`)
 * or for the student to do something (`until` returns true). `done` runs after the last step.
 */
function coach(steps, done) {
  clearCoach();
  COACH = { steps, i: 0, done, dead: false };
  showCoach();
}
/** Draw the current step's bubble and ring, placed above or below its target. */
function showCoach() {
  $$(".coach, .coach-ring").forEach((e) => e.remove());
  if (!COACH || COACH.dead) return;
  const s = COACH.steps[COACH.i];
  if (!s) { const d = COACH.done; COACH = null; d && d(); return; }
  const el = $(s.target); if (!el) return;
  el.scrollIntoView({ block: "center", behavior: "smooth" });
  const box = document.createElement("div");
  box.className = "coach";
  box.innerHTML = `<div class="coach-step">Step ${COACH.i + 1} of ${COACH.steps.length}</div><p>${esc(typeof s.text === "function" ? s.text() : s.text)}</p>${s.next ? `<button class="btn small" id="coachNext">${esc(s.next)}</button>` : s.until ? `<span class="coach-wait">Try it now</span>` : `<button class="btn small" id="coachNext">Close</button>`}`;
  const ring = document.createElement("div"); ring.className = "coach-ring";
  document.body.append(ring, box);
  const place = () => {
    const r = el.getBoundingClientRect(), sy = window.scrollY, sx = window.scrollX;
    Object.assign(ring.style, { left: r.left + sx - 6 + "px", top: r.top + sy - 6 + "px", width: r.width + 12 + "px", height: r.height + 12 + "px" });
    const below = r.bottom + 220 < window.innerHeight || r.top < 240;
    const left = Math.min(Math.max(12, r.left + sx + r.width / 2 - 170), sx + window.innerWidth - 360);
    Object.assign(box.style, { left: left + "px", top: (below ? r.bottom + sy + 16 : r.top + sy - box.offsetHeight - 16) + "px" });
    box.classList.toggle("up", !below);
    box.style.setProperty("--ax", Math.min(320, Math.max(20, r.left + sx + r.width / 2 - left)) + "px");
  };
  place(); setTimeout(place, 350);
  if (s.onShow) s.onShow();
  window.onresize = place;
  const nx = $("#coachNext"); if (nx) nx.onclick = () => { COACH.i++; showCoach(); };
}
/** Call after any student action: advances a step whose `until` condition is now met. */
function coachCheck() {
  if (!COACH) return;
  const s = COACH.steps[COACH.i];
  if (!(s && s.until && s.until())) return;
  // Done: celebrate (if the step says what was achieved), then show the next step after the cheer.
  if (s.success) celebrate(s.target, typeof s.success === "function" ? s.success() : s.success);
  COACH.i++;
  setTimeout(showCoach, s.success ? 1400 : 250);
}
