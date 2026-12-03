/**
 * Practice round: one fog night with practice numbers and a step-by-step guide.
 *
 * Everything here runs in the browser (js/sim.js), so nothing is saved and nothing counts.
 * The guide makes the student feel the trade-off: reach 95% recall, see the stalls, fix
 * them with operators, then see how a better sensor moves the whole curve.
 */
"use strict";

const PRACTICE = { cameras: 2.0, betterSensor: 2.7, capacityPerOperator: 500, startThreshold: 0.55, startTeam: 4 };

/** Show the practice round. */
function practice() {
  header("briefing");
  const P = { t: PRACTICE.startThreshold, team: PRACTICE.startTeam, d: PRACTICE.cameras, cap: PRACTICE.capacityPerOperator, sensor: false, before: null };
  $("#main").innerHTML = `<div class="page">${practiceHeading()}
    <div class="grid2">${practiceChartCard(P)}<div class="stack"><div class="card readout" id="readout"></div>${practiceTeamCard(P)}</div></div>
    ${leversCard()}</div>`;

  const draw = () => drawPractice(P);
  const changed = () => { draw(); coachCheck(); };
  const slider = $("#t");
  slider.oninput = () => { P.t = Number(slider.value); changed(); };
  $("#minus").onclick = () => { P.team = Math.max(1, P.team - 1); changed(); };
  $("#plus").onclick = () => { P.team = Math.min(15, P.team + 1); changed(); };
  $("#cam").onclick = () => { setSensor(P, false); draw(); };
  $("#better").onclick = () => {
    if (!P.sensor) P.before = camerasAtPermit(P);   // remember the camera-only numbers for the comparison
    setSensor(P, true);
    changed();
  };
  $("#go").onclick = async () => { V = await runApi("/phase", { to: "investigate" }); route(); };

  draw();
  coach(practiceSteps(P), enableStart);
}

const practiceHeading = () => `<div class="practice-head"><div><h2>Practice round</h2>
  <p class="muted">Before you take over, try running a single foggy night. Nothing you do here counts. It's a chance to see how the car decides when to ask a human.</p></div>
  <span class="chip unknown">These are practice numbers. Marco can tell you the real ones.</span></div>`;

function practiceChartCard(P) {
  return `<div class="card">
    <div class="dist" id="dist"></div>
    <input class="slider" id="t" type="range" min="0" max="1" step="0.01" value="${P.t}" aria-label="Threshold">
    <div class="slider-ends"><span>Low threshold: the car checks almost everything</span><span>High threshold: the car only checks when it's sure</span></div>
    <div class="pm" style="margin-top:14px"><span class="chip">Try a different sensor:</span>
      <button class="btn small ghost" id="cam" aria-pressed="true">Cameras only</button>
      <button class="btn small ghost" id="better" aria-pressed="false">Better sensor</button></div></div>`;
}

const practiceTeamCard = (P) => `<div class="card"><h4>Practice team</h4><div class="stepper">
  <button id="minus" aria-label="Fewer operators">−</button><span class="n num" id="team">${P.team}</span>
  <button id="plus" aria-label="More operators">+</button>
  <span class="muted small">operators, each able to clear ${P.cap} checks a night</span></div></div>`;

/** The five levers, each tagged with its Prediction Machines stage. */
function leversCard() {
  const levers = Object.values(S.levers).map((l) => `<div class="lever"><img src="/img/${l.icon}" alt=""><b>${esc(l.label)}</b>
    <span class="chip ${l.stage}">${l.stage}</span><p class="small" style="margin-top:8px">${esc(l.help)}</p></div>`).join("");
  return `<div class="card" style="margin-top:22px">
    <h3>Your five levers each quarter</h3>
    <p class="muted">Each choice changes a different part of the AI system. In Prediction Machines terms, they touch the data, the prediction, your judgment, the action, or how you measure the outcome.</p>
    <div class="levers">${levers}</div>
    <div class="foot"><span class="muted">At the end of the year, the board looks at three things: whether you kept the permit, how much cash is left, and how riders rate the service.</span>
      <button class="btn" id="go" disabled>Start the investigation</button></div></div>`;
}

/** Redraw the chart and the three readouts. */
function drawPractice(P) {
  const n = practiceNight(P.d, P.t, P.team, P.cap);
  $("#dist").innerHTML = distSvg(P.d, P.t);
  $("#team").textContent = P.team;
  $("#readout").innerHTML = `
    <div class="stat ${n.recall >= 0.95 ? "good" : "bad"}"><div class="v num">${pct(n.recall)}</div>of uncertain sightings of real people get a human double-check. This is recall, and the city needs 95% or higher.</div>
    <div class="stat"><div class="v num">${pct(n.precision)}</div>of the checks are real people. This is precision.</div>
    <div class="stat ${n.stalls > 10 ? "bad" : "good"}"><div class="v num">${Math.round(n.stalls)}</div>cars left blocking a lane. The cars ask for ${Math.round(n.flags).toLocaleString()} checks tonight and your team can clear ${n.capacity.toLocaleString()}. The city allows 10.</div>`;
}

function setSensor(P, better) {
  P.d = better ? PRACTICE.betterSensor : PRACTICE.cameras;
  P.sensor = better;
  $("#better").setAttribute("aria-pressed", String(better));
  $("#cam").setAttribute("aria-pressed", String(!better));
}

/** Camera-only numbers at the highest threshold that still reaches 95% recall. */
function camerasAtPermit(P) {
  let t = 1;
  while (t > 0 && practiceNight(PRACTICE.cameras, t, P.team, P.cap).recall < 0.95) t -= 0.005;
  return practiceNight(PRACTICE.cameras, t, P.team, P.cap);
}

function enableStart() { $("#go").disabled = false; $("#go").classList.add("glow"); }

/** The guide, step by step. Steps with `until` wait for the student to do something. */
function practiceSteps(P) {
  const now = () => practiceNight(P.d, P.t, P.team, P.cap);
  return [
    { target: "#dist", next: "Got it",
      text: "Let's walk through a single foggy night. Across the fleet tonight, the cameras will see about 800 real people they aren't sure about in the fog (top chart), and about 9,600 shapes that only look like people, like steam, signs and shadows (bottom chart). The car gives every shape a score. Anything to the right of the red line, the car slows for and asks a remote operator to double-check. Anything left of it, the car handles on its own with its normal caution." },
    { target: "#t", until: () => now().recall >= 0.95, success: () => `${pct(now().recall)} of sightings of people get a human check. That meets the city's safety rule.`,
      text: "The city wants a human to double-check at least 95% of the sightings that really are people. Drag the slider to the left until 95% of them get a check." },
    { target: "#readout", next: "I see the problem",
      text: "You're meeting the safety rule now, but look at the bottom chart. The cars are also asking about a lot of steam and shadows. Your operators can't clear them all in time, so cars wait, and some wait long enough to block a lane." },
    { target: "#plus", until: () => now().stalls <= 10, success: () => `${P.team} operators clear every check in time. No more blocked lanes.`,
      text: "One fix is more operators. Keep adding them until no more than 10 cars a night are left blocking a lane. It works, but every operator costs money every quarter." },
    { target: "#better", until: () => P.sensor, success: "Better sensor installed. Watch the real people's scores move right.",
      text: "Another fix is a better sensor, like radar. Click Better sensor and watch the top chart." },
    { target: "#t", until: () => P.sensor && now().recall >= 0.95 && now().recall < 0.97, success: "Back at 95%, with far fewer false alarms.",
      text: "Real people now get higher scores, so almost all of them get a check at the same setting. That means you can afford to be less jumpy. Slide the threshold to the right until you're back near 95%." },
    { target: "#readout", next: "Next", text: () => {
        const before = P.before, n = now();
        return `Same 95% check rate, but now the cars send ${Math.round(n.fp).toLocaleString()} false alarms a night instead of ${Math.round(before.fp).toLocaleString()}. You'd need about ${Math.ceil(n.flags / P.cap)} operators instead of ${Math.ceil(before.flags / P.cap)}. Moving the slider only trades one kind of mistake for the other. A better sensor makes both kinds less likely, but it costs money and takes a quarter to install.`;
      } },
    { target: "#go", next: "Close", onShow: enableStart,
      text: "That's the job. You need enough human checks to meet the permit, a team that isn't drowning in false alarms, and money spent wisely. The real numbers come from the people you're about to meet." },
  ];
}
