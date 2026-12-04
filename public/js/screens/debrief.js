/**
 * End of the year: the city audit, the board debrief, and the final screen for Canvas.
 *
 * The audit is the reveal: next to each quarter it shows what the student measured and
 * what the city found in the replays. The board (Claude) then asks two open questions,
 * pushing back once on each, and gives a verdict.
 */
"use strict";

/** The five learning objectives, keyed as /final reports them. */
const OBJECTIVE_LABELS = {
  1: "Choose a threshold that meets a required recall at the lowest false-alarm load",
  2: "Apply Prediction Machines to name what each decision changes",
  3: "Decide when to move the curve instead of moving along it",
  4: "Evaluate a metric by what it counts, and monitor it",
  5: "Recommend and defend a deployment decision",
};

/* ---------------------------------------------------------------- audit + debrief */

/** Show the audit and run the board debrief. */
async function debriefView() {
  header("debrief");
  $("#main").innerHTML = `<div class="page"><div class="grid2">
    <div class="stack">${auditOutcome(V.audit)}${auditTable(V.audit)}</div>
    ${debriefCard()}</div></div>`;
  $("#send").onclick = () => {
    const answer = $("#ans").value.trim();
    if (!answer) { $("#err").textContent = "Write your answer first."; return; }
    debriefStep(answer);
  };
  if ((V.debrief?.turns || []).length) showDebrief();
  else debriefStep("");   // the board speaks first
}

/** The audit's headline: the permit outcome and why. */
const auditOutcome = (a) => `<div class="outcome ${a.outcome}"><div class="kicker-dark" style="color:#fff1cc">City of Pittsburgh permit audit</div>
  <h2>${esc(a.label)}</h2><p style="margin:0">${esc(a.why)}</p></div>`;

/** Every quarter's audit row in one table. */
function auditTable(a) {
  return `<div class="card"><h3>What you saw vs. what the audit found</h3>
    <table class="audit"><tr><th>Quarter</th><th>You measured</th><th>True check rate</th><th>Stalls/night</th><th></th></tr>
    ${a.rows.map(auditRow).join("")}</table></div>`;
}

/** One quarter of the audit: the student's own measurement beside the city's true numbers. */
function auditRow(r) {
  const measured = !r.operated ? "paused"
    : r.measure === "replay" ? recallPercent(r.measured_recall)
    : `${r.incidents} close call${r.incidents === 1 ? "" : "s"}`;
  const truth = r.operated ? recallPercent(r.recall) : "—";
  const unflagged = r.operated && r.fn_true ? ` <span class="small muted">(${r.fn_true.toLocaleString()} skipped a check)</span>` : "";
  const verdict = r.ok ? `<span class="chip good">OK</span>` : `<span class="chip bad">Broke a rule</span>`;
  return `<tr><td>${esc(r.name)}</td><td>${measured}</td><td><b>${truth}</b>${unflagged}</td><td>${Math.round(r.stalls_per_night)}</td><td>${verdict}</td></tr>`;
}

/** The debrief conversation: Ingrid's intro, the turns, and the answer box. */
const debriefCard = () => `<div class="card"><div class="memo-head">${avatar("ingrid", 48)}<div><h3>The board debrief</h3>
    <p class="muted small" style="margin:0">Ingrid and the board ask two questions and push back once on each. Answer in 2–4 sentences, using your numbers.</p></div></div>
  <div class="chat" id="turns"></div>
  <textarea id="ans" placeholder="Your answer" style="margin-top:12px"></textarea><div class="err" id="err"></div>
  <div class="foot"><span class="muted small"></span><button class="btn" id="send">Send answer</button></div></div>`;

/** Draw the conversation so far. */
function showDebrief() {
  const turns = V.debrief?.turns || [];
  $("#turns").innerHTML = turns.map((t) => t.role === "student"
    ? `<div class="msg me"><div class="bubble">${esc(t.text)}</div></div>`
    : `<div class="msg">${avatar("ingrid", 36)}<div class="bubble">${esc(t.text)}</div></div>`).join("")
    || `<p class="typing">The board is reading your year…</p>`;
  $("#turns").scrollTop = 1e6;
}

/** Send an answer (or "" to start) and show the board's next message. */
async function debriefStep(answer) {
  $("#send").disabled = true;
  $("#err").textContent = "";
  if (answer) {
    V.debrief = V.debrief || { turns: [] };
    V.debrief.turns.push({ role: "student", text: answer });
    showDebrief();
    $("#turns").insertAdjacentHTML("beforeend", `<p class="typing">The board is thinking…</p>`);
  }
  try {
    const r = await runApi("/debrief", { answer });
    V = r.view;
    if (!$("#turns")) return;   // the student left (Save & exit) while the board answered
    showDebrief();
    $("#ans").value = "";
    if (r.phase === "post") finishDebrief();
  } catch (e) {
    if (!$("#turns")) return;
    $("#err").textContent = e.message;
  }
  $("#send").disabled = false;
}

/** The debrief is over: hide the answer box and turn Send into the way forward. */
function finishDebrief() {
  $("#ans").hidden = true;
  $("#send").textContent = "Continue to the last check";
  $("#send").onclick = route;
  $("#send").classList.add("glow");
}

/* ---------------------------------------------------------------- final screen */

/** The certificate students screenshot for Canvas. */
async function finalView() {
  header("final");
  const f = await runApi("/final");
  $("#main").innerHTML = `<div class="page"><div class="cert">${certificateTop(f)}
    <div class="cert-body">${certificateKpis(f)}
      <div style="grid-column:1 / 3"><h4>Learning objectives</h4><ul class="objs">${objectivesList(f.objectives)}</ul></div>
      <div><h4>The board's verdict</h4><p class="small">${esc(f.verdict || "")}</p></div>
      <div class="canvas-note">Screenshot this page and upload it to Canvas for your participation point.</div>
    </div></div>${achievementPanel(f.achievements)}</div>`;
}

/** The badges appear below the certificate students submit to Canvas. */
function achievementPanel(achievements) {
  if (!achievements?.length) return "";
  const badges = achievements.map(({ title, description, earned }) => `<li>
    <h4>${esc(title)}</h4>
    <p class="small muted">${esc(description)}</p>
    <span class="chip${earned ? " good" : ""}">${earned ? "Earned" : "Locked"}</span>
  </li>`).join("");
  return `<section class="card achievements" aria-labelledby="achievement-heading">
    <h3 id="achievement-heading">Achievements</h3><ul role="list">${badges}</ul>
  </section>`;
}

/** The certificate's dark band: title, student, course, time played, and the completion code. */
const certificateTop = (f) => `<div class="cert-top"><div class="row">
  <div><img src="/img/logo-light.svg" alt="Confluence Mobility" style="width:220px"><h2 style="color:#fff;margin:14px 0 4px">${esc(TITLE)}</h2>
    <div style="color:#cfcfcf">${esc(f.student)} · ${esc(f.course)} · ${f.minutes} minutes</div></div>
  <div style="text-align:right"><div class="code">${esc(f.code)}</div><small style="color:#cfcfcf">Completion code</small></div></div></div>`;

/** The year in six numbers. */
function certificateKpis(f) {
  const kpi = (label, value, extra = "") => `<div class="kpi"><div class="muted small">${label}</div><div class="v num">${value}</div>${extra}</div>`;
  return [
    `<div class="kpi"><div class="muted small">Permit</div><div class="v">${esc(f.audit.label)}</div></div>`,
    kpi("Cash at year end", money(f.state.cash)),
    kpi("Rider rating · city trust", `${f.state.rider_rating.toFixed(2)}★ · ${Math.round(f.state.city_trust)}`),
    kpi("Sightings that skipped a check", f.unflagged_true.toLocaleString(), `<div class="small">You saw ${f.unflagged_seen.toLocaleString()} during the year</div>`),
    kpi("Stalled cars", f.stalls),
    kpi("Facts uncovered in interviews", `${f.facts_found} of ${f.facts_total}`),
  ].join("");
}

/** Each learning objective with whether the student showed it ("shown", "partly", or not yet). */
const objectivesList = (objectives) => Object.entries(objectives).map(([k, status]) => {
  const tone = status === "shown" ? "good" : status === "partly" ? "unknown" : "";
  return `<li>${esc(OBJECTIVE_LABELS[k])}: <span class="chip ${tone}">${status}</span></li>`;
}).join("");
