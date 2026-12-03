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
      <div class="card"><h3>Runs</h3><table class="audit"><tr><th>Andrew ID</th><th>Course</th><th>Phase</th><th>Quarters</th><th>Facts found</th><th>Permit</th><th>Minutes</th><th>API calls</th><th>Cost</th></tr>
        ${d.runs.map((r) => `<tr><td><button class="linkish" data-run="${r.id}">${esc(r.andrew_id)}</button></td><td>${esc(r.course)}</td><td>${esc(r.phase)}</td><td>${r.quarters}</td><td>${r.facts}</td><td>${esc(r.permit)}</td><td>${r.minutes}</td><td>${r.calls}</td><td>${usd(r.cost)}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">No runs yet.</td></tr>`}</table></div>
      <div class="card"><h3>Recent API calls</h3><table class="audit"><tr><th>Time</th><th>Run</th><th>Vendor</th><th>Purpose</th><th>Model</th><th>Status</th><th>Tokens in / out</th><th>Time</th><th>Cost</th></tr>
        ${d.recent.map((c) => `<tr><td>${new Date(c.t * 1000).toLocaleString()}</td><td>${esc(c.run)}</td><td>${esc(c.vendor)}</td><td>${esc(c.purpose)}</td><td>${esc(c.model)}</td><td>${esc(c.status)}</td><td>${c.input_tokens != null ? `${c.input_tokens} / ${c.output_tokens}` : c.characters ? `${c.characters} chars` : c.audio_seconds ? `${c.audio_seconds}s audio` : ""}</td><td>${(c.ms / 1000).toFixed(1)}s</td><td>${usd(c.cost)}</td></tr>`).join("") || `<tr><td colspan="9" class="muted">No calls yet.</td></tr>`}</table></div>
    </div>`;
  $("#refresh").onclick = show;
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
  const turns = (list, them) => list.map((t) => `<div class="msg ${t.role === "student" ? "me" : ""}"><div class="bubble"><b>${t.role === "student" ? esc(d.andrew_id) : them}:</b> ${esc(t.text)}${(t.revealed || []).length ? ` <span class="found">fact: ${esc(t.revealed.join(", "))}</span>` : ""}</div></div>`).join("");
  let box = document.querySelector("#runbox");
  if (!box) { box = document.createElement("div"); box.id = "runbox"; box.className = "card"; document.querySelector("#dash").prepend(box); }
  box.innerHTML = `<div class="foot" style="margin-top:0"><h3>Conversations: ${esc(d.andrew_id)} (${esc(d.course || "")}, ${esc(d.phase)})</h3><button class="btn small ghost" id="closerun">Close</button></div>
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
