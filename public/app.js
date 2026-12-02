// The Fog Line: An AI Strategy Simulation. Plain JS, no libraries.
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const money = (n) => (n < 0 ? "−" : "") + "$" + (Math.abs(n) >= 1e6 ? (Math.abs(n) / 1e6).toFixed(2) + "M" : Math.round(Math.abs(n) / 1000) + "K");
const pct = (x) => (x == null ? "?" : Math.round(x * 100) + "%");
const TITLE = "The Fog Line: An AI Strategy Simulation";

let S = null, V = null;          // scenario, run view
let drawerState = null;          // {kind: "people"|"character"|"mentor", id}
let voiceMode = "text";          // text | listen | talk
try { voiceMode = localStorage.getItem("fog_mode") || "text"; } catch (e) {}

async function api(path, body, opts = {}) {
  const r = await fetch(path, body === undefined ? opts : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), ...opts });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}
const runApi = (p, body) => api(`/api/runs/${V.id}${p}`, body);
function saveId(id) { try { localStorage.setItem("fogline_run2", id); } catch (e) {} }
function loadId() { try { return localStorage.getItem("fogline_run2"); } catch (e) { return null; } }
const char = (id) => S.characters.find((c) => c.id === id);
const initials = (n) => n.split(" ").map((w) => w[0]).join("").slice(0, 2);
const avatar = (id, size = 48) => {
  if (id === "mentor") return `<span class="av s${size}" style="background:var(--amber);color:#2b1a00">Sam</span>`;
  const c = char(id); return `<span class="av s${size} ${id}">${esc(initials(c.name))}<img src="/img/${c.avatar}" alt=""></span>`;
};
// Missing avatar photos fall back to initials (CSP blocks inline onerror).
document.addEventListener("error", (e) => { if (e.target.tagName === "IMG" && e.target.closest(".av")) e.target.remove(); }, true);

// ---------- header ----------
const ROAD = [["story", "Intro"], ["pre", "Warm-up"], ["briefing", "Practice"], ["investigate", "Investigate"], ["q1", "Q1"], ["q2", "Q2"], ["q3", "Q3"], ["q4", "Q4"], ["debrief", "Audit"], ["post", "Check"], ["final", "Done"]];
function header(now) {
  $("#bar").hidden = false;
  $(".brand span").innerHTML = `The Fog Line<small>An AI Strategy Simulation</small>`;
  const idx = ROAD.findIndex((r) => r[0] === now);
  $("#road").innerHTML = ROAD.map((r, i) => `<li class="${i < idx ? "done" : i === idx ? "now" : ""}" title="${r[1]}">${r[1]}</li>`).join("");
  const st = V?.state;
  const showStats = V && ["investigate", "quarter", "debrief", "post", "final"].includes(V.phase);
  $("#gauges").innerHTML = showStats ? [
    ["icon-cash.svg", "Cash", money(st.cash)], ["icon-permit.svg", "City trust", Math.round(st.city_trust)],
    ["icon-riders.svg", "Riders", st.rider_rating.toFixed(1) + "★"], ["icon-team.svg", "Team", st.team]]
    .map(([i, l, v]) => `<div class="gauge"><img src="/img/${i}" alt=""><span>${l}<b class="num">${v}</b></span></div>`).join("") : "";
  $("#peopleBtn").hidden = !(V && ["investigate", "quarter"].includes(V.phase));
  mentorButton(V && !["story"].includes(V.phase));
}

// ---------- boot / routing ----------
async function boot() {
  S = await api("/api/scenario");
  const id = new URLSearchParams(location.search).get("run") || loadId();
  if (id) { try { V = await api(`/api/runs/${id}`); } catch (e) { V = null; } }
  $("#peopleBtn").onclick = () => openDrawer({ kind: "people" });
  $("#scrim").onclick = closeDrawer;
  route();
}
function route() {
  window.scrollTo(0, 0); clearCoach();
  if (!V) return welcome();
  ({ story, pre: () => check("pre"), briefing: practice, investigate, quarter: decision, debrief: debriefView, post: () => check("post"), final: finalView })[V.phase]();
}

// ---------- welcome ----------
function welcome() {
  $("#bar").hidden = true; mentorButton(false);
  $("#main").innerHTML = `
  <section class="hero"><div class="hero-in">
    <img class="logo" src="/img/logo-light.svg" alt="Confluence Mobility">
    <h1>The Fog Line</h1>
    <div class="subtitle">An AI Strategy Simulation</div>
    <p class="lede">Run a robotaxi company through a Pittsburgh winter, and decide how cautious your cars should be when they can't see.</p>
    <form class="signin" id="signin">
      <div class="row">
        <div><label class="field" for="aid">Andrew ID</label><input id="aid" type="text" autocomplete="username" placeholder="e.g. jdoe" required></div>
        <div><label class="field" for="course">Course</label><input id="course" type="text" placeholder="e.g. 45-884"></div>
      </div>
      <div class="err" id="err"></div>
      <button class="btn" type="submit">Start the simulation</button>
      <p class="small muted" style="margin:12px 0 0">Your Andrew ID appears on your final screen and your instructor's report. It is never sent to the AI.</p>
    </form>
    <div class="facts"><span>About 40 minutes</span><span>Single player</span><span>Best on a laptop</span></div>
  </div></section>`;
  $("#signin").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const r = await api("/api/runs", { andrew_id: $("#aid").value, course: $("#course").value });
      saveId(r.id); V = await api(`/api/runs/${r.id}`); route();
    } catch (err) { $("#err").textContent = err.message; }
  };
}

// ---------- animated intro ----------
const SCENES = [
  { art: "hero-bridge.svg", kicker: "Pittsburgh, 6:12 a.m.", line: "River fog rolls over the Monongahela. Three rivers, hundreds of bridges, and river fog on many winter nights." },
  { art: "car-vision.svg", contain: true, kicker: "Confluence Mobility", line: "A startup running 140 driverless taxis across the city. Cameras only, like Tesla. Cheap to scale." },
  { art: "hero-bridge.svg", kicker: "This morning, on the Hot Metal Bridge", line: "A car saw a shape in the fog. It wasn't sure it was a hazard, so it kept going. It was a cyclist." },
  { art: "remote-ops.svg", contain: true, kicker: "0.8 seconds", line: "A remote-assist operator watching the feed stopped the car just in time. Nobody was hurt. This time." },
  { art: "icon-permit.svg", contain: true, kicker: "The city wants answers", line: "Your operating permit is up for renewal in a year. On fog nights, cars must flag 95% of real hazards, without jamming the streets." },
  { avatar: "ingrid", kicker: "Ingrid Larsen, board chair", line: "\"You're our new Head of Autonomy. Four quarters. Keep the permit, keep the cash, keep our riders. Talk to my people before you decide anything.\"" },
];
function story() {
  header("story");
  let i = 0, timer = null;
  $("#main").innerHTML = `<section class="intro" id="intro">
    <div class="fogA"></div><div class="fogB"></div>
    <div class="scene" id="scene"></div>
    <div class="intro-ui"><div class="dots" id="dots">${SCENES.map(() => "<span></span>").join("")}</div>
      <div><button class="btn ghost small" id="skip">Skip intro</button> <button class="btn" id="next">Next</button></div></div>
  </section>`;
  const show = () => {
    const s = SCENES[i];
    $("#scene").innerHTML = `<div class="scene-in">
      <div class="scene-art ${s.contain ? "contain" : ""}">${s.avatar ? avatar(s.avatar, 72).replace("s72", "s72 big") : `<img src="/img/${s.art}" alt="">`}</div>
      <div class="scene-txt"><div class="kicker">${esc(s.kicker)}</div><p>${esc(s.line)}</p></div></div>`;
    $$("#dots span").forEach((d, k) => d.className = k < i ? "done" : k === i ? "now" : "");
    $("#next").textContent = i === SCENES.length - 1 ? "Take the 4-minute warm-up" : "Next";
    clearTimeout(timer);
    if (i < SCENES.length - 1) timer = setTimeout(() => { i++; show(); }, 7000);
  };
  const finish = async () => { clearTimeout(timer); V = await runApi("/phase", { to: "pre" }); route(); };
  $("#next").onclick = () => (i < SCENES.length - 1 ? (i++, show()) : finish());
  $("#skip").onclick = finish;
  show();
}

// ---------- pre/post check ----------
function check(which) {
  header(which === "pre" ? "pre" : "post");
  const items = which === "pre" ? S.pre : S.post;
  const answers = {};
  $("#main").innerHTML = `<div class="page" style="max-width:860px">
    <div class="card">
      <h2>${which === "pre" ? "Warm-up: five quick questions" : "Last step: the same kind of questions"}</h2>
      <p class="muted">Not graded. ${which === "pre" ? "We ask similar ones at the end to see what the simulation taught you. Guess if you're not sure." : "Compare with your warm-up: these show what you learned."}</p>
      ${items.map((it, n) => qHtml(it, n, items.length)).join("")}
      <div class="err" id="err"></div>
      <div class="foot"><span class="muted small">${items.length} questions</span><button class="btn" id="submit">${which === "pre" ? "Start the practice round" : "See my final screen"}</button></div>
    </div></div>`;
  $$(".tile[data-q]").forEach((t) => t.onclick = () => {
    $$(`.tile[data-q="${t.dataset.q}"]`).forEach((x) => x.classList.remove("on")); t.classList.add("on"); answers[t.dataset.q] = Number(t.dataset.v);
  });
  $("#submit").onclick = async () => {
    for (const it of items) {
      if (it.kind === "numbers") answers[it.id] = Object.fromEntries(it.fields.map((f) => [f, $(`#${it.id}_${f}`).value]));
      else if (it.kind === "sort") answers[it.id] = it.statements.map((_, i) => $(`#${it.id}_${i}`).value);
      else if (it.kind === "text") answers[it.id] = $(`#${it.id}`).value;
    }
    try { V = await runApi(`/${which}`, { answers }); route(); } catch (e) { $("#err").textContent = e.message; }
  };
}
function qHtml(it, n, total) {
  let body = "";
  if (it.kind === "numbers") body = `<div class="nums">${it.fields.map((f) => `<label>${f[0].toUpperCase() + f.slice(1)}<input id="${it.id}_${f}" type="number" step="0.01" min="0" max="1" placeholder="0.00"></label>`).join("")}</div>`;
  else if (it.kind === "choice") body = `<div class="tiles">${it.options.map((o, i) => `<button type="button" class="tile" data-q="${it.id}" data-v="${i}">${esc(o)}</button>`).join("")}</div>`;
  else if (it.kind === "sort") body = it.statements.map((s, i) => `<div class="sortrow"><select id="${it.id}_${i}"><option value="">Stage…</option>${it.stages.map((g) => `<option>${g}</option>`).join("")}</select><span>${esc(s)}</span></div>`).join("");
  else body = `<textarea id="${it.id}" placeholder="3–4 sentences"></textarea>`;
  return `<div class="q"><div class="small muted">Question ${n + 1} of ${total}</div><div class="prompt">${esc(it.prompt)}</div>${body}</div>`;
}

// ---------- detector math (practice round, client side) ----------
const erf = (x) => { const t = 1 / (1 + 0.3275911 * Math.abs(x)); const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x); return x >= 0 ? y : -y; };
const Phi = (x) => 0.5 * (1 + erf(x / Math.SQRT2));
const cut = (t) => -0.5 + 4 * t;
function practiceNight(dprime, t, team, cap) {
  const H = 40, L = 480, rec = 1 - Phi(cut(t) - dprime), fpr = 1 - Phi(cut(t));
  const tp = H * rec, fp = L * fpr, flags = tp + fp;
  return { recall: rec, precision: tp / Math.max(flags, 1e-9), tp, fp, fn: H - tp, flags, capacity: team * cap, stalls: Math.max(0, flags - team * cap) };
}
function distSvg(dprime, t, opts = {}) {
  const W = 620, rowH = 92, pad = 34, xs = [...Array(121).keys()].map((i) => i / 120), X = (x) => pad + x * (W - pad - 10);
  const pdf = (z) => Math.exp(-z * z / 2);
  const row = (y0, f, color, label, count) => {
    const pts = xs.map((x) => [X(x), y0 + rowH - f(x) * (rowH - 14)]);
    const area = (filter) => { const p = pts.filter((_, i) => filter(xs[i])); return p.length ? `M${p[0][0]},${y0 + rowH} ` + p.map((q) => `L${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ") + ` L${p.at(-1)[0]},${y0 + rowH} Z` : ""; };
    return `<path d="${area((x) => x <= t)}" fill="${color}" opacity=".16"/><path d="${area((x) => x >= t)}" fill="${color}" opacity=".75"/>
      <path d="${"M" + pts.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" L")}" fill="none" stroke="${color}" stroke-width="2.5"/>
      <line x1="${pad}" x2="${W - 10}" y1="${y0 + rowH}" y2="${y0 + rowH}" stroke="#cfd8e3"/>
      <text x="${pad}" y="${y0 + 14}" font-size="13" font-weight="700" fill="#1b1f2a">${label}</text>
      <text x="${W - 10}" y="${y0 + 14}" font-size="13" text-anchor="end" fill="#1b1f2a">${count}</text>`;
  };
  const n = practiceNight(dprime, t, 1, 1);
  return `<svg viewBox="0 0 ${W} ${rowH * 2 + 54}" role="img" aria-label="Score distributions with your threshold">
    ${row(4, (x) => pdf(cut(x) - dprime), "#2a9d8f", "Real hazards (40 a night)", `flagged ${Math.round(n.tp)} of 40`)}
    ${row(rowH + 18, (x) => pdf(cut(x)), "#9aa6b8", "Harmless look-alikes: steam, signs, shadows (480 a night)", `flagged ${Math.round(n.fp)} of 480`)}
    <line x1="${X(t)}" x2="${X(t)}" y1="0" y2="${rowH * 2 + 24}" stroke="#f4a62a" stroke-width="3"/>
    <rect x="${X(t) - 46}" y="${rowH * 2 + 26}" width="92" height="24" rx="12" fill="#14213d"/>
    <text x="${X(t)}" y="${rowH * 2 + 43}" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">threshold ${t.toFixed(2)}</text>
    <text x="${pad}" y="${rowH * 2 + 43}" font-size="12" fill="#5b6577">← flags more</text>
    <text x="${W - 10}" y="${rowH * 2 + 43}" font-size="12" fill="#5b6577" text-anchor="end">flags less →</text>
    ${opts.note ? `<text x="${X(t) + 8}" y="${rowH + 6}" font-size="12" fill="#6b4100">everything right of the line gets flagged</text>` : ""}</svg>`;
}

// ---------- practice round (with coach marks) ----------
function practice() {
  header("briefing");
  const P = { t: 0.55, team: 4, d: 2.0, cap: 25, sensor: false };
  $("#main").innerHTML = `<div class="page">
    <div class="practice-head"><div><h2>Practice night</h2><p class="muted">One foggy night, no consequences. Learn how your car decides, then go find the real numbers.</p></div>
      <span class="chip unknown">Practice numbers: your team's real capacity comes from Marco</span></div>
    <div class="grid2">
      <div class="card">
        <div class="dist" id="dist"></div>
        <input class="slider" id="t" type="range" min="0" max="1" step="0.01" value="${P.t}" aria-label="Threshold">
        <div class="slider-ends"><span>Low threshold: flag almost anything</span><span>High: flag only when sure</span></div>
        <div class="pm" style="margin-top:14px"><span class="chip">Sensors in practice:</span>
          <button class="btn small ghost" id="cam" aria-pressed="true">Cameras only</button><button class="btn small ghost" id="better" aria-pressed="false">Better sensor</button></div>
      </div>
      <div class="stack">
        <div class="card readout" id="readout"></div>
        <div class="card"><h4>Practice team</h4><div class="stepper"><button id="minus" aria-label="Fewer operators">−</button><span class="n num" id="team">${P.team}</span><button id="plus" aria-label="More operators">+</button><span class="muted small">operators × ${P.cap} flags each</span></div></div>
      </div>
    </div>
    <div class="card" style="margin-top:22px">
      <h3>Your five levers each quarter</h3>
      <p class="muted">Each lever changes a different part of the AI system, the Prediction Machines loop: data → prediction → judgment → action → outcome.</p>
      <div class="levers">${Object.entries(S.levers).map(([k, l]) => `<div class="lever"><img src="/img/${l.icon}" alt=""><b>${esc(l.label)}</b><span class="chip ${l.stage}">${l.stage}</span><p class="small" style="margin-top:8px">${esc(l.help)}</p></div>`).join("")}</div>
      <div class="foot"><span class="muted">The board judges your year on the permit, cash and rider rating.</span><button class="btn" id="go" disabled>Start the investigation</button></div>
    </div></div>`;
  const draw = () => {
    const n = practiceNight(P.d, P.t, P.team, P.cap);
    $("#dist").innerHTML = distSvg(P.d, P.t, { note: true });
    $("#team").textContent = P.team;
    $("#readout").innerHTML = `
      <div class="stat ${n.recall >= 0.95 ? "good" : "bad"}"><div class="v num">${pct(n.recall)}</div>of real hazards flagged (recall). Permit needs 95%.</div>
      <div class="stat"><div class="v num">${pct(n.precision)}</div>of flags are real hazards (precision)</div>
      <div class="stat ${n.stalls > 10 ? "bad" : "good"}"><div class="v num">${Math.round(n.stalls)}</div>stalled cars a night: ${Math.round(n.flags)} flags, team answers ${n.capacity}. Permit allows 10.</div>`;
    return n;
  };
  const steps = [
    { target: "#dist", text: "This is one fog night. Green: 40 real hazards. Gray: 480 harmless look-alikes. Every shape to the right of the amber line gets flagged to a remote operator.", next: "Got it" },
    { target: "#t", text: "Drag the threshold left until you flag at least 95% of real hazards. That's the city's safety rule.", until: () => practiceNight(P.d, P.t, P.team, P.cap).recall >= 0.95 },
    { target: "#readout", text: "You met the safety rule, but look at the gray shapes you're flagging now. Your team can't answer them all, and every unanswered flag is a car stopped in its lane.", next: "I see the stalls" },
    { target: "#plus", text: "Add operators until stalls drop to 10 or fewer. That works, but each operator costs real money every quarter.", until: () => practiceNight(P.d, P.t, P.team, P.cap).stalls <= 10 },
    { target: "#better", text: "Now try a better sensor. The look-alikes separate from real hazards, so you keep 95% with far fewer false alarms. A threshold moves you along the curve; sensors move the curve.", until: () => P.sensor },
    { target: "#go", text: "That's the whole game: a catch-rate floor, a team that can drown in false alarms, and levers that cost money. Real numbers come from the people you'll interview next.", next: null },
  ];
  const t = $("#t");
  t.oninput = () => { P.t = Number(t.value); draw(); coachCheck(); };
  $("#minus").onclick = () => { P.team = Math.max(1, P.team - 1); draw(); coachCheck(); };
  $("#plus").onclick = () => { P.team = Math.min(15, P.team + 1); draw(); coachCheck(); };
  $("#cam").onclick = () => { P.d = 2.0; P.sensor = false; $("#cam").setAttribute("aria-pressed", "true"); $("#better").setAttribute("aria-pressed", "false"); draw(); };
  $("#better").onclick = () => { P.d = 2.7; P.sensor = true; $("#better").setAttribute("aria-pressed", "true"); $("#cam").setAttribute("aria-pressed", "false"); draw(); coachCheck(); };
  $("#go").onclick = async () => { V = await runApi("/phase", { to: "investigate" }); route(); };
  draw();
  coach(steps, () => { $("#go").disabled = false; $("#go").classList.add("glow"); });
}

// ---------- coach marks ----------
let COACH = null;
function clearCoach() { $$(".coach, .coach-ring").forEach((e) => e.remove()); $$(".glow").forEach((e) => e.classList.remove("glow")); if (COACH) COACH.dead = true; COACH = null; }
function coach(steps, done) {
  clearCoach();
  COACH = { steps, i: 0, done, dead: false };
  showCoach();
}
function showCoach() {
  $$(".coach, .coach-ring").forEach((e) => e.remove());
  if (!COACH || COACH.dead) return;
  const s = COACH.steps[COACH.i];
  if (!s) { const d = COACH.done; COACH = null; d && d(); return; }
  const el = $(s.target); if (!el) return;
  el.scrollIntoView({ block: "center", behavior: "smooth" });
  const box = document.createElement("div");
  box.className = "coach";
  box.innerHTML = `<div class="coach-step">Step ${COACH.i + 1} of ${COACH.steps.length}</div><p>${esc(s.text)}</p>${s.next ? `<button class="btn small" id="coachNext">${esc(s.next)}</button>` : s.until ? `<span class="coach-wait">Try it now</span>` : `<button class="btn small" id="coachNext">Close</button>`}`;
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
  window.onresize = place;
  const nx = $("#coachNext"); if (nx) nx.onclick = () => { COACH.i++; showCoach(); };
}
function coachCheck() {
  if (!COACH) return;
  const s = COACH.steps[COACH.i];
  if (s && s.until && s.until()) { COACH.i++; setTimeout(showCoach, 250); }
}

// ---------- investigation ----------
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
      <div class="card"><h3>Your notebook</h3>${notebookHtml()}</div>
    </div></div></div>`;
  bindPeople();
  folder();
  planCard(ratedAll);
  if (!V.chats || !Object.keys(V.chats).length) coach([
    { target: "#leads", text: "Start here. Ingrid tells you who to talk to and what to ask. Each answer unlocks a number on your decision screen.", next: "Next" },
    { target: "#people", text: "Click Interview to talk with anyone. Type, listen, or speak: pick the mode at the top of the conversation. Ask precise questions; people don't volunteer everything.", next: "Next" },
    { target: "#folder", text: "Your briefing folder has five claims. Decide which ones you can rely on. You'll see how an expert reads each one.", next: "Next" },
    { target: "#mentorBtn", text: "Stuck? Ask your mentor, Sam, any time. Sam knows how the game works and will coach your next step.", next: "Let's go" },
  ]);
}
function leadHtml(l) {
  const c = char(l.to);
  return `<div class="lead ${l.done ? "done" : ""}">${avatar(l.to, 48)}<div><div>${esc(l.ask)}</div><div class="why">${l.done ? "Found ✓" : `Informs: ${esc(S.levers[l.informs].label)}`}</div></div>
    ${l.done ? `<span class="chip good">Done</span>` : `<button class="btn small dark" data-talk="${l.to}">Talk to ${esc(c.name.split(" ")[0])}</button>`}</div>`;
}
const personHtml = (c) => `<div class="person">${avatar(c.id, 48)}<div class="who"><b>${esc(c.name)}</b><small>${esc(c.role)} · ${esc(c.org)}</small></div><button class="btn small ghost" data-talk="${c.id}">Interview</button></div>`;
function bindPeople(root = document) { $$("[data-talk]", root).forEach((b) => b.onclick = () => openDrawer({ kind: "character", id: b.dataset.talk })); }
function notebookHtml() {
  if (!V.notes.length) return `<p class="muted small">Facts you learn in interviews land here, and the numbers appear on your decision screen.</p>`;
  return `<ul class="notebook">${V.notes.map((n) => `<li><span>${esc(n.name.split(" ")[0])}:</span> ${esc(n.text)}</li>`).join("")}</ul>`;
}
function folder() {
  const cards = S.evidence, idx = cards.findIndex((c) => !V.evidence?.[c.id]);
  const el = $("#folder");
  if (idx < 0) {
    el.innerHTML = `<h3>Briefing folder</h3><p>All five claims rated.</p>${cards.map((c) => `<div class="small">• ${esc(c.title)}: <b>${esc(V.evidence[c.id].rating.replace("_", " "))}</b></div>`).join("")}`;
    return;
  }
  const c = cards[idx]; let pick = null;
  el.innerHTML = `<div class="count">Briefing folder · claim ${idx + 1} of ${cards.length}</div>
    <div class="claim">${esc(c.title)}</div><div class="muted small">Source: ${esc(c.source)}</div>
    <p class="small" style="margin:12px 0 8px">Your board will act on numbers like this. Ask: who measured it, what exactly does it count, and under what conditions?</p>
    <div class="rate3">${[["rely", "Rely on it"], ["caution", "Use with caution"], ["set_aside", "Set aside"]].map(([k, l]) => `<button class="tile ${k}" data-r="${k}"><b>${l}</b></button>`).join("")}</div>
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
    el.insertAdjacentHTML("beforeend", `<div class="feedback">${avatar(r.advisor, 48)}<div><b>${r.match ? "Same call as " : "Here's how "}${esc(a.name.split(" ")[0])}${r.match ? "" : " reads it"}: ${esc(r.key.replace("_", " "))}</b><p class="small" style="margin:4px 0 8px">${esc(r.note)}</p><button class="btn small dark" id="nextcard">${idx + 1 < cards.length ? "Next claim" : "Done"}</button></div></div>`);
    $("#nextcard").onclick = () => { folder(); planCard(cards.every((x) => V.evidence[x.id])); };
  };
}
function planCard(ready) {
  const p = S.opening_plan; let pick = null;
  $("#plan").innerHTML = `<h3>Your opening plan</h3><p>${esc(p.prompt)}</p>
    <div class="tiles">${Object.entries(p.options).map(([k, l]) => `<button class="tile" data-p="${k}"><b>${esc(l)}</b></button>`).join("")}</div>
    <textarea id="pwhy" placeholder="Why? The board will ask." style="margin-top:10px"></textarea>
    <div class="err" id="perr"></div>
    <div class="foot"><span class="muted small">${ready ? "Ready when you are." : "Rate all five claims first."}</span><button class="btn ${ready ? "glow" : ""}" id="startq" ${ready ? "" : "disabled"}>Start Q1</button></div>`;
  $$("[data-p]").forEach((t) => t.onclick = () => { $$("[data-p]").forEach((x) => x.classList.remove("on")); t.classList.add("on"); pick = t.dataset.p; });
  $("#startq").onclick = async () => {
    if (!pick) { $("#perr").textContent = "Pick your opening move."; return; }
    const missing = V.leads.filter((l) => !l.done).length;
    if (missing && !confirmInline(`You still have ${missing} open lead${missing > 1 ? "s" : ""}. Those numbers will show as unknown. Start anyway?`)) return;
    try { V = await runApi("/plan", { choice: pick, why: $("#pwhy").value }); route(); } catch (e) { $("#perr").textContent = e.message; }
  };
}
let confirmArmed = false;
function confirmInline(msg) {
  if (confirmArmed) { confirmArmed = false; return true; }
  confirmArmed = true; $("#perr").textContent = msg + " Click again to start.";
  return false;
}

// ---------- quarter decision ----------
async function decision() {
  const qi = V.quarters.length, Q = S.quarters[qi], st = V.state, K = V.known;
  header(`q${qi + 1}`);
  const last = V.quarters.at(-1)?.decision;
  const D = { threshold: last?.threshold ?? 0.45, team: st.team, fog_service: last?.fog_service ?? "operate", invest: "none", measure: last?.measure ?? "incidents", main_lever: "", main_stage: "" };
  const qleads = V.leads.filter((l) => !l.done);
  $("#main").innerHTML = `<div class="page">
    <div class="qbanner"><div class="art" style="background-image:url(/img/${Q.image})"></div><div class="txt">
      <div class="kicker-dark">${esc(Q.season)} · ${Q.fog_nights} fog nights forecast</div><h2>${esc(Q.name)}</h2><p>${esc(Q.briefing)}</p>
      ${qleads.length ? `<div class="qleads">${qleads.map((l) => `<div class="qlead">${avatar(l.to, 36)}<span style="flex:1">${esc(l.ask)}</span><button class="btn small" data-talk="${l.to}">Talk</button></div>`).join("")}</div>` : ""}
    </div></div>
    <div class="grid2">
      <div class="stack">
        <div class="card decision" id="dThreshold"><h4><span><img src="/img/icon-threshold.svg" alt="">Flag threshold</span><span class="chip Judgment">Judgment</span></h4>
          <div class="dist" id="dist"></div>
          <input class="slider" id="t" type="range" min="0" max="1" step="0.01" value="${D.threshold}" aria-label="Flag threshold">
          <div class="slider-ends"><span>Flag almost anything</span><span>Flag only when sure</span></div></div>
        <div class="card" id="forecast"><h4>Forecast for one fog night</h4><div class="bars" id="bars"></div></div>
        <div class="card" id="curveCard"><h4>Your detector's curve</h4><div id="curve"></div></div>
      </div>
      <div class="stack">
        <div class="card decision" id="dTeam"><h4><span><img src="/img/icon-team.svg" alt="">Remote-assist team</span><span class="chip Action">Action</span></h4>
          <div class="stepper"><button id="minus" aria-label="Fewer operators">−</button><span class="n num" id="team">${D.team}</span><button id="plus" aria-label="More operators">+</button>
          <span class="small muted" id="teamcost"></span></div></div>
        <div class="card decision"><h4><span><img src="/img/icon-fog.svg" alt="">Fog-night service</span><span class="chip Judgment">Judgment</span></h4>
          <div class="tiles" id="svc">
            <button class="tile" data-k="operate"><b>Run on fog nights</b><small>Earn fares; take the fog risk.</small></button>
            <button class="tile" data-k="pause"><b>Pause on fog nights</b><small>${K.pause_per_car_night ? `Lose about ${money(K.pause_per_car_night * st.cars * Q.fog_nights)} in fares this quarter.` : `<span class="price unknown">Cost unknown: ask Ingrid</span>`}${K.pause_q4_clear_only && qi === 3 ? " Pausing now means a clear-weather-only permit." : ""}</small></button></div></div>
        <div class="card decision" id="dInvest"><h4><span><img src="/img/icon-invest.svg" alt="">Upgrade</span><span class="chip Prediction">Prediction</span></h4>
          <div class="tiles" id="inv">${Object.entries(S.investments).map(([k, v]) => `<button class="tile" data-k="${k}"><b>${esc(v.label)}</b><small>${esc(v.note)}</small>${priceTag(k, Q, st, K)}</button>`).join("")}</div></div>
        <div class="card decision" id="dMeasure"><h4><span><img src="/img/icon-measure.svg" alt="">How you measure misses</span><span class="chip Outcome">Outcome</span></h4>
          <div class="tiles" id="meas">${Object.entries(S.measures).map(([k, v]) => `<button class="tile" data-k="${k}"><b>${esc(v.label)}</b><small>${esc(v.note)}${k === "incidents" && K.incident_share ? ` Priya: reports catch about 1 in ${Math.round(1 / K.incident_share)} misses.` : ""}</small></button>`).join("")}</div></div>
        <div class="card" id="dNote"><h4>Note to the board</h4>
          <label class="field small" for="ml">Your main move this quarter</label>
          <select id="ml"><option value="">Choose…</option>${Object.entries(S.levers).map(([k, l]) => `<option value="${k}">${esc(l.label)}</option>`).join("")}</select>
          <label class="field small" for="ms" style="margin-top:10px">Which part of the AI system does it change?</label>
          <select id="ms"><option value="">Choose…</option>${S.stages.map((g) => `<option>${g}</option>`).join("")}</select>
          <textarea id="note" placeholder="What do you expect to happen, and why?" style="margin-top:10px"></textarea></div>
        <div class="card" id="spendCard"><h4>This quarter's spend, as far as you know</h4><table class="spend" id="spend"></table>
          <div class="err" id="err"></div><div class="foot"><span></span><button class="btn" id="go">Run ${esc(Q.name.split(" ")[0])}</button></div></div>
      </div>
    </div></div>`;
  bindPeople($("#main"));
  const curves = await runApi("/curves");
  const pickTiles = (id, key) => { $$(`#${id} .tile`).forEach((t) => { t.classList.toggle("on", t.dataset.k === D[key]); t.onclick = () => { D[key] = t.dataset.k; pickTiles(id, key); refresh(); }; }); };
  pickTiles("svc", "fog_service"); pickTiles("inv", "invest"); pickTiles("meas", "measure");
  let pv = null, tmr = null;
  const refresh = () => { clearTimeout(tmr); tmr = setTimeout(load, 60); renderSpend(); };
  const load = async () => { pv = await runApi(`/preview?threshold=${D.threshold}&team=${D.team}`); render(); coachCheck(); };
  const render = () => {
    const dp = { vision: 2.0, hybrid: 2.7, fusion: 3.4 }[st.stack] + 0.2 * Math.min(st.fog_data, 4);
    $("#dist").innerHTML = distSvg(dp, D.threshold).replace("Real hazards (40 a night)", `Real hazards (${Math.round(pv.hazards)} a night)`).replace("(480 a night)", `(${Math.round(pv.lookalikes)} a night)`).replace("of 40", `of ${Math.round(pv.hazards)}`).replace("of 480", `of ${Math.round(pv.lookalikes)}`);
    const op = D.fog_service === "operate";
    const capKnown = pv.capacity != null;
    $("#bars").innerHTML = !op ? `<p>You're pausing fog nights: no flags, no stalls, no fares on ${Q.fog_nights} nights.</p>` : `
      <div class="barrow"><div class="lbl"><span>Real hazards flagged (recall)</span><b class="num">${pct(pv.recall)}</b></div>
        <div class="track"><div class="fill ${pv.recall >= 0.95 ? "" : "bad"}" style="width:${pv.recall * 100}%"></div><div class="mark" style="left:95%"></div></div>
        <div class="sub">Permit line at 95%. ${pv.recall >= 0.95 ? "You meet the safety rule." : `About ${(pv.fn).toFixed(1)} real hazards a night go unflagged.`}</div></div>
      <div class="barrow"><div class="lbl"><span>Flags a night vs. what your team can answer</span><b class="num">${Math.round(pv.flags)}${capKnown ? ` / ${Math.round(pv.capacity)}` : " / ?"}</b></div>
        <div class="track"><div class="fill ${capKnown && pv.flags > pv.capacity ? "bad" : ""}" style="width:${Math.min(100, pv.flags / 3)}%"></div>${capKnown ? `<div class="mark" style="left:${Math.min(100, pv.capacity / 3)}%"></div>` : ""}</div>
        <div class="sub">Only ${pct(pv.precision)} of flags are real hazards (precision). ${capKnown ? (pv.stalls > 0.5 ? `<b style="color:var(--brick-ink)">About ${Math.round(pv.stalls)} stalled cars a night</b> (permit allows 10).` : "No stalls expected.") : `<span class="chip unknown">Team capacity unknown</span> <button class="linkish" data-talk="marco">Ask Marco</button>`}</div></div>
      ${capKnown && pv.operators_needed_at_permit ? `<div class="sub">To flag 95% on your current sensors, you'd need about <b>${Math.ceil(pv.operators_needed_at_permit)} operators</b>.</div>` : ""}`;
    bindPeople($("#bars"));
    $("#curve").innerHTML = curveSvg(curves, pv);
  };
  const t = $("#t"); t.oninput = () => { D.threshold = Number(t.value); refresh(); };
  $("#minus").onclick = () => { D.team = Math.max(0, D.team - 1); $("#team").textContent = D.team; refresh(); };
  $("#plus").onclick = () => { D.team = Math.min(20, D.team + 1); $("#team").textContent = D.team; refresh(); };
  const renderSpend = () => {
    const rows = [];
    rows.push(["Remote-assist team", K.operator_cost ? D.team * K.operator_cost : null, "marco"]);
    const up = D.invest === "none" ? 0 : D.invest === "fog_data" ? (D.fog_service === "operate" ? S.constants.label_cost : 0)
      : D.invest === "radar" ? (K.radar_per_car ? K.radar_per_car * st.cars : null) : (K.lidar_per_car ? K.lidar_per_car * st.cars : null);
    rows.push(["Upgrade", up, "kenji"]);
    rows.push(["Replay review", D.measure === "replay" ? S.constants.replay_cost : 0]);
    if (D.fog_service === "pause") rows.push(["Fares lost on fog nights", K.pause_per_car_night ? K.pause_per_car_night * st.cars * Q.fog_nights : null, "ingrid"]);
    const known = rows.every((r) => r[1] != null);
    $("#teamcost").textContent = K.operator_cost ? `${money(D.team * K.operator_cost)} this quarter` : "cost: ask Marco";
    $("#spend").innerHTML = rows.map(([l, v, who]) => `<tr><td>${l}</td><td>${v == null ? `<button class="linkish" data-talk="${who}">ask ${esc(char(who).name.split(" ")[0])}</button>` : money(v)}</td></tr>`).join("")
      + `<tr class="total"><td>Total you can see</td><td>${known ? "" : "≥ "}${money(rows.reduce((a, r) => a + (r[1] || 0), 0))}</td></tr>`;
    bindPeople($("#spend"));
  };
  $("#ml").onchange = () => { D.main_lever = $("#ml").value; coachCheck(); };
  $("#ms").onchange = () => { D.main_stage = $("#ms").value; coachCheck(); };
  $("#go").onclick = async () => {
    D.note = $("#note").value;
    if (!D.main_lever || !D.main_stage) { $("#err").textContent = "Name your main move and the part of the AI system it changes."; return; }
    $("#go").disabled = true;
    try { const r = await runApi("/quarter", D); V = r.view; results(r.quarter); }
    catch (e) { $("#err").textContent = e.message; $("#go").disabled = false; }
  };
  await load(); renderSpend();
  if (qi === 0) coach([
    { target: "#dThreshold", text: "Same picture as practice, now with your real fleet. Set your flag threshold.", next: "Next" },
    { target: "#forecast", text: "Read the forecast: are you above the 95% line? Can your team answer the flags? A question mark means you haven't found that number yet.", next: "Next" },
    { target: "#dTeam", text: "Size your remote-assist team to the flags you expect.", next: "Next" },
    { target: "#dInvest", text: "Upgrades raise the whole curve from next quarter. Check the price before you buy.", next: "Next" },
    { target: "#dNote", text: "Tell the board your main move, which part of the AI system it changes, and what you expect. The debrief will hold you to it.", until: () => D.main_lever && D.main_stage },
    { target: "#go", text: "Ready. Run the quarter and see what happens.", next: "Close" },
  ]);
}
function priceTag(k, Q, st, K) {
  if (k === "none") return "";
  if (k === "fog_data") return `<span class="price">${money(S.constants.label_cost)}${K.label_needs_fog ? " · only if you run on fog nights" : ""}</span>`;
  const per = k === "radar" ? K.radar_per_car : K.lidar_per_car;
  if (!per) return `<span class="price unknown">Price unknown: ask Kenji</span>`;
  return `<span class="price">${money(per * st.cars)} for the fleet${k === "lidar" && K.lidar_downtime ? " · a quarter of the fleet in the shop next quarter" : ""}</span>`;
}
function curveSvg(curves, pv) {
  const W = 520, H = 230, x = (r) => 40 + (r - 0.5) / 0.5 * (W - 60), y = (p) => 14 + (1 - p) * (H - 44);
  const path = (pts) => pts.filter((q) => q.recall >= 0.5).map((q, i) => `${i ? "L" : "M"}${x(q.recall).toFixed(1)},${y(q.precision).toFixed(1)}`).join(" ");
  const names = { vision: "cameras", hybrid: "+ radar", fusion: "+ lidar" };
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Precision-recall curve">
    <rect x="${x(0.95)}" y="14" width="${x(1) - x(0.95)}" height="${H - 44}" fill="#d5efeb"/>
    <text x="${x(0.95) - 4}" y="28" font-size="11" text-anchor="end" fill="#1f6f66">permit zone →</text>
    ${[0, 0.5, 1].map((p) => `<text x="8" y="${y(p) + 4}" font-size="11" fill="#5b6577">${p}</text><line x1="40" x2="${W - 20}" y1="${y(p)}" y2="${y(p)}" stroke="#eef2f6"/>`).join("")}
    ${(curves.compare || []).map((c) => `<path d="${path(c.points)}" fill="none" stroke="#9aa6b8" stroke-width="2" stroke-dasharray="6 5"/><text x="${x(0.6)}" y="${y(c.points.find((q) => q.recall < 0.62)?.precision ?? 0.9) - 6}" font-size="11" fill="#5b6577">${names[c.stack]}</text>`).join("")}
    <path d="${path(curves.current.points)}" fill="none" stroke="#14213d" stroke-width="3.5"/>
    ${pv ? `<circle cx="${x(Math.max(0.5, pv.recall))}" cy="${y(pv.precision)}" r="8" fill="#f4a62a" stroke="#14213d" stroke-width="2"/>` : ""}
    <text x="40" y="${H - 8}" font-size="11" fill="#5b6577">recall 50%</text><text x="${W - 20}" y="${H - 8}" font-size="11" fill="#5b6577" text-anchor="end">100%</text>
    <text x="${W / 2}" y="${H - 8}" font-size="11" fill="#5b6577" text-anchor="middle">↑ precision · → recall</text>
    ${curves.compare ? "" : `<text x="${W - 24}" y="${H - 52}" font-size="11" fill="#6b4100" text-anchor="end">Ask Dana how radar or lidar would shift this curve</text>`}
  </svg>`;
}

// ---------- quarter results ----------
function results(q) {
  const qi = V.quarters.length, r = q.results, c = r.counts, d = q.decision, replay = d.measure === "replay";
  header(`q${qi}`);
  const done = V.phase !== "quarter";
  const permit = (ok, label, unknownWhy) => `<div class="stat ${ok == null ? "unknown" : ok ? "good" : "bad"}"><div class="v">${ok == null ? "Unknown" : ok ? "Met" : "Broken"}</div>${label}${ok == null ? `<div class="small">${unknownWhy}</div>` : ""}</div>`;
  const cost = r.costs;
  $("#main").innerHTML = `<div class="page">
    <div class="qbanner"><div class="art" style="background-image:url(/img/${S.quarters[qi - 1].image})"></div><div class="txt"><div class="kicker-dark">${esc(q.name)} results</div><p class="event">${esc(S.quarters[qi - 1].event)}</p></div></div>
    <div class="grid2"><div class="stack">
      ${r.operated ? `<div class="card"><h3>Your detector on ${r.fog_nights} fog nights</h3>
        <div class="cm"><div></div><div class="h">Flagged</div><div class="h">Not flagged</div>
          <div class="r">Real hazard</div><div class="cell tp"><b class="num">${c.tp}</b>caught and handled</div><div class="cell fn"><b class="num">${c.fn == null ? "?" : c.fn}</b>${c.fn == null ? `never flagged: you only see the <b>${c.incidents}</b> that became close calls` : "never flagged"}</div>
          <div class="r">Harmless shape</div><div class="cell fp"><b class="num">${c.fp}</b>false alarms</div><div class="cell tn"><b class="num">${c.tn}</b>correctly ignored</div></div>
        <p class="small muted" style="margin-top:10px">Precision ${pct(r.precision)}: of every 10 flags, ${Math.round((r.precision || 0) * 10)} were real.${r.recall != null ? ` Recall ${pct(r.recall)}.` : " Recall unknown: you didn't review replays."}</p></div>` : ""}
      <div class="card"><h3>Permit check, as far as you can tell</h3><div class="permit-row">
        ${r.operated ? permit(r.permit.recall_ok, "Flag 95% of real hazards", "Incident reports can't show your catch rate.") : permit(true, "Flag 95% of real hazards (paused)")}
        ${permit(r.permit.stalls_ok, `No more than 10 stalls a night: you had about ${Math.round(r.per_night.stalls)}`)}</div></div>
      <div class="card"><h3>What drove this</h3>${r.notes.map((n) => `<p>${esc(n)}</p>`).join("")}</div>
    </div><div class="stack">
      <div class="card"><h3>Money this quarter</h3><table class="money">
        <tr><td>Fares</td><td class="pos">${money(r.revenue)}</td></tr>
        ${[["Fleet operations", cost.operations], ["Remote-assist team", cost.remote_team], ["Upgrade", cost.upgrade], ["Replay review", cost.replay_review], ["Close-call claims and investigations", cost.incidents]].filter((x) => x[1]).map(([l, v]) => `<tr><td>${l}</td><td class="neg">−${money(v)}</td></tr>`).join("")}
        <tr><td><b>Net</b></td><td class="${r.cash_change >= 0 ? "pos" : "neg"}">${money(r.cash_change)}</td></tr></table></div>
      <div class="card"><div class="readout">
        <div class="stat ${r.trust_change >= 0 ? "good" : "bad"}"><div class="v num">${Math.round(V.state.city_trust)}</div>City trust (${r.trust_change >= 0 ? "+" : ""}${r.trust_change})</div>
        <div class="stat ${r.rider_rating >= 4.4 ? "good" : "bad"}"><div class="v num">${r.rider_rating.toFixed(2)}★</div>Rider rating</div></div></div>
      <div class="card"><h4>You told the board</h4><p class="small">Main move: <b>${esc(S.levers[d.main_lever]?.label)}</b> (${esc(d.main_stage)}). ${esc(d.note) || "<i>No note.</i>"}</p>
        <div class="foot"><span></span><button class="btn glow" id="next">${done ? "Go to the city audit" : `Plan ${esc(S.quarters[qi].name)}`}</button></div></div>
    </div></div></div>`;
  $("#next").onclick = route;
}

// ---------- audit + debrief ----------
async function debriefView() {
  header("debrief");
  const a = V.audit;
  $("#main").innerHTML = `<div class="page"><div class="grid2">
    <div class="stack">
      <div class="outcome ${a.outcome}"><div class="kicker-dark" style="color:#ffe2a8">City of Pittsburgh permit audit</div><h2>${esc(a.label)}</h2><p style="margin:0">${esc(a.why)}</p></div>
      <div class="card"><h3>What you saw vs. what the audit found</h3>
        <table class="audit"><tr><th>Quarter</th><th>You measured</th><th>True catch rate</th><th>Stalls/night</th><th></th></tr>
        ${a.rows.map((r) => `<tr><td>${esc(r.name)}</td><td>${!r.operated ? "paused" : r.measure === "replay" ? pct(r.measured_recall) : `${r.incidents} close call${r.incidents === 1 ? "" : "s"}`}</td>
          <td><b>${r.operated ? pct(r.recall) : "—"}</b>${r.operated && r.fn_true ? ` <span class="small muted">(${r.fn_true} unflagged)</span>` : ""}</td><td>${Math.round(r.stalls_per_night)}</td><td>${r.ok ? `<span class="chip good">OK</span>` : `<span class="chip bad">Broke a rule</span>`}</td></tr>`).join("")}</table></div>
    </div>
    <div class="card"><div class="memo-head">${avatar("ingrid", 48)}<div><h3>The board debrief</h3><p class="muted small" style="margin:0">Ingrid and the board ask two questions and push back once on each. Answer in 2–4 sentences, using your numbers.</p></div></div>
      <div class="chat" id="turns"></div>
      <textarea id="ans" placeholder="Your answer" style="margin-top:12px"></textarea><div class="err" id="err"></div>
      <div class="foot"><span class="muted small" id="left"></span><button class="btn" id="send">Send answer</button></div></div>
  </div></div>`;
  const show = () => {
    const turns = V.debrief?.turns || [];
    $("#turns").innerHTML = turns.map((t) => t.role === "student" ? `<div class="msg me"><div class="bubble">${esc(t.text)}</div></div>` : `<div class="msg">${avatar("ingrid", 36)}<div class="bubble">${esc(t.text)}</div></div>`).join("") || `<p class="typing">The board is reading your year…</p>`;
    $("#turns").scrollTop = 1e6;
  };
  const step = async (answer) => {
    $("#send").disabled = true; $("#err").textContent = "";
    if (answer) { V.debrief = V.debrief || { turns: [] }; V.debrief.turns.push({ role: "student", text: answer }); show(); $("#turns").insertAdjacentHTML("beforeend", `<p class="typing">The board is thinking…</p>`); }
    try {
      const r = await runApi("/debrief", { answer }); V = r.view; show(); $("#ans").value = "";
      if (r.phase === "post") { $("#ans").hidden = true; $("#send").textContent = "Continue to the last check"; $("#send").onclick = route; $("#send").classList.add("glow"); }
    } catch (e) { $("#err").textContent = e.message; }
    $("#send").disabled = false;
  };
  $("#send").onclick = () => { const a = $("#ans").value.trim(); if (!a) { $("#err").textContent = "Write your answer first."; return; } step(a); };
  if (!(V.debrief?.turns || []).length) step(""); else show();
}

// ---------- final ----------
async function finalView() {
  header("final");
  const f = await runApi("/final");
  const labels = { 1: "Choose a threshold that meets a required recall at the lowest false-alarm load", 2: "Apply Prediction Machines to name what each decision changes", 3: "Decide when to move the curve instead of moving along it", 4: "Evaluate a metric by what it counts, and monitor it", 5: "Recommend and defend a deployment decision" };
  $("#main").innerHTML = `<div class="page"><div class="cert">
    <div class="cert-top"><div class="row"><div><img src="/img/logo-light.svg" alt="Confluence Mobility" style="width:220px"><h2 style="color:#fff;margin:14px 0 4px">${esc(TITLE)}</h2>
      <div style="color:#c6d1e3">${esc(f.andrew_id)} · ${esc(f.course)} · ${f.minutes} minutes</div></div>
      <div style="text-align:right"><div class="code">${esc(f.code)}</div><small style="color:#c6d1e3">Completion code</small></div></div></div>
    <div class="cert-body">
      <div class="kpi"><div class="muted small">Permit</div><div class="v">${esc(f.audit.label)}</div></div>
      <div class="kpi"><div class="muted small">Cash at year end</div><div class="v num">${money(f.state.cash)}</div></div>
      <div class="kpi"><div class="muted small">Rider rating · city trust</div><div class="v num">${f.state.rider_rating.toFixed(2)}★ · ${Math.round(f.state.city_trust)}</div></div>
      <div class="kpi"><div class="muted small">Hazards never flagged</div><div class="v num">${f.unflagged_true}</div><div class="small">You saw ${f.unflagged_seen} during the year</div></div>
      <div class="kpi"><div class="muted small">Stalled cars</div><div class="v num">${f.stalls}</div></div>
      <div class="kpi"><div class="muted small">Facts uncovered in interviews</div><div class="v num">${f.facts_found} of ${f.facts_total}</div></div>
      <div style="grid-column:1 / 3"><h4>Learning objectives</h4><ul class="objs">${Object.entries(f.objectives).map(([k, v]) => `<li>${esc(labels[k])}: <span class="chip ${v === "shown" ? "good" : v === "partly" ? "unknown" : ""}">${v}</span></li>`).join("")}</ul></div>
      <div><h4>The board's verdict</h4><p class="small">${esc(f.verdict || "")}</p></div>
      <div class="canvas-note">Screenshot this page and upload it to Canvas for your participation point.</div>
    </div></div></div>`;
}

// ---------- drawer: people, interviews, mentor ----------
function openDrawer(state) {
  drawerState = state; renderDrawer();
  $("#drawer").classList.add("open"); $("#drawer").setAttribute("aria-hidden", "false"); $("#scrim").hidden = false;
}
function closeDrawer() {
  stopRecording(); drawerState = null;
  $("#drawer").classList.remove("open"); $("#drawer").setAttribute("aria-hidden", "true"); $("#scrim").hidden = true;
  if (V && (V.phase === "investigate")) investigate();
}
function renderDrawer() {
  const D = $("#drawer"), st = drawerState;
  if (!st) return;
  if (st.kind === "people") {
    D.innerHTML = `<div class="dhead"><span></span><div><b>People</b><small>Who knows what you need?</small></div><button class="x" id="dx" aria-label="Close">×</button></div>
      <div class="dbody">${S.characters.map(personHtml).join("")}<h4 style="margin-top:18px">Open leads</h4>${V.leads.filter((l) => !l.done).map((l) => `<p class="small">${avatar(l.to, 36)} ${esc(l.ask)}</p>`).join("") || `<p class="small muted">None. Nice work.</p>`}</div>`;
    $("#dx").onclick = closeDrawer; bindPeople(D); return;
  }
  const isMentor = st.kind === "mentor";
  const c = isMentor ? { name: "Sam, your mentor", role: "Knows how the game works", org: "" } : char(st.id);
  const turns = isMentor ? (V.mentor || []) : (V.chats?.[st.id] || []);
  const voiceOK = !isMentor && S.voice_enabled && c.voice;
  const mode = voiceOK ? voiceMode : "text";
  const lead = !isMentor && V.leads.find((l) => l.to === st.id && !l.done);
  D.innerHTML = `<div class="dhead">${avatar(isMentor ? "mentor" : c.id, 72)}<div><b style="font-family:var(--display);font-size:20px">${esc(c.name)}</b><small>${esc(c.role)}${c.org ? " · " + esc(c.org) : ""}</small></div><button class="x" id="dx" aria-label="Close">×</button></div>
    ${isMentor ? "" : `<div class="modes" role="tablist">${[["text", "Type"], ["listen", "Type + listen"], ["talk", "Talk"]].map(([k, l]) => `<button data-mode="${k}" class="${mode === k ? "on" : ""}" ${voiceOK || k === "text" ? "" : "disabled title='Voice is not set up yet'"}>${l}</button>`).join("")}</div>`}
    <div class="dbody"><div class="dhint">${isMentor ? "Ask what to do next, what a number means, or how to think about a decision. Sam coaches; you decide." : lead ? `Your lead: ${esc(lead.ask)}` : "Ask precise questions. People share what they know when you ask about it directly."}</div>
      <div class="chat" id="dchat">${turns.map((t) => turnHtml(t, isMentor ? "mentor" : st.id, turns.indexOf(t))).join("")}</div></div>
    <div class="dfoot">${mode === "talk" ? `<button class="mic" id="mic">Tap to talk</button><div class="small muted" style="margin-top:8px">Your audio is transcribed by ElevenLabs. Tap again to send.</div>`
      : `<div class="row"><textarea id="dmsg" placeholder="${isMentor ? "Ask Sam…" : `Ask ${esc(c.name.split(" ")[0])}…`}"></textarea><button class="btn" id="dsend">Send</button></div>`}<div class="err" id="derr"></div></div>`;
  $("#dx").onclick = closeDrawer;
  $$("[data-mode]", D).forEach((b) => b.onclick = () => { if (b.disabled) return; voiceMode = b.dataset.mode; try { localStorage.setItem("fog_mode", voiceMode); } catch (e) {} renderDrawer(); });
  $$("[data-play]", D).forEach((b) => b.onclick = () => playTurn(st.id, Number(b.dataset.play)));
  $("#dchat").scrollTop = 1e6; $(".dbody", D).scrollTop = 1e6;
  if (mode === "talk") $("#mic").onclick = toggleRecording;
  else {
    const send = () => { const m = $("#dmsg").value.trim(); if (m) sendMessage(m); };
    $("#dsend").onclick = send;
    $("#dmsg").onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } };
    $("#dmsg").focus();
  }
}
function turnHtml(t, who, i) {
  if (t.role === "student") return `<div class="msg me"><div class="bubble">${esc(t.text)}</div></div>`;
  const found = (t.revealed || []).length ? `<span class="found">New fact for your notebook ✓</span>` : "";
  const play = who !== "mentor" && S.voice_enabled && char(who)?.voice ? `<button class="play" data-play="${i}">▶ Play</button>` : "";
  return `<div class="msg">${avatar(who, 36)}<div class="bubble">${esc(t.text)}${play}${found}</div></div>`;
}
async function sendMessage(msg) {
  const st = drawerState, isMentor = st.kind === "mentor";
  const chat = $("#dchat");
  chat.insertAdjacentHTML("beforeend", `<div class="msg me"><div class="bubble">${esc(msg)}</div></div><p class="typing" id="typing">${isMentor ? "Sam" : esc(char(st.id).name.split(" ")[0])} is ${isMentor ? "thinking" : "answering"}…</p>`);
  $(".dbody").scrollTop = 1e6;
  const box = $("#dmsg"); if (box) { box.value = ""; box.disabled = true; }
  try {
    if (isMentor) {
      const r = await runApi("/mentor", { message: msg, screen: screenSummary() });
      V.mentor = [...(V.mentor || []), { role: "student", text: msg }, { role: "mentor", text: r.reply }];
      renderDrawer();
    } else {
      const r = await runApi(`/chat/${st.id}`, { message: msg });
      V = r.view; renderDrawer();
      if (voiceMode !== "text" && S.voice_enabled && char(st.id).voice) playTurn(st.id, r.index);
      if (r.revealed.length && V.phase === "quarter") toast("New number unlocked on your decision screen.");
    }
  } catch (e) { $("#typing")?.remove(); $("#derr").textContent = e.message; if (box) box.disabled = false; }
}
function screenSummary() {
  const q = V.quarters.length;
  return `${V.phase}${V.phase === "quarter" ? ` (planning Q${q + 1})` : ""}; open leads: ${V.leads.filter((l) => !l.done).length}; folder cards rated: ${Object.keys(V.evidence || {}).length}`;
}
let audioEl = null;
function playTurn(cid, i) {
  if (audioEl) audioEl.pause();
  audioEl = new Audio(`/api/runs/${V.id}/chat/${cid}/audio?i=${i}`);
  audioEl.play().catch(() => { const e = $("#derr"); if (e) e.textContent = "Couldn't play audio. Check your sound, or switch to Type."; });
}
let rec = null, chunks = [];
async function toggleRecording() {
  const btn = $("#mic");
  if (rec && rec.state === "recording") { rec.stop(); btn.textContent = "Transcribing…"; btn.classList.remove("rec"); btn.disabled = true; return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    chunks = []; rec = new MediaRecorder(stream);
    rec.ondataavailable = (e) => chunks.push(e.data);
    rec.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(chunks, { type: rec.mimeType || "audio/webm" });
      try {
        const r = await fetch(`/api/runs/${V.id}/stt`, { method: "POST", headers: { "Content-Type": blob.type }, body: blob });
        const j = await r.json(); if (!r.ok) throw new Error(j.detail || "Transcription failed");
        if (j.text) await sendMessage(j.text); else { $("#derr").textContent = "I didn't catch that. Try again."; renderDrawer(); }
      } catch (e) { $("#derr").textContent = e.message; const b = $("#mic"); if (b) { b.disabled = false; b.textContent = "Tap to talk"; } }
    };
    rec.start(); btn.textContent = "Listening… tap to send"; btn.classList.add("rec");
    if (audioEl) audioEl.pause();
  } catch (e) { $("#derr").textContent = "Microphone blocked. Allow it in your browser, or switch to Type."; }
}
function stopRecording() { try { if (rec && rec.state === "recording") rec.stop(); } catch (e) {} }

function mentorButton(show) {
  let b = $("#mentorBtn");
  if (!show) { if (b) b.remove(); return; }
  if (!b) {
    b = document.createElement("button"); b.id = "mentorBtn"; b.className = "mentor-btn";
    b.innerHTML = `<span class="av s36" style="background:var(--amber);color:#2b1a00">Sam</span> Ask my mentor`;
    b.onclick = () => openDrawer({ kind: "mentor" });
    document.body.append(b);
  }
}
function toast(msg) {
  const t = document.createElement("div"); t.className = "toast"; t.textContent = msg; document.body.append(t);
  setTimeout(() => t.remove(), 3200);
}

boot().catch((e) => { $("#main").innerHTML = `<div class="page"><div class="card err">Could not load: ${esc(e.message)}</div></div>`; });
