/**
 * The instructor screen: sign-in with the admin key, then the class operations dashboard
 * (totals, API spending, who can play, AI models, characters and prompts, class codes,
 * invitation requests, every run and the latest API calls) and each run's conversations.
 *
 * Class analytics are drawn by analytics.js, which uses $, esc, KEY and adminFetch from here.
 * Plain classic script: everything below is a global shared with analytics.js.
 */
"use strict";

/** The first element matching a CSS selector. */
const $ = (s) => document.querySelector(s);
/** Text made safe to put inside HTML. */
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
/** Dollars: cents from $1 up, four decimals below, because a single API call costs a fraction of a cent. */
const usd = (n) => "$" + (n || 0).toFixed(n >= 1 ? 2 : 4);

// The admin key lives in sessionStorage so a refresh doesn't ask again, but closing the tab forgets it.
let KEY = "";
try { KEY = sessionStorage.getItem("fog_admin") || ""; } catch (e) { /* storage blocked: sign in each time */ }

/** fetch() an admin API path with the instructor's key. */
function adminFetch(path, opts = {}) {
  return fetch(path, { ...opts, headers: { "X-Admin-Key": KEY, ...opts.headers } });
}

/** POST a JSON body to an admin API path. */
function adminPost(path, body) {
  return adminFetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
}


/* ---------------------------------------------------------------- sign-in and the dashboard */

/** The class summary: runs, totals, cost by purpose and recent API calls. Throws a readable message on failure. */
async function load() {
  const r = await adminFetch("/api/admin/summary");
  if (!r.ok) throw new Error(r.status === 403 ? "That key didn't work." : "Could not load (" + r.status + ")");
  return r.json();
}

/** Swap the sign-in form for the dashboard, then let each card load its own data. */
async function show() {
  const d = await load();
  $("#login").hidden = true; $("#dash").hidden = false;
  $("#dash").innerHTML = `
    <section id="analytics" class="analytics"></section>
    <div class="ops-head"><h2>Class operations</h2><p class="muted">Access, spending, AI models, codes, invitations and every run.</p></div>
    <div class="stack">
      ${totalsCard(d)}
      ${costByPurposeCard(d.by_purpose)}
      <div class="card" id="access"><h3>Who can play, and spending</h3><div id="accessBody" class="small muted">Loading…</div></div>
      <div class="card" id="models"><h3>AI models</h3><div id="modelsBody" class="small muted">Loading…</div></div>
      <div class="card" id="prompts"><h3>Characters and prompts</h3><p class="small muted">Everything each AI is told, read-only. Click a name to open it.</p><div id="promptsBody" class="small muted">Loading…</div></div>
      ${codesCard()}
      <div class="card" id="invites"><h3>Invitation requests</h3><div id="invList" class="small muted">Loading…</div></div>
      ${runsCard(d.runs)}
      ${recentCallsCard(d.recent)}
    </div>`;
  bindDashboard();
}

/** Wire the dashboard's buttons and start every card's own request. */
function bindDashboard() {
  $("#refresh").onclick = show;
  bindCodes();
  loadInvites();
  loadModels();
  loadPrompts();
  loadAnalytics();
  loadAccess();
  bindCallRows();
  document.querySelectorAll("[data-run]").forEach((b) => b.onclick = () => openRun(b.dataset.run));
  $("#csv").onclick = async () => {
    const r = await adminFetch("/api/admin/export.csv");
    saveBlob("fogline-runs.csv", await r.blob());
  };
}

/** Four headline numbers, the cost note, and the Refresh and CSV buttons. */
function totalsCard(d) {
  const finished = d.runs.filter((r) => r.phase === "final").length;
  return `<div class="card"><div class="permit-row" style="grid-template-columns:repeat(4,1fr)">
        <div class="stat"><div class="v num">${d.runs.length}</div>runs started</div>
        <div class="stat good"><div class="v num">${finished}</div>finished</div>
        <div class="stat"><div class="v num">${d.total_calls}</div>paid API calls</div>
        <div class="stat unknown"><div class="v num">${usd(d.total_cost)}</div>estimated API cost</div></div>
        <div class="foot"><span class="muted small">Costs are estimates from logged tokens and characters at list prices.</span>
        <span><button class="btn small ghost" id="refresh">Refresh</button> <button class="btn small" id="csv">Download class CSV</button></span></div></div>`;
}

/** A card holding one audit table; `empty` fills the table when there are no rows. */
function opsTable(title, head, rows, empty) {
  const headRow = `<tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>`;
  const bodyRows = rows.map((cells) => `<tr>${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")
    || `<tr><td colspan="${head.length}" class="muted">${empty}</td></tr>`;
  return `<div class="card"><h3>${title}</h3><table class="audit">${headRow}${bodyRows}</table></div>`;
}

/** API calls and spend grouped by vendor, purpose and model. */
function costByPurposeCard(groups) {
  return opsTable("Cost by purpose", ["Vendor", "Purpose", "Model", "Calls", "Errors", "Tokens in / out", "Characters", "Avg time", "Cost"],
    groups.map((b) => [esc(b.vendor), esc(b.purpose), esc(b.model), b.calls, b.errors || "",
      `${b.input_tokens.toLocaleString()} / ${b.output_tokens.toLocaleString()}`, b.characters ? b.characters.toLocaleString() : "",
      `${(b.avg_ms / 1000).toFixed(1)}s`, `<b>${usd(b.cost)}</b>`]),
    "No calls yet.");
}

/** Every run; a student's name opens their conversations. */
function runsCard(runs) {
  return opsTable("Runs", ["Student", "Course", "Phase", "Quarters", "Facts found", "Permit", "Minutes", "API calls", "Cost"],
    runs.map((r) => [`<button class="linkish" data-run="${r.id}">${esc(r.student)}</button>`, esc(r.course), esc(r.phase),
      r.quarters, r.facts, esc(r.permit), r.minutes, r.calls, usd(r.cost)]),
    "No runs yet.");
}

/** The latest paid API calls, newest first. */
function recentCallsCard(calls) {
  const head = ["Time", "Run", "Vendor", "Purpose", "Model", "Status", "Tokens in / out", "Time", "Cost"];
  // Each row opens a popup with what was sent and what came back (calls logged before that was saved have no id).
  const rows = calls.map((c) => {
    const cells = [new Date(c.t * 1000).toLocaleString(), esc(c.run), esc(c.vendor), esc(c.purpose), esc(c.model), esc(c.status),
      usageText(c), `${(c.ms / 1000).toFixed(1)}s`, usd(c.cost)].map((v) => `<td>${v}</td>`).join("");
    return c.id
      ? `<tr class="call-row" tabindex="0" data-call="${esc(c.id)}" data-label="${esc(`${c.purpose} · ${c.model}`)}" title="Show what was sent and what came back">${cells}</tr>`
      : `<tr>${cells}</tr>`;
  }).join("") || `<tr><td colspan="${head.length}" class="muted">No calls yet.</td></tr>`;
  return `<div class="card"><h3>Recent API calls</h3><p class="small muted">Click a call to see exactly what was sent and what came back.</p>
    <table class="audit">${`<tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>`}${rows}</table></div>`;
}

/** Wire the call rows: click or Enter opens the popup. */
function bindCallRows() {
  document.querySelectorAll("tr[data-call]").forEach((row) => {
    row.onclick = () => openCall(row.dataset.call, row.dataset.label);
    row.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openCall(row.dataset.call, row.dataset.label); } };
  });
}

/** A popup (native <dialog>: Esc closes it, focus stays inside) with one call's request and response in plain text. */
async function openCall(id, label) {
  let box = $("#callbox");
  if (!box) {
    box = document.createElement("dialog");
    box.id = "callbox";
    box.className = "callbox";
    box.addEventListener("click", (e) => { if (e.target === box) box.close(); });   // a click on the backdrop closes it
    document.body.append(box);
  }
  box.innerHTML = `<div class="callbox-head"><h3>${esc(label || "API call")}</h3>
      <button class="btn small ghost" id="callclose" aria-label="Close">Close</button></div>
    <div class="callbox-body"><p class="muted">Loading…</p></div>`;
  $("#callclose").onclick = () => box.close();
  if (!box.open) box.showModal();
  try {
    const r = await adminFetch(`/api/admin/calls/${encodeURIComponent(id)}`);
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || `Could not load (${r.status})`);
    box.querySelector(".callbox-body").innerHTML = `
      <section><div class="callbox-sub"><h4>Sent</h4><button class="btn small ghost" data-copy="sent">Copy</button></div><pre>${esc(d.sent)}</pre></section>
      <section><div class="callbox-sub"><h4>Returned</h4><button class="btn small ghost" data-copy="returned">Copy</button></div><pre>${esc(d.returned)}</pre></section>`;
    box.querySelectorAll("[data-copy]").forEach((b) => b.onclick = async () => {
      try { await navigator.clipboard.writeText(d[b.dataset.copy]); b.textContent = "Copied"; } catch { b.textContent = "Copy failed"; }
    });
  } catch (e) {
    box.querySelector(".callbox-body").innerHTML = `<p class="err">${esc(e.message)}</p>`;
  }
}

/** What one call used: tokens for a language model, characters for a voice, seconds for speech to text. */
function usageText(c) {
  if (c.input_tokens != null) return `${c.input_tokens} / ${c.output_tokens}`;
  if (c.characters) return `${c.characters} chars`;
  if (c.audio_seconds) return `${c.audio_seconds}s audio`;
  return "";
}

/** Show one run's plan, notes, facts and every conversation in a card at the top of the dashboard. */
async function openRun(id) {
  const r = await adminFetch(`/api/admin/runs/${id}`);
  const d = await r.json();
  // One chat bubble per turn; the student's turns sit on the right like in the game.
  const turns = (list, them) => list.map((t) => `<div class="msg ${t.role === "student" ? "me" : "plain"}"><div class="bubble"><b>${t.role === "student" ? esc(d.student) : them}:</b> ${esc(t.text)}${(t.revealed || []).length ? ` <span class="found">fact: ${esc(t.revealed.join(", "))}</span>` : ""}</div></div>`).join("");
  let box = $("#runbox");
  if (!box) { box = document.createElement("div"); box.id = "runbox"; box.className = "card"; $("#dash").prepend(box); }
  box.innerHTML = `<div class="foot" style="margin-top:0"><h3>Conversations: ${esc(d.student)} (${esc(d.course || "")}, ${esc(d.phase)})</h3><button class="btn small ghost" id="closerun">Close</button></div>
    <p class="small"><b>Opening plan:</b> ${esc(d.plan?.choice || "")} ${esc(d.plan?.why || "")}<br><b>Notes to the board:</b> ${d.notes.map(esc).join(" | ") || "none"}<br><b>Facts found:</b> ${d.notebook.map((n) => esc(n.label)).join(", ") || "none"}</p>
    <button class="btn small ghost" id="replaceCode">${d.uses_class_code ? "Replace this run’s class code" : "Create a recovery link"}</button>
    <p id="replaceStatus" class="small" role="status"></p>
    ${Object.entries(d.chats).map(([name, t]) => `<h4>${esc(name)}</h4><div class="chat" style="max-height:none">${turns(t, esc(name.split(" ")[0]))}</div>`).join("") || "<p class='muted'>No interviews.</p>"}
    <h4>Mentor (Sam)</h4><div class="chat" style="max-height:none">${turns(d.mentor, "Sam") || "<p class='muted'>None.</p>"}</div>
    <h4>Board debrief</h4><div class="chat" style="max-height:none">${turns(d.debrief, "Board") || "<p class='muted'>Not reached.</p>"}</div>
    ${d.verdict ? `<p><b>Verdict:</b> ${esc(d.verdict)}</p>` : ""}`;
  $("#closerun").onclick = () => box.remove();
  const replace = $("#replaceCode");
  if (replace) replace.onclick = async () => {
    if (d.uses_class_code && !window.confirm("Issue a replacement code and sign out this run on all devices?")) return;
    replace.disabled = true;
    try {
      const action = d.uses_class_code ? "replacement-code" : "recovery-link";
      const response = await adminPost(`/api/admin/runs/${id}/${action}`, {});
      const result = await response.json();
      $("#replaceStatus").textContent = response.ok ? result.link : "Could not restore this run’s access.";
    } catch (e) {
      $("#replaceStatus").textContent = e.message;
    } finally {
      replace.disabled = false;
    }
  };
  window.scrollTo({ top: 0, behavior: "smooth" });
}

$("#login").onsubmit = async (e) => {
  e.preventDefault(); KEY = $("#key").value.trim();
  try {
    await show();
    try { sessionStorage.setItem("fog_admin", KEY); } catch (storageErr) { /* not essential */ }
  } catch (err) { $("#err").textContent = err.message; }
};
// A key saved earlier in this tab signs straight in; if it has stopped working, the form stays up.
if (KEY) show().catch(() => {});


/* ---------------------------------------------------------------- class codes */

/** Generate one anonymous code and invite link per student, for a mail merge. */
function codesCard() {
  return `<div class="card" id="codes"><h3>Class codes</h3>
    <p class="small">Each batch creates fresh invitations. Keep the seat-to-student list so you can identify runs by seat and course.</p>
    <div class="row3" style="display:grid;grid-template-columns:1fr 160px auto;gap:10px;align-items:end">
      <div><label class="field" for="ccourse">Course</label><input id="ccourse" type="text" placeholder="e.g. 45-884"></div>
      <div><label class="field" for="ccount">Students</label><input id="ccount" type="number" min="1" max="300" value="30"></div>
      <button class="btn" id="cgo">Make codes</button></div>
    <div class="err" id="cerr"></div><div id="cout"></div>
    <div class="row"><label for="revokeCode">Code to revoke</label><input id="revokeCode" autocomplete="off" maxlength="40">
      <button class="btn small ghost" id="revokeGo">Revoke code</button></div><p id="revokeStatus" class="small" role="status"></p></div>`;
}

/** "Make codes": ask the server for codes, then show them with copy and CSV buttons. */
function bindCodes() {
  $("#revokeGo").onclick = async () => {
    const field = $("#revokeCode"), status = $("#revokeStatus");
    if (!field.value.trim()) { status.textContent = "Enter a class code."; return; }
    try {
      const response = await adminPost("/api/admin/codes/revoke", { code: field.value });
      status.textContent = response.ok ? "Code revoked." : "Could not revoke that code.";
      if (response.ok) field.value = "";
    } catch (e) {
      status.textContent = e.message;
    }
  };
  $("#cgo").onclick = async () => {
    const err = $("#cerr"); err.textContent = "";
    const r = await adminPost("/api/admin/codes", { course: $("#ccourse").value, count: Number($("#ccount").value) });
    const d = await r.json();
    if (!r.ok) { err.textContent = typeof d.detail === "string" ? d.detail : "Enter a course and a number of students (1-300)."; return; }
    const csv = "seat,code,link,participant\n" + d.codes.map((c) => `${c.seat},${c.code},${c.link},${c.participant}`).join("\n");
    $("#cout").innerHTML = `<div class="foot" style="margin:12px 0 8px"><b>${d.codes.length} codes for ${esc(d.course)}</b>
        <span><button class="btn small ghost" id="ccopy">Copy all</button> <button class="btn small" id="cdl">Download CSV for mail merge</button></span></div>
      <table class="audit"><tr><th>Participant</th><th>Code</th><th>Invite link</th></tr>
      ${d.codes.map((c) => `<tr><td>${esc(c.participant)}</td><td><b>${esc(c.code)}</b></td><td class="small">${esc(c.link)}</td></tr>`).join("")}</table>`;
    $("#ccopy").onclick = () => navigator.clipboard.writeText(csv);
    $("#cdl").onclick = () => download(`fogline-codes-${d.course}.csv`, csv);
  };
}

/** Save text as a CSV file through the browser's download. */
function download(name, text) {
  saveBlob(name, new Blob([text], { type: "text/csv" }));
}

/** Save a blob under a file name by clicking a temporary link. */
function saveBlob(name, blob) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = url; a.download = name; a.click(); URL.revokeObjectURL(url);
}


/* ---------------------------------------------------------------- invitation requests */

/** List the people who asked to play, with a button to approve each one (or email them again). */
async function loadInvites() {
  const r = await adminFetch("/api/admin/invites");
  const list = (await r.json()).invites || [];
  const box = $("#invList");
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

/** Approve a request: the server makes a code and drafts the email; refresh the list once the mail program opens. */
async function approve(id) {
  const r = await adminFetch(`/api/admin/invites/${id}/approve`, { method: "POST" });
  const d = await r.json();
  if (!r.ok) return;
  location.href = d.mailto;   // opens the drafted email in the instructor's mail program
  setTimeout(loadInvites, 800);
}


/* ---------------------------------------------------------------- AI models */

/** One dropdown per AI job; changes save immediately and apply to every student within seconds. */
async function loadModels() {
  const r = await adminFetch("/api/admin/settings");
  if (!r.ok) return;
  drawModels(await r.json());
}

/** Draw the job-by-model table and save a job's model as soon as its dropdown changes. */
function drawModels(d) {
  const priceText = (c) => c.price ? ` · $${c.price.input}/$${c.price.output} per M tokens` : "";
  const body = $("#modelsBody");
  body.classList.remove("muted");
  body.innerHTML = `<table class="audit"><tr><th>Job</th><th>Model</th><th></th></tr>
    ${Object.entries(d.jobs).map(([job, spec]) => `<tr><td><b>${esc(spec.label)}</b></td>
      <td><select data-job="${job}">${spec.choices.map((c) => `<option value="${c.id}" ${d.values[job] === c.id ? "selected" : ""}>${esc(c.label)} (${esc(c.note)}${priceText(c)})</option>`).join("")}</select></td>
      <td class="small muted">${d.values[job] === d.defaults[job] ? "default" : `default: ${esc(d.defaults[job])}`}</td></tr>`).join("")}</table>
    <p class="small muted" id="modelsSaved">Changes save right away and apply to every student within about 15 seconds. The cost table above shows what each model actually spends.</p>`;
  document.querySelectorAll("[data-job]").forEach((sel) => sel.onchange = async () => {
    const r = await adminPost("/api/admin/settings", { [sel.dataset.job]: sel.value });
    if (r.ok) { drawModels(await r.json()); $("#modelsSaved").textContent = "Saved. New conversations use this model within about 15 seconds."; }
  });
}


/* ---------------------------------------------------------------- characters and prompts (read-only) */

/** One collapsible card per character, then Sam and the board, each with the full prompt the model gets. */
async function loadPrompts() {
  const r = await adminFetch("/api/admin/prompts");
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

/** Load the invite-only switch and the daily AI spending limit. */
async function loadAccess() {
  const r = await adminFetch("/api/admin/access");
  drawAccess(await r.json());
}

/** Draw the access settings; each change saves at once and redraws from the server's answer. */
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
      <span>Committed today: <b>${a.spent_today == null ? "Unavailable" : usd(a.spent_today)}</b>${a.paused ? ' · <span class="chip bad">Paid AI paused</span>' : ""}</span></div>
    <p class="muted" style="margin-top:6px">Each call reserves part of the daily budget before it starts. If a call cannot be reserved, the game uses scripted replies and pauses AI voice. The budget resets at midnight in Pittsburgh. 0 means no limit.</p>
    <div id="accessSaved" class="small" style="color:var(--teal-ink)"></div>`;
  const save = async (change) => {
    const r = await adminPost("/api/admin/access", change);
    const d = await r.json();
    if (!r.ok) { $("#accessSaved").textContent = d.detail || "Couldn't save."; return; }
    drawAccess(d);
    $("#accessSaved").textContent = "Saved. Applies to everyone within about a minute.";
  };
  $("#codesOnly").onchange = (e) => save({ codes_only: e.target.checked });
  $("#saveBudget").onclick = () => save({ daily_budget: Number($("#budget").value) });
}
