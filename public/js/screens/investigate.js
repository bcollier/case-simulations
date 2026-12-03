/**
 * Investigation: Ingrid's leads, the people to interview, the notebook, the briefing folder
 * (worked example, then four claims), and the opening plan.
 *
 * Interviews happen in the side panel (js/drawer.js). Facts the student uncovers land in the
 * notebook and unlock numbers on the decision screen.
 */
"use strict";

let invGuided = false;      // the guide runs once per visit
let exampleSeen = false;    // the worked example comes before the four claims
let confirmArmed = false;   // "start anyway?" needs a second click

/** Show the investigation screen. */
function investigate() {
  header("investigate");
  const ratedAll = S.evidence.every((c) => V.evidence?.[c.id]);
  $("#main").innerHTML = `<div class="page"><div class="grid2">
    <div class="stack">
      <div class="card" id="leads">
        <div class="memo-head">${avatar("ingrid", 48)}<div><h3>Before Q1: talk to my people</h3><p class="muted small" style="margin:0">Ingrid Larsen, board chair. Each lead unlocks numbers you'll need on your decision screen.</p></div></div>
        ${V.leads.map(leadHtml).join("")}
      </div>
      <div class="folder" id="folder"></div>
      <div class="card" id="plan"></div>
    </div>
    <div class="stack">
      <div class="card" id="people"><h3>People you can interview</h3>${S.characters.map(personHtml).join("")}</div>
      <div class="card" id="notebook"><h3>Your notebook</h3>${notebookHtml()}</div>
    </div></div></div>`;
  bindPeople();
  folder();
  planCard(ratedAll);
  const firstVisit = !V.chats || !Object.keys(V.chats).length;
  if (!invGuided && firstVisit) { invGuided = true; coach(investigationSteps(), pointToFirstLead); }
}

/** The guided tour of the investigation screen. */
function investigationSteps() {
  return [
    { target: "#leads", text: "Start here. Ingrid has listed who you should talk to and what to ask them. When someone tells you a number, it shows up on your decision screen.", next: "Next" },
    { target: "#notebook", text: "This is your notebook. When someone tells you something useful, it's saved here automatically, and any number appears on your decision screen. Until you find a number, the decision screen shows a question mark and who to ask.", next: "Next" },
    { target: "#people", text: "Click Interview to talk to anyone on the list. You can type, listen to their answers, or talk out loud. Ask specific questions, because people won't volunteer everything they know.", next: "Next" },
    { target: "#folder", text: "Your board gave you a folder of claims about self-driving cars. Dana will walk you through one famous claim first, showing how to check who measured it, what it counts and under what conditions. Then you'll judge four on your own.", next: "Next" },
    { target: "#mentorBtn", text: "If you get stuck, click here to ask your mentor, Sam. Sam knows how the game works and can help you figure out what to do next.", next: "Let's go" },
  ];
}

/** After the tour: scroll up and point a big animated arrow at the first open lead. */
function pointToFirstLead() {
  $$(".bigpoint").forEach((e) => e.remove());
  const lead = V.leads.find((l) => !l.done);
  if (!lead) return;
  window.scrollTo({ top: 0, behavior: "smooth" });
  setTimeout(() => {
    const btn = $(`#leads [data-talk="${lead.to}"]`);
    if (!btn) return;
    const r = btn.getBoundingClientRect(), who = char(lead.to).name.split(" ")[0];
    const el = document.createElement("div");
    el.className = "bigpoint";
    el.innerHTML = `<svg class="bp-arrow" viewBox="0 0 120 80" aria-hidden="true"><path d="M112 40 H28" stroke="#c41230" stroke-width="12" stroke-linecap="round"/><path d="M50 12 L12 40 L50 68" fill="none" stroke="#c41230" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></svg>
      <div class="bp-text"><b>Ingrid has some contacts for you to interview.</b><span>Start with ${esc(who)}. Click <em>Talk to ${esc(who)}</em>.</span></div>`;
    document.body.append(el);
    const place = () => {
      const b = btn.getBoundingClientRect();
      el.style.top = b.top + window.scrollY + b.height / 2 - el.offsetHeight / 2 + "px";
      el.style.left = b.right + window.scrollX + 8 + "px";
    };
    place(); window.addEventListener("resize", place);
    btn.classList.add("glow");
    const clear = () => { el.remove(); btn.classList.remove("glow"); };
    $$("[data-talk]").forEach((b) => b.addEventListener("click", clear, { once: true }));
  }, 450);
}
/** One of Ingrid's leads: who to talk to, what to find out, and which decision it informs. */
function leadHtml(l) {
  const c = char(l.to);
  return `<div class="lead ${l.done ? "done" : ""}">${avatar(l.to, 48)}<div><div>${esc(l.ask)}</div><div class="why">${l.done ? "Found ✓" : `Informs: ${esc(S.levers[l.informs].label)}`}</div></div>
    ${l.done ? `<span class="chip good">Done</span>` : `<button class="btn small dark" data-talk="${l.to}">Talk to ${esc(c.name.split(" ")[0])}</button>`}</div>`;
}
const personHtml = (c) => `<div class="person">${avatar(c.id, 48)}<div class="who"><b>${esc(c.name)}</b><small>${esc(c.role)} · ${esc(c.org)}</small></div><button class="btn small ghost" data-talk="${c.id}">Interview</button></div>`;
function bindPeople(root = document) { $$("[data-talk]", root).forEach((b) => b.onclick = () => openDrawer({ kind: "character", id: b.dataset.talk })); }
/** Facts the student has uncovered, or what the notebook is for if it's empty. */
function notebookHtml() {
  if (!V.notes.length) return `<p class="muted small">Empty for now. When someone tells you something useful in an interview, it's saved here, and any number they give you appears on your decision screen. Numbers you haven't found show as question marks.</p>`;
  return `<ul class="notebook">${V.notes.map((n) => `<li><b>${esc(n.label)}</b> <span>(from ${esc(n.name.split(" ")[0])})</span><br>${esc(n.text)}</li>`).join("")}</ul>`;
}
/** The briefing folder: the worked example first, then one claim at a time, then a summary. */
function folder() {
  const el = $("#folder"), cards = S.evidence;
  const started = cards.some((c) => V.evidence?.[c.id]);
  if (!started && !exampleSeen) return folderExample(el);
  const idx = cards.findIndex((c) => !V.evidence?.[c.id]);
  if (idx < 0) {
    el.innerHTML = `<h3>Briefing folder</h3><p>You've judged all four claims.</p>${cards.map((c) => `<div class="small">• ${esc(c.title)}: <b>${esc(V.evidence[c.id].rating.replace("_", " "))}</b></div>`).join("")}`;
    return;
  }
  const c = cards[idx]; let pick = null;
  el.innerHTML = `<div class="count">Briefing folder · your turn · claim ${idx + 1} of ${cards.length}</div>
    <div class="claim">${esc(c.title)}</div><div class="muted small">Source: ${esc(c.source)}</div>
    <div class="fineprint">
      <div><b>Who measured it?</b><span>${esc(c.who)}</span></div>
      <div><b>What does it count?</b><span>${esc(c.counts)}</span></div>
      <div><b>Under what conditions?</b><span>${esc(c.conditions)}</span></div>
    </div>
    <p class="small" style="margin:12px 0 8px">Would you base a decision about fog nights on this?</p>
    <div class="rate3">${[["rely", "Rely on it", "Solid for this decision"], ["caution", "Use with caution", "Useful, but it hides something"], ["set_aside", "Set aside", "Doesn't fit this decision"]].map(([k, l, h]) => `<button class="tile ${k}" data-r="${k}"><b>${l}</b><small>${h}</small></button>`).join("")}</div>
    <input type="text" id="why" placeholder="Why? One line" style="margin-top:10px">
    <div class="err" id="ferr"></div>
    <div class="foot" style="margin-top:6px"><span></span><button class="btn small" id="rate">Check my call</button></div>`;
  $$(".rate3 .tile", el).forEach((t) => t.onclick = () => { $$(".rate3 .tile", el).forEach((x) => x.classList.remove("on")); t.classList.add("on"); pick = t.dataset.r; });
  $("#rate").onclick = async () => {
    if (!pick) { $("#ferr").textContent = "Pick one of the three first."; return; }
    const r = await runApi(`/evidence/${c.id}`, { rating: pick, why: $("#why").value });
    V.evidence[c.id] = { rating: pick };
    const a = char(r.advisor);
    $("#rate").remove();
    el.insertAdjacentHTML("beforeend", `<div class="feedback">${avatar(r.advisor, 48)}<div><b>${r.match ? `${esc(a.name.split(" ")[0])} agrees: ${esc(r.key.replace("_", " "))}.` : `${esc(a.name.split(" ")[0])} would say: ${esc(r.key.replace("_", " "))}.`}</b><p class="small" style="margin:4px 0 8px">${esc(r.note)}</p><button class="btn small dark" id="nextcard">${idx + 1 < cards.length ? "Next claim" : "Done"}</button></div></div>`);
    $("#nextcard").onclick = () => { folder(); planCard(cards.every((x) => V.evidence[x.id])); };
  };
}
/** Dana's worked example: three checks revealed one at a time, then her verdict. */
function folderExample(el) {
  const E = S.evidence_example, a = char(E.advisor);
  let step = 0;
  const draw = () => {
    el.innerHTML = `<div class="count">Briefing folder · worked example</div>
      <div class="memo-head" style="margin-top:8px">${avatar(E.advisor, 48)}<div><b>${esc(a.name)} walks you through one</b><div class="small muted">Before you judge the claims in your folder, here's how Dana checks a famous one.</div></div></div>
      <div class="claim">"${esc(E.title)}"</div><div class="muted small">Source: ${esc(E.source)}</div>
      <div class="fineprint checks">${E.checks.map((c, k) => k < step ? `<div class="open"><b>${esc(c.q)}</b><span>${esc(c.a)}</span><em>${esc(c.so)}</em></div>` : k === step ? `<div><b>${esc(c.q)}</b><button class="btn small dark" id="reveal">Check it</button></div>` : `<div class="later"><b>${esc(c.q)}</b></div>`).join("")}</div>
      ${step >= E.checks.length ? `<div class="feedback">${avatar(E.advisor, 48)}<div><b>Dana's verdict: use with caution.</b><p class="small" style="margin:4px 0 8px">${esc(E.verdict_text)}</p>
        <p class="small" style="margin:0 0 8px">Now it's your turn. Ask the same three questions about each of the next four claims.</p><button class="btn small" id="yourturn">Judge the four claims</button></div></div>` : ""}`;
    if ($("#reveal")) $("#reveal").onclick = () => { step++; draw(); };
    if ($("#yourturn")) $("#yourturn").onclick = () => { exampleSeen = true; folder(); };
  };
  draw();
}
/** The opening plan: the student's first move before Q1, with a reason the board will ask about. */
function planCard(ready) {
  const p = S.opening_plan; let pick = null;
  $("#plan").innerHTML = `<h3>Your opening plan</h3><p>${esc(p.prompt)}</p>
    <div class="tiles">${Object.entries(p.options).map(([k, l]) => `<button class="tile" data-p="${k}"><b>${esc(l)}</b></button>`).join("")}</div>
    <textarea id="pwhy" placeholder="Why? The board will ask." style="margin-top:10px"></textarea>
    <div class="err" id="perr"></div>
    <div class="foot"><span class="muted small">${ready ? "Ready when you are." : "Judge the four claims in your folder first."}</span><button class="btn ${ready ? "glow" : ""}" id="startq" ${ready ? "" : "disabled"}>Start Q1</button></div>`;
  $$("[data-p]").forEach((t) => t.onclick = () => { $$("[data-p]").forEach((x) => x.classList.remove("on")); t.classList.add("on"); pick = t.dataset.p; });
  $("#startq").onclick = async () => {
    if (!pick) { $("#perr").textContent = "Pick your opening move."; return; }
    const missing = V.leads.filter((l) => !l.done).length;
    if (missing && !confirmInline(`You still have ${missing} open lead${missing > 1 ? "s" : ""}. Those numbers will show as unknown. Start anyway?`)) return;
    try { V = await runApi("/plan", { choice: pick, why: $("#pwhy").value }); route(); } catch (e) { $("#perr").textContent = e.message; }
  };
}
/** An inline "are you sure?" (no browser dialogs): returns true on the second click. */
function confirmInline(msg) {
  if (confirmArmed) { confirmArmed = false; return true; }
  confirmArmed = true; $("#perr").textContent = msg + " Click again to start.";
  return false;
}
