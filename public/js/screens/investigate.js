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
  $("#main").innerHTML = `<div class="page">${missionCard()}<div class="grid2">
    <div class="stack">
      <div class="card" id="leads">
        <div class="step-label">Step 1 · Get the numbers</div>
        <div class="memo-head">${avatar("ingrid", 48)}<div><h3>Talk to my people</h3><p class="muted small" style="margin:0">Ingrid Larsen, board chair. Each person has a number you need for your Q1 plan.</p></div></div>
        ${leadsHtml()}
      </div>
      <div class="folder" id="folder"></div>
      <div class="card" id="plan"></div>
    </div>
    <div class="stack">
      <div class="card" id="people"><h3>People you can interview</h3>${S.characters.map(personHtml).join("")}</div>
      <div class="card" id="notebook"><h3>What I know</h3>${notebookHtml()}</div>
    </div></div></div>`;
  bindPeople();
  folder();
  planCard(ratedAll);
  const firstVisit = !V.chats || !Object.keys(V.chats).length;
  if (!invGuided && firstVisit) { invGuided = true; coachTour("investigate", {}, pointToFirstLead); }
}

/** After the tour: scroll up and point a big animated arrow at the first open lead. */
let placeLeadPointer = null;   // the pointer's resize handler, kept so a redraw can take the old one off

function pointToFirstLead() {
  $$(".bigpoint").forEach((e) => e.remove());
  if (placeLeadPointer) { window.removeEventListener("resize", placeLeadPointer); placeLeadPointer = null; }
  const lead = V.leads.find((l) => !l.done);
  if (!lead) return;
  window.scrollTo({ top: 0, behavior: "smooth" });
  setTimeout(() => {
    const btn = $(`#leads [data-talk="${lead.to}"]`);
    if (!btn) return;
    const who = firstName(char(lead.to).name);
    const el = document.createElement("div");
    el.className = "bigpoint";
    el.innerHTML = `<svg class="bp-arrow" viewBox="0 0 120 80" aria-hidden="true"><path d="M112 40 H28" stroke="#c41230" stroke-width="12" stroke-linecap="round"/><path d="M50 12 L12 40 L50 68" fill="none" stroke="#c41230" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></svg>
      <div class="bp-text"><b>Ingrid has some contacts for you to interview.</b><span>Start with ${esc(who)}. Click <em>Talk to ${esc(who)}</em>.</span></div>`;
    document.body.append(el);
    const place = () => {   // just right of the button, vertically centered on it
      const b = btn.getBoundingClientRect();
      el.style.top = b.top + window.scrollY + b.height / 2 - el.offsetHeight / 2 + "px";
      el.style.left = b.right + window.scrollX + 8 + "px";
    };
    place(); placeLeadPointer = place; window.addEventListener("resize", place);
    btn.classList.add("glow");
    const clear = () => { el.remove(); btn.classList.remove("glow"); window.removeEventListener("resize", place); };
    $$("[data-talk]").forEach((b) => b.addEventListener("click", clear, { once: true }));
  }, 450);   // after the smooth scroll to the top has mostly finished
}

/** The four Q1 decisions in plain words: what you choose and what it costs you. */
const Q1_DECISIONS = [
  ["How cautious the cars are", "When a car isn't sure whether a shape in the fog is a person, does it slow down and ask a remote operator to check? "
    + "More cautious means more real people get a human check (the city wants 95%), but also many more false alarms for your team. You set this with a slider, called the flag threshold."],
  ["How many operators to staff", "Every check needs an operator. Too few, and cars wait, and some block lanes (the city allows 10 a night). Every operator costs money."],
  ["Whether to upgrade our sensor suite", "Adding radar or lidar to every car helps it tell people from steam and shadows, so you get the same safety with fewer false alarms. "
    + "(Labeling your own fog footage to retrain the cameras is a smaller, cheaper option.) Upgrades cost money and work from next quarter."],
  ["Whether to run on fog nights", "Pausing avoids the risk but loses fares. Pausing in Q4 limits the permit to clear weather."],
];

/** How many of a lead's facts are already in the notebook. */
const foundSecrets = (l) => l.secrets.filter((id) => (V.notebook || []).includes(id)).length;

/** " (1 of 2 found)" while a lead is part done. */
const partial = (l) => { const n = foundSecrets(l); return n ? ` (${n} of ${l.secrets.length} found)` : ""; };

/** The goal of this screen: the four Q1 decisions and whether the student has the number for each. */
function missionCard() {
  const leads = V.leads.filter((l) => l.quarter === 0);
  const found = leads.filter((l) => l.done).length;
  const items = leads.map((l) => `<li class="${l.done ? "done" : ""}"><span class="tick">${l.done ? "✓" : ""}</span>
      <span><b>${esc(S.levers[l.informs].label)}</b><small>${l.done ? "Found" : `Ask ${esc(firstName(char(l.to).name))}${partial(l)}`}</small></span></li>`).join("");
  return `<div class="mission card">
    <div><div class="step-label">Your first decision</div><h2>Plan Q1: winter, nine fog nights</h2>
      <p>Soon you'll set four things for Q1. Each one trades something off:</p>
      <dl class="decisions">${Q1_DECISIONS.map(([name, what]) => `<div><dt>${name}</dt><dd>${what}</dd></div>`).join("")}</dl>
      <p class="small muted" style="margin-top:10px">Get the numbers first, check the claims your board is quoting, then make your plan.</p></div>
    <div class="ready"><div class="ready-top"><b>Ready for Q1</b><span>${found} of ${leads.length} numbers</span></div>
      <div class="ready-bar"><i style="width:${(found / Math.max(leads.length, 1)) * 100}%"></i></div><ul>${items}</ul></div></div>`;
}

/** One of Ingrid's leads: who to talk to, what to find out, and which decision it informs. */
function leadHtml(l) {
  const first = firstName(char(l.to).name);
  const found = foundSecrets(l);
  const missing = l.secrets.filter((id) => !(V.notebook || []).includes(id)).map((id) => FACT_HINTS[id] || "the rest").join(" and ");
  const progress = found ? `<span class="chip unknown">${found} of ${l.secrets.length} found · still ask about ${esc(missing)}</span>`
                         : `Informs: ${esc(S.levers[l.informs].label)}`;
  return `<div class="lead">${avatar(l.to, 48)}<div><div>${esc(l.ask)}</div><div class="why">${progress}</div></div>
    <button class="btn small dark" data-talk="${l.to}">Talk to ${esc(first)}</button></div>`;
}

/** Short names for what's still missing from a lead ("operator cost"). */
const FACT_HINTS = {
  op_capacity: "team capacity", op_cost: "operator cost", check_cost: "the cost of a check", sensor_effect: "false alarms by sensor", pause_cost: "the cost of pausing",
  board_criteria: "how the board judges you", radar_price: "radar prices", lidar_price_drop: "lidar prices", audit_method: "the audit",
  incident_undercount: "incident reports", lidar_downtime: "retrofit downtime", label_data: "labeling", pause_rule: "pausing in Q4",
};

/** Ingrid's list: open leads in full; finished ones collapse to a single "done" line. */
function leadsHtml() {
  const open = V.leads.filter((l) => !l.done), done = V.leads.filter((l) => l.done);
  const doneLine = done.length ? `<div class="leads-done">Done ✓ ${done.map((l) => `${avatar(l.to, 36)}<span>${esc(firstName(char(l.to).name))}</span>`).join("")}</div>` : "";
  return (open.map(leadHtml).join("") || `<p class="small">You've found every number Ingrid asked for. Check the claims below, then make your plan.</p>`) + doneLine;
}

/** Whether the student has said anything to this person yet (a greeting alone doesn't count). */
const talkedTo = (cid) => (V.chats?.[cid] || []).some((t) => t.role === "student");

/** Interview progress with one person: talked to them, facts found, and whether they still have something you need. */
function personStatus(cid) {
  const talked = talkedTo(cid);
  const facts = (V.notes || []).filter((n) => n.who === cid).length;
  const needed = V.leads.some((l) => l.to === cid && !l.done);
  const bits = [];
  if (talked) bits.push(`<span class="chip good">Talked ✓</span>`);
  if (facts) bits.push(`<span class="chip">${facts} fact${facts > 1 ? "s" : ""} found</span>`);
  if (needed) bits.push(`<span class="chip unknown">Has something you need</span>`);
  return bits.length ? `<div class="pstatus">${bits.join("")}</div>` : "";
}

/** One person you can interview, with their progress and an Interview button. */
const personHtml = (c) => `<div class="person">${avatar(c.id, 48)}<div class="who"><b>${esc(c.name)}</b><small>${esc(c.role)} · ${esc(c.org)}</small>${personStatus(c.id)}</div>
  <button class="btn small ghost" data-talk="${c.id}">${talkedTo(c.id) ? "Talk again" : "Interview"}</button></div>`;

/** Every "Talk to…" / "Interview" / "Ask…" button (data-talk) opens that conversation. */
function bindPeople(root = document) { $$("[data-talk]", root).forEach((b) => b.onclick = () => openDrawer({ kind: "character", id: b.dataset.talk })); }

/** "What I know": facts people told me, conclusions from them, and what I still need to find out. */
function notebookHtml() {
  const ins = V.insights || { conclusions: [], open_questions: [] };
  const facts = V.notes.length
    ? `<ul class="notebook">${V.notes.map((n) => `<li data-fact="${n.id}"><b>${esc(n.label)}</b> <span>(from ${esc(firstName(n.name))})</span><br>${esc(n.text)}</li>`).join("")}</ul>`
    : `<p class="muted small">Nothing yet. When someone tells you something useful, it's saved here, and any number appears on your decision screen.</p>`;
  const meaning = ins.conclusions.length
    ? `<ul class="conclusions">${ins.conclusions.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>`
    : `<p class="muted small">Conclusions appear here as you learn more. Two facts together usually tell you something neither does alone.</p>`;
  const todo = ins.open_questions.map((q) => `<li><span>${esc(q.question)}</span>
      <button class="linkish" data-talk="${q.who}">Ask ${esc(firstName(char(q.who).name))}</button></li>`).join("");
  return `<div class="wik-sec"><h4>What people told me</h4>${facts}</div>
    <div class="wik-sec"><h4>What that means</h4>${meaning}</div>
    ${todo ? `<div class="wik-sec"><h4>Still need to know</h4><ul class="todo">${todo}</ul></div>` : ""}`;
}

/** The three ratings a claim can get: [key, button label, one-line meaning]. */
const RATING_CHOICES = [["rely", "Rely on it", "Solid enough to plan with"], ["caution", "Use with caution", "Useful, but it hides something"],
                        ["set_aside", "Set aside", "It doesn't tell you what you need"]];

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
  const c = cards[idx];
  let pick = null;
  el.innerHTML = claimHtml(c, idx, cards.length);
  $$(".rate3 .tile", el).forEach((t) => t.onclick = () => { $$(".rate3 .tile", el).forEach((x) => x.classList.remove("on")); t.classList.add("on"); pick = t.dataset.r; });
  $("#rate").onclick = async () => {
    if (!pick) { $("#ferr").textContent = "Pick one of the three first."; return; }
    let r;
    try {
      r = await runApi(`/evidence/${c.id}`, { rating: pick, why: $("#why").value });
    } catch (e) {
      if ($("#ferr")) $("#ferr").textContent = e.message;   // e.g. the connection dropped: the student can try again
      return;
    }
    V.evidence[c.id] = { rating: pick };
    if (!el.isConnected) return;   // the screen was redrawn while saving; the next draw shows the next claim
    $("#rate").remove();
    el.insertAdjacentHTML("beforeend", claimFeedbackHtml(r, idx + 1 < cards.length));
    $("#nextcard").onclick = () => { folder(); planCard(cards.every((x) => V.evidence[x.id])); };
  };
}

/** One claim to judge: the claim, its fine print (the three questions), the rating tiles and a reason. */
function claimHtml(c, idx, total) {
  return `<div class="step-label">Step 2 · Check the claims your board is quoting</div><div class="count">Your turn · claim ${idx + 1} of ${total}</div>
    <div class="claim">${esc(c.title)}</div><div class="muted small">Source: ${esc(c.source)}</div>
    <div class="fineprint">
      <div><b>Who measured it?</b><span>${esc(c.who)}</span></div>
      <div><b>What does it count?</b><span>${esc(c.counts)}</span></div>
      <div><b>Under what conditions?</b><span>${esc(c.conditions)}</span></div>
    </div>
    <p class="decision-q">${esc(c.decision)}</p>
    <div class="rate3">${RATING_CHOICES.map(([k, l, h]) => `<button class="tile ${k}" data-r="${k}"><b>${l}</b><small>${h}</small></button>`).join("")}</div>
    <input type="text" id="why" placeholder="Why? One line" style="margin-top:10px">
    <div class="err" id="ferr"></div>
    <div class="foot" style="margin-top:6px"><span></span><button class="btn small" id="rate">Check my call</button></div>`;
}

/** The advisor's answer to the student's rating: agrees or not, and why. */
function claimFeedbackHtml(r, moreClaims) {
  const who = esc(firstName(char(r.advisor).name)), key = esc(r.key.replace("_", " "));
  return `<div class="feedback">${avatar(r.advisor, 48)}<div><b>${who} ${r.match ? "agrees" : "would say"}: ${key}.</b><p class="small" style="margin:4px 0 8px">${esc(r.note)}</p><button class="btn small dark" id="nextcard">${moreClaims ? "Next claim" : "Done"}</button></div></div>`;
}

/** Dana's worked example: three checks revealed one at a time, then her verdict. */
function folderExample(el) {
  const E = S.evidence_example, a = char(E.advisor);
  let step = 0;   // how many checks are open
  const draw = () => {
    el.innerHTML = `<div class="step-label">Step 2 · Check the claims your board is quoting</div><div class="count">Worked example</div>
      <div class="memo-head" style="margin-top:8px">${avatar(E.advisor, 48)}<div><b>${esc(a.name)} walks you through one</b><div class="small muted">Before you judge the claims in your folder, here's how Dana checks a famous one.</div></div></div>
      <div class="claim">"${esc(E.title)}"</div><div class="muted small">Source: ${esc(E.source)}</div>
      <div class="fineprint checks">${E.checks.map((c, k) => exampleCheckHtml(c, k, step)).join("")}</div>
      ${step >= E.checks.length ? exampleVerdictHtml(E) : ""}`;
    if ($("#reveal")) $("#reveal").onclick = () => { step++; draw(); };
    if ($("#yourturn")) $("#yourturn").onclick = () => { exampleSeen = true; folder(); };
  };
  draw();
}

/** One of Dana's checks: already open (before `step`), the one to open now, or still to come. */
function exampleCheckHtml(c, k, step) {
  if (k < step) return `<div class="open"><b>${esc(c.q)}</b><span>${esc(c.a)}</span><em>${esc(c.so)}</em></div>`;
  if (k === step) return `<div><b>${esc(c.q)}</b><button class="btn small dark" id="reveal">Check it</button></div>`;
  return `<div class="later"><b>${esc(c.q)}</b></div>`;
}

/** Dana's verdict after all three checks, and the hand-off to the student's four claims. */
function exampleVerdictHtml(E) {
  return `<div class="feedback">${avatar(E.advisor, 48)}<div><b>Dana's verdict: use with caution.</b><p class="small" style="margin:4px 0 8px">${esc(E.verdict_text)}</p>
        <p class="small" style="margin:0 0 8px">Now it's your turn. Ask the same three questions about each of the next four claims.</p><button class="btn small" id="yourturn">Judge the four claims</button></div></div>`;
}

/** The opening plan: the student's first move before Q1, with a reason the board will ask about. */
function planCard(ready) {
  const p = S.opening_plan;
  let pick = null;
  $("#plan").innerHTML = `<div class="step-label">Step 3 · Your opening plan</div><h3>What will you try first?</h3><p>${esc(p.prompt)}</p>
    <div class="tiles">${Object.entries(p.options).map(([k, l]) => `<button class="tile" data-p="${k}"><b>${esc(l)}</b></button>`).join("")}</div>
    <textarea id="pwhy" placeholder="Why? The board will ask." style="margin-top:10px"></textarea>
    <div class="err" id="perr"></div>
    <div class="foot"><span class="muted small">${ready ? "Ready when you are." : "Judge the four claims in your folder first."}</span><button class="btn ${ready ? "glow" : ""}" id="startq" ${ready ? "" : "disabled"}>Start Q1</button></div>`;
  $$("[data-p]").forEach((t) => t.onclick = () => { $$("[data-p]").forEach((x) => x.classList.remove("on")); t.classList.add("on"); pick = t.dataset.p; });
  $("#startq").onclick = async () => {
    if (!pick) { $("#perr").textContent = "Pick your opening move."; return; }
    const missing = V.leads.filter((l) => !l.done).length;
    if (missing && !confirmInline(`You still have ${missing} open lead${missing > 1 ? "s" : ""}. Those numbers will show as unknown. Start anyway?`)) return;
    try {
      V = await runApi("/plan", { choice: pick, why: $("#pwhy").value });
      if ($("#plan")) route();   // skip if the student left (Save & exit) while it saved
    } catch (e) {
      if ($("#perr")) $("#perr").textContent = e.message;
    }
  };
}

/** An inline "are you sure?" (no browser dialogs): returns true on the second click. */
function confirmInline(msg) {
  if (confirmArmed) { confirmArmed = false; return true; }
  confirmArmed = true;
  $("#perr").textContent = msg + " Click again to start.";
  return false;
}
