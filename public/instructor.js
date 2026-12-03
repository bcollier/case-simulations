"use strict";
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const usd = (n) => "$" + (n || 0).toFixed(n >= 1 ? 2 : 4);
let KEY = "";
try { KEY = sessionStorage.getItem("fog_admin") || ""; } catch (e) {}

async function load() {
  const r = await fetch("/api/admin/summary", { headers: { "X-Admin-Key": KEY } });
  if (!r.ok) throw new Error(r.status === 403 ? "That key didn't work." : "Could not load (" + r.status + ")");
  return r.json();
}
async function show() {
  const d = await load();
  $("#login").hidden = true; $("#dash").hidden = false;
  const done = d.runs.filter((r) => r.phase === "final").length;
  $("#dash").innerHTML = `
    <section id="analytics" class="analytics"></section>
    <div class="ops-head"><h2>Class operations</h2><p class="muted">Access, spending, AI models, codes, invitations and every run.</p></div>
    <div class="stack">
      <div class="card"><div class="permit-row" style="grid-template-columns:repeat(4,1fr)">
        <div class="stat"><div class="v num">${d.runs.length}</div>runs started</div>
        <div class="stat good"><div class="v num">${done}</div>finished</div>
        <div class="stat"><div class="v num">${d.total_calls}</div>paid API calls</div>
        <div class="stat unknown"><div class="v num">${usd(d.total_cost)}</div>estimated API cost</div></div>
        <div class="foot"><span class="muted small">Costs are estimates from logged tokens and characters at list prices.</span>
        <span><button class="btn small ghost" id="refresh">Refresh</button> <button class="btn small" id="csv">Download class CSV</button></span></div></div>
      <div class="card"><h3>Cost by purpose</h3><table class="audit"><tr><th>Vendor</th><th>Purpose</th><th>Model</th><th>Calls</th><th>Errors</th><th>Tokens in / out</th><th>Characters</th><th>Avg time</th><th>Cost</th></tr>
        ${d.by_purpose.map((b) => `<tr><td>${esc(b.vendor)}</td><td>${esc(b.purpose)}</td><td>${esc(b.model)}</td><td>${b.calls}</td><td>${b.errors || ""}</td><td>${b.input_tokens.toLocaleString()} / ${b.output_tokens.toLocaleString()}</td><td>${b.characters ? b.characters.toLocaleString() : ""}</td><td>${(b.avg_ms / 1000).toFixed(1)}s</td><td><b>${usd(b.cost)}</b></td></tr>`).join("") || `<tr><td colspan="9" class="muted">No calls yet.</td></tr>`}</table></div>
      <div class="card" id="access"><h3>Who can play, and spending</h3><div id="accessBody" class="small muted">Loading…</div></div>
      <div class="card" id="models"><h3>AI models</h3><div id="modelsBody" class="small muted">Loading…</div></div>
      <div class="card" id="prompts"><h3>Characters and prompts</h3><p class="small muted">Everything each AI is told, read-only. Click a name to open it.</p><div id="promptsBody" class="small muted">Loading…</div></div>
      ${codesCard()}
      <div class="card" id="invites"><h3>Invitation requests</h3><div id="invList" class="small muted">Loading…</div></div>
      <div class="card"><h3>Runs</h3><table class="audit"><tr><th>Student</th><th>Course</th><th>Phase</th><th>Quarters</th><th>Facts found</th><th>Permit</th><th>Minutes</th><th>API calls</th><th>Cost</th></tr>
        ${d.runs.map((r) => `<tr><td><button class="linkish" data-run="${r.id}">${esc(r.student)}</button></td><td>${esc(r.course)}</td><td>${esc(r.phase)}</td><td>${r.quarters}</td><td>${r.facts}</td><td>${esc(r.permit)}</td><td>${r.minutes}</td><td>${r.calls}</td><td>${usd(r.cost)}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">No runs yet.</td></tr>`}</table></div>
      <div class="card"><h3>Recent API calls</h3><table class="audit"><tr><th>Time</th><th>Run</th><th>Vendor</th><th>Purpose</th><th>Model</th><th>Status</th><th>Tokens in / out</th><th>Time</th><th>Cost</th></tr>
        ${d.recent.map((c) => `<tr><td>${new Date(c.t * 1000).toLocaleString()}</td><td>${esc(c.run)}</td><td>${esc(c.vendor)}</td><td>${esc(c.purpose)}</td><td>${esc(c.model)}</td><td>${esc(c.status)}</td><td>${c.input_tokens != null ? `${c.input_tokens} / ${c.output_tokens}` : c.characters ? `${c.characters} chars` : c.audio_seconds ? `${c.audio_seconds}s audio` : ""}</td><td>${(c.ms / 1000).toFixed(1)}s</td><td>${usd(c.cost)}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">No calls yet.</td></tr>`}</table></div>
    </div>`;
  $("#refresh").onclick = show;
  bindCodes();
  loadInvites();
  loadModels();
  loadPrompts();
  loadAnalytics();
  loadAccess();
  document.querySelectorAll("[data-run]").forEach((b) => b.onclick = () => openRun(b.dataset.run));
  $("#csv").onclick = async () => {
    const r = await fetch("/api/admin/export.csv", { headers: { "X-Admin-Key": KEY } });
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a"); a.href = url; a.download = "fogline-runs.csv"; a.click(); URL.revokeObjectURL(url);
  };
}
async function openRun(id) {
  const r = await fetch(`/api/admin/runs/${id}`, { headers: { "X-Admin-Key": KEY } });
  const d = await r.json();
  const turns = (list, them) => list.map((t) => `<div class="msg ${t.role === "student" ? "me" : ""}"><div class="bubble"><b>${t.role === "student" ? esc(d.student) : them}:</b> ${esc(t.text)}${(t.revealed || []).length ? ` <span class="found">fact: ${esc(t.revealed.join(", "))}</span>` : ""}</div></div>`).join("");
  let box = document.querySelector("#runbox");
  if (!box) { box = document.createElement("div"); box.id = "runbox"; box.className = "card"; document.querySelector("#dash").prepend(box); }
  box.innerHTML = `<div class="foot" style="margin-top:0"><h3>Conversations: ${esc(d.student)} (${esc(d.course || "")}, ${esc(d.phase)})</h3><button class="btn small ghost" id="closerun">Close</button></div>
    <p class="small"><b>Opening plan:</b> ${esc(d.plan?.choice || "")} ${esc(d.plan?.why || "")}<br><b>Notes to the board:</b> ${d.notes.map(esc).join(" | ") || "none"}<br><b>Facts found:</b> ${d.notebook.map((n) => esc(n.label)).join(", ") || "none"}</p>
    ${Object.entries(d.chats).map(([name, t]) => `<h4>${esc(name)}</h4><div class="chat" style="max-height:none">${turns(t, esc(name.split(" ")[0]))}</div>`).join("") || "<p class='muted'>No interviews.</p>"}
    <h4>Mentor (Sam)</h4><div class="chat" style="max-height:none">${turns(d.mentor, "Sam") || "<p class='muted'>None.</p>"}</div>
    <h4>Board debrief</h4><div class="chat" style="max-height:none">${turns(d.debrief, "Board") || "<p class='muted'>Not reached.</p>"}</div>
    ${d.verdict ? `<p><b>Verdict:</b> ${esc(d.verdict)}</p>` : ""}`;
  document.querySelector("#closerun").onclick = () => box.remove();
  window.scrollTo({ top: 0, behavior: "smooth" });
}
$("#login").onsubmit = async (e) => {
  e.preventDefault(); KEY = $("#key").value.trim();
  try { await show(); try { sessionStorage.setItem("fog_admin", KEY); } catch (e) {} } catch (err) { $("#err").textContent = err.message; }
};
if (KEY) show().catch(() => {});


/* ---------------------------------------------------------------- class codes */

/** Generate one anonymous code and invite link per student, for a mail merge. */
function codesCard() {
  return `<div class="card" id="codes"><h3>Class codes</h3>
    <p class="small">Give each student a personal code instead of asking for names. Their invite link fills in the code and course,
      and the same link brings them back to their game. Keep your own list of who gets which code: the app never learns it.</p>
    <div class="row3" style="display:grid;grid-template-columns:1fr 160px auto;gap:10px;align-items:end">
      <div><label class="field" for="ccourse">Course</label><input id="ccourse" type="text" placeholder="e.g. 45-884"></div>
      <div><label class="field" for="ccount">Students</label><input id="ccount" type="number" min="1" max="300" value="30"></div>
      <button class="btn" id="cgo">Make codes</button></div>
    <div class="err" id="cerr"></div><div id="cout"></div></div>`;
}

function bindCodes() {
  document.querySelector("#cgo").onclick = async () => {
    const err = document.querySelector("#cerr"); err.textContent = "";
    const r = await fetch("/api/admin/codes", { method: "POST", headers: { "Content-Type": "application/json", "X-Admin-Key": KEY },
      body: JSON.stringify({ course: document.querySelector("#ccourse").value, count: Number(document.querySelector("#ccount").value) }) });
    const d = await r.json();
    if (!r.ok) { err.textContent = typeof d.detail === "string" ? d.detail : "Enter a course and a number of students (1-300)."; return; }
    const csv = "seat,code,link\n" + d.codes.map((c) => `${c.seat},${c.code},${c.link}`).join("\n");
    document.querySelector("#cout").innerHTML = `<div class="foot" style="margin:12px 0 8px"><b>${d.codes.length} codes for ${esc(d.course)}</b>
        <span><button class="btn small ghost" id="ccopy">Copy all</button> <button class="btn small" id="cdl">Download CSV for mail merge</button></span></div>
      <table class="audit"><tr><th>Seat</th><th>Code</th><th>Invite link</th></tr>
      ${d.codes.map((c) => `<tr><td>${c.seat}</td><td><b>${esc(c.code)}</b></td><td class="small">${esc(c.link)}</td></tr>`).join("")}</table>`;
    document.querySelector("#ccopy").onclick = () => navigator.clipboard.writeText(csv);
    document.querySelector("#cdl").onclick = () => download(`fogline-codes-${d.course}.csv`, csv);
  };
}

/* ---------------------------------------------------------------- invitation requests */

async function loadInvites() {
  const r = await fetch("/api/admin/invites", { headers: { "X-Admin-Key": KEY } });
  const list = (await r.json()).invites || [];
  const box = document.querySelector("#invList");
  box.classList.remove("muted");
  box.innerHTML = list.length ? `<table class="audit"><tr><th>Requested</th><th>Email</th><th>Name</th><th>Role</th><th>Organization</th><th>Note</th><th></th></tr>
    ${list.map((i) => `<tr><td>${new Date(i.requested * 1000).toLocaleDateString()}</td><td>${esc(i.email)}</td><td>${esc(i.name)}</td><td>${esc(i.role)}</td>
      <td>${esc(i.org)}</td><td class="small">${esc(i.note)}</td>
      <td>${i.code ? `<button class="btn small ghost" data-inv="${i.id}">Email again</button> <span class="small">${esc(i.code)}</span>`
                   : `<button class="btn small" data-inv="${i.id}">Approve and email</button>`}</td></tr>`).join("")}</table>
    <p class="small muted">Approving creates a personal code and opens the invitation in your own email program, ready to send.</p>`
    : `<p class="small muted">No requests yet. People can ask at ${esc(location.origin)}/request.html</p>`;
  document.querySelectorAll("[data-inv]").forEach((b) => b.onclick = () => approve(b.dataset.inv));
}

async function approve(id) {
  const r = await fetch(`/api/admin/invites/${id}/approve`, { method: "POST", headers: { "X-Admin-Key": KEY } });
  const d = await r.json();
  if (!r.ok) return;
  location.href = d.mailto;   // opens the drafted email in the instructor's mail program
  setTimeout(loadInvites, 800);
}

function download(name, text) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
  const a = document.createElement("a"); a.href = url; a.download = name; a.click(); URL.revokeObjectURL(url);
}


/* ---------------------------------------------------------------- AI models */

/** One dropdown per AI job; changes save immediately and apply to every student within seconds. */
async function loadModels() {
  const r = await fetch("/api/admin/settings", { headers: { "X-Admin-Key": KEY } });
  if (!r.ok) return;
  drawModels(await r.json());
}

function drawModels(d) {
  const priceText = (c) => c.price ? ` · $${c.price.input}/$${c.price.output} per M tokens` : "";
  document.querySelector("#modelsBody").classList.remove("muted");
  document.querySelector("#modelsBody").innerHTML = `<table class="audit"><tr><th>Job</th><th>Model</th><th></th></tr>
    ${Object.entries(d.jobs).map(([job, spec]) => `<tr><td><b>${esc(spec.label)}</b></td>
      <td><select data-job="${job}">${spec.choices.map((c) => `<option value="${c.id}" ${d.values[job] === c.id ? "selected" : ""}>${esc(c.label)} (${esc(c.note)}${priceText(c)})</option>`).join("")}</select></td>
      <td class="small muted">${d.values[job] === d.defaults[job] ? "default" : `default: ${esc(d.defaults[job])}`}</td></tr>`).join("")}</table>
    <p class="small muted" id="modelsSaved">Changes save right away and apply to every student within about 15 seconds. The cost table above shows what each model actually spends.</p>`;
  document.querySelectorAll("[data-job]").forEach((sel) => sel.onchange = async () => {
    const r = await fetch("/api/admin/settings", { method: "POST", headers: { "Content-Type": "application/json", "X-Admin-Key": KEY },
      body: JSON.stringify({ [sel.dataset.job]: sel.value }) });
    if (r.ok) { drawModels(await r.json()); document.querySelector("#modelsSaved").textContent = "Saved. New conversations use this model within about 15 seconds."; }
  });
}


/* ---------------------------------------------------------------- characters and prompts (read-only) */

async function loadPrompts() {
  const r = await fetch("/api/admin/prompts", { headers: { "X-Admin-Key": KEY } });
  const d = await r.json();
  const pre = (text) => `<pre class="prompt">${esc(text)}</pre>`;
  const list = (items) => `<ul>${items.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>`;
  const person = (c) => `<details class="pcard"><summary><b>${esc(c.name)}</b> · ${esc(c.role)}, ${esc(c.org)}</summary>
    <p><b>Background:</b> ${esc(c.origin)}<br><b>Personality:</b> ${esc(c.persona)}<br><b>Voice:</b> ${esc(c.voice)}</p>
    <h4>Shares freely</h4>${list(c.facts)}
    <h4>Shares only when asked about the topic (these become facts in the student's notes)</h4>
    <table class="audit"><tr><th>Fact</th><th>What they say</th></tr>${c.secrets.map((s) => `<tr><td><b>${esc(s.label)}</b><br><span class="muted">${esc(s.id)}</span></td><td>${esc(s.text)}</td></tr>`).join("")}</table>
    <h4>Recorded greetings</h4>${list(c.greetings)}
    <h4>Full prompt sent to the model (${esc(d.models.interview_model)})</h4>
    <p class="muted">Shown for a student who hasn't learned anything yet. In a game, the "already learned" section lists that student's notes.</p>${pre(c.prompt)}</details>`;
  $("#promptsBody").classList.remove("muted");
  $("#promptsBody").innerHTML = d.characters.map(person).join("")
    + `<details class="pcard"><summary><b>Sam Whitaker</b> · mentor (${esc(d.models.mentor_model)})</summary>
         <h4>Recorded greetings</h4>${list(d.mentor.greetings)}<p class="muted">${esc(d.mentor.note)}</p>${pre(d.mentor.prompt)}</details>`
    + `<details class="pcard"><summary><b>The board</b> · debrief and scoring (${esc(d.models.debrief_model)})</summary>
         <p class="muted">${esc(d.board.note)}</p>${pre(d.board.prompt)}</details>`;
}


/* ---------------------------------------------------------------- who can play, and the daily spending limit */

async function loadAccess() {
  const r = await fetch("/api/admin/access", { headers: { "X-Admin-Key": KEY } });
  drawAccess(await r.json());
}

function drawAccess(a) {
  const body = $("#accessBody");
  body.classList.remove("muted");
  body.innerHTML = `
    <label class="toggle"><input type="checkbox" id="codesOnly" ${a.codes_only ? "checked" : ""}>
      <span><b>Invite-only: only class codes can start a game.</b> Name sign-in is turned off, so strangers who find the link can't play.
      Make codes in the Class codes card below; a code's link signs that person straight in (good for a TA).</span></label>
    <div class="budget-row"><label for="budget"><b>Daily AI spending limit</b></label>
      <span>$<input id="budget" type="number" min="0" step="5" value="${a.daily_budget}"></span>
      <button class="btn small" id="saveBudget">Save</button>
      <span>Spent today: <b>${usd(a.spent_today)}</b>${a.paused ? ' · <span class="chip bad">Paused until midnight</span>' : ""}</span></div>
    <p class="muted" style="margin-top:6px">When today's spending reaches the limit, characters, Sam and the board switch to short scripted replies and voice pauses until midnight (Pittsburgh time). The game keeps working. 0 means no limit.</p>
    <div id="accessSaved" class="small" style="color:var(--teal-ink)"></div>`;
  const save = async (change) => {
    const r = await fetch("/api/admin/access", { method: "POST", headers: { "X-Admin-Key": KEY, "Content-Type": "application/json" }, body: JSON.stringify(change) });
    const d = await r.json();
    if (!r.ok) { $("#accessSaved").textContent = d.detail || "Couldn't save."; return; }
    drawAccess(d);
    $("#accessSaved").textContent = "Saved. Applies to everyone within about a minute.";
  };
  $("#codesOnly").onchange = (e) => save({ codes_only: e.target.checked });
  $("#saveBudget").onclick = () => save({ daily_budget: Number($("#budget").value) });
}
