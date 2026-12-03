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
  if (id === "mentor") return `<span class="av s${size} sam">S<img src="/img/avatar-sam.jpg" alt=""></span>`;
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
// The intro is Ingrid talking to you: face, voice (recorded once with ElevenLabs, see
// scripts/make_narration.py) and live captions. Without recorded audio, captions play at speaking pace.
let INTRO = null;
async function loadIntro() {
  if (INTRO) return INTRO;
  INTRO = await api("/intro.json");
  try { INTRO.audio = await api("/audio/intro-manifest.json"); } catch (e) { INTRO.audio = null; }
  return INTRO;
}
let soundChecked = false;
function soundCheck() {
  header("story");
  let sound = true, talk = false;
  $("#main").innerHTML = `<section class="intro setup"><div class="fogA"></div><div class="fogB"></div>
    <div class="setup-card">
      <img class="setup-icon" src="/img/icon-team.svg" alt="">
      <h2>Before we start</h2>
      <p>This game is best played with <b>sound on</b>. Your boss and your team talk to you, so <b>headphones</b> are a good idea.</p>
      <div class="setup-q">Sound</div>
      <div class="tiles two" id="snd">
        <button class="tile on" data-v="on"><b>Sound on</b><small>Hear the characters' voices, with captions.</small></button>
        <button class="tile" data-v="off"><b>Sound off</b><small>Captions only.</small></button></div>
      <div class="setup-q">When you talk to people in the game</div>
      <div class="tiles two" id="mode">
        <button class="tile on" data-v="type"><b>I'll type</b><small>Good for a library or anywhere quiet.</small></button>
        <button class="tile" data-v="talk"><b>I'll talk out loud</b><small>Uses your microphone. Your words appear as text.</small></button></div>
      <p class="small muted" style="margin-top:10px">You can switch any time inside a conversation.</p>
      <div class="foot"><span></span><button class="btn" id="go">Start</button></div>
    </div></section>`;
  const pick = (id, set) => $$(`#${id} .tile`).forEach((t) => t.onclick = () => { $$(`#${id} .tile`).forEach((x) => x.classList.remove("on")); t.classList.add("on"); set(t.dataset.v); });
  pick("snd", (v) => { sound = v === "on"; });
  pick("mode", (v) => { talk = v === "talk"; });
  $("#go").onclick = () => {
    voiceMode = talk ? "talk" : sound ? "listen" : "text";
    try { localStorage.setItem("fog_mode", voiceMode); localStorage.setItem("fog_intro_muted", sound ? "0" : "1"); } catch (e) {}
    soundChecked = true;
    story();
  };
}
async function story() {
  if (!soundChecked) return soundCheck();
  header("story");
  const I = await loadIntro(), N = I.scenes.length, who = char(I.speaker);
  let muted = false; try { muted = localStorage.getItem("fog_intro_muted") === "1"; } catch (e) {}
  let i = 0, paused = false, words = [], audio = null, raf = 0, clock = 0, last = 0, advanceAt = null;
  $("#main").innerHTML = `<section class="intro" id="intro">
    <div class="fogA"></div><div class="fogB"></div>
    <div class="intro-stage">
      <div class="speaker">${avatar(who.id, 72).replace("s72", "s72 big")}<div class="speaker-name"><b>${esc(who.name)}</b><span>${esc(who.role.split(",")[0])}, ${esc(who.org)}</span></div></div>
      <div class="slide" id="slide"></div>
    </div>
    <ol class="chips" id="chips">${I.scenes.map((sc, k) => `<li><button data-k="${k}">${esc(sc.chip)}</button></li>`).join("")}</ol>
    <p class="captions" id="captions" aria-live="polite"></p>
    <div class="intro-btns">
      <button class="btn ghost small" id="skip">Skip intro</button>
      <span class="spacer"></span>
      <button class="btn ghost small" id="back">Back</button>
      <button class="btn ghost small" id="pause" aria-pressed="false">Pause</button>
      ${I.audio ? `<button class="btn ghost small" id="mute" aria-pressed="${muted}">${muted ? "Sound off" : "Sound on"}</button>` : ""}
      <button class="btn" id="next">Next</button>
    </div>
    <div class="tap" id="tap" hidden><button class="btn" id="tapbtn">Play with sound</button></div>
  </section>`;
  const stop = () => { cancelAnimationFrame(raf); if (audio) { audio.pause(); audio = null; } };
  const go = (k) => { stop(); i = Math.max(0, Math.min(N - 1, k)); show(); };
  const render = (t) => {   // t = seconds into the scene
    $$("#captions span").forEach((sp, k) => sp.classList.toggle("said", words[k].s <= t));
  };
  const tick = () => {
    const now = performance.now();
    if (!paused) clock += (now - last) / 1000;
    last = now;
    const t = audio ? audio.currentTime : clock;
    render(t);
    const end = words.length ? words[words.length - 1].e : 0;
    if (!paused && i < N - 1 && t >= end + 0.9 && (!audio || audio.ended || audio.paused)) { go(i + 1); return; }
    raf = requestAnimationFrame(tick);
  };
  const show = async () => {
    const sc = I.scenes[i];
    $("#slide").innerHTML = sc.avatar ? `<div class="slide-card"><img src="/img/logo.svg" alt="Confluence Mobility" style="width:60%"></div>`
      : `<div class="slide-art ${sc.contain ? "contain" : ""}"><img src="/img/${sc.art}" alt=""></div>`;
    $$("#chips li").forEach((li, k) => li.className = k < i ? "done" : k === i ? "now" : "");
    $("#back").disabled = i === 0;
    $("#next").textContent = i === N - 1 ? "Start the warm-up" : "Next";
    words = null;
    if (I.audio) { try { words = (await api(`/audio/intro-${i}.json`)).words; } catch (e) { words = null; } }
    if (!words) {   // no recording: pace the captions at about 3.3 words a second
      let t = 0.3; words = sc.line.split(" ").map((w) => { const s0 = t; t += 0.18 + w.length * 0.035; return { w, s: s0, e: t }; });
    }
    $("#captions").innerHTML = words.map((w) => `<span>${esc(w.w)}</span>`).join(" ");
    clock = 0; last = performance.now();
    $(".speaker").classList.toggle("talking", !paused);
    if (I.audio && !muted) {
      audio = new Audio(`/audio/intro-${i}.mp3`);
      if (!paused) audio.play().catch(() => { paused = true; setPauseUI(); $("#tap").hidden = false; });
    }
    raf = requestAnimationFrame(tick);
  };
  const setPauseUI = () => {
    $("#pause").textContent = paused ? "Play" : "Pause";
    $("#pause").setAttribute("aria-pressed", String(paused));
    $(".speaker").classList.toggle("talking", !paused);
  };
  const setPaused = (p) => {
    paused = p; setPauseUI();
    if (audio) { if (p) audio.pause(); else audio.play().catch(() => {}); }
    last = performance.now();
  };
  const finish = async () => { stop(); document.onkeydown = null; V = await runApi("/phase", { to: "pre" }); route(); };
  $("#next").onclick = () => (i < N - 1 ? go(i + 1) : finish());
  $("#back").onclick = () => go(i - 1);
  $("#pause").onclick = () => setPaused(!paused);
  $("#skip").onclick = finish;
  $$("#chips button").forEach((b) => b.onclick = () => go(Number(b.dataset.k)));
  if ($("#mute")) $("#mute").onclick = () => {
    muted = !muted; try { localStorage.setItem("fog_intro_muted", muted ? "1" : "0"); } catch (e) {}
    $("#mute").textContent = muted ? "Sound off" : "Sound on"; $("#mute").setAttribute("aria-pressed", String(muted)); go(i);
  };
  $("#tapbtn").onclick = () => { $("#tap").hidden = true; paused = false; setPauseUI(); go(i); };
  document.onkeydown = (e) => {
    if (!$("#intro")) { document.onkeydown = null; stop(); return; }
    if (e.key === "ArrowRight") $("#next").click();
    else if (e.key === "ArrowLeft") go(i - 1);
    else if (e.key === " " && e.target === document.body) { e.preventDefault(); setPaused(!paused); }
  };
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
  const W = 620, rowH = 112, pad = 34, xs = [...Array(121).keys()].map((i) => i / 120), X = (x) => pad + x * (W - pad - 10);
  const pdf = (z) => Math.exp(-z * z / 2);
  const row = (y0, f, color, label, count) => {
    const pts = xs.map((x) => [X(x), y0 + rowH - f(x) * (rowH - 40)]);
    const area = (filter) => { const p = pts.filter((_, i) => filter(xs[i])); return p.length ? `M${p[0][0]},${y0 + rowH} ` + p.map((q) => `L${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ") + ` L${p.at(-1)[0]},${y0 + rowH} Z` : ""; };
    return `<path d="${area((x) => x <= t)}" fill="${color}" opacity=".16"/><path d="${area((x) => x >= t)}" fill="${color}" opacity=".75"/>
      <path d="${"M" + pts.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" L")}" fill="none" stroke="${color}" stroke-width="2.5"/>
      <line x1="${pad}" x2="${W - 10}" y1="${y0 + rowH}" y2="${y0 + rowH}" stroke="#d0d0d0"/>
      <text x="${pad}" y="${y0 + 14}" font-size="13" font-weight="700" fill="#000000">${label}</text>
      <text x="${pad}" y="${y0 + 30}" font-size="12.5" fill="#00686a" font-weight="700">${count}</text>`;
  };
  const n = practiceNight(dprime, t, 1, 1);
  return `<svg viewBox="0 0 ${W} ${rowH * 2 + 54}" role="img" aria-label="Score distributions with your threshold">
    ${row(4, (x) => pdf(cut(x) - dprime), "#008f91", "People and cyclists in the car's path (40 tonight)", `sent to an operator: ${Math.round(n.tp)} of 40`)}
    ${row(rowH + 18, (x) => pdf(cut(x)), "#9a9b9e", "Things that only look like people in fog: steam, signs, shadows (480 tonight)", `sent to an operator: ${Math.round(n.fp)} of 480`)}
    <line x1="${X(t)}" x2="${X(t)}" y1="0" y2="${rowH * 2 + 24}" stroke="#c41230" stroke-width="3"/>
    <rect x="${X(t) - 46}" y="${rowH * 2 + 26}" width="92" height="24" rx="12" fill="#000000"/>
    <text x="${X(t)}" y="${rowH * 2 + 43}" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">threshold ${t.toFixed(2)}</text>
    <text x="${pad}" y="${rowH * 2 + 43}" font-size="12" fill="#6d6e71">← more cautious</text>
    <text x="${W - 10}" y="${rowH * 2 + 43}" font-size="12" fill="#6d6e71" text-anchor="end">less cautious →</text>
</svg>`;
}

// ---------- practice round (with coach marks) ----------
function practice() {
  header("briefing");
  const P = { t: 0.55, team: 4, d: 2.0, cap: 25, sensor: false };
  $("#main").innerHTML = `<div class="page">
    <div class="practice-head"><div><h2>Practice round</h2><p class="muted">Before you take over, try running a single foggy night. Nothing you do here counts. It's a chance to see how the car decides what to flag.</p></div>
      <span class="chip unknown">These are practice numbers. Marco can tell you the real ones.</span></div>
    <div class="grid2">
      <div class="card">
        <div class="dist" id="dist"></div>
        <input class="slider" id="t" type="range" min="0" max="1" step="0.01" value="${P.t}" aria-label="Threshold">
        <div class="slider-ends"><span>Low threshold: the car checks almost everything</span><span>High threshold: the car only checks when it's sure</span></div>
        <div class="pm" style="margin-top:14px"><span class="chip">Try a different sensor:</span>
          <button class="btn small ghost" id="cam" aria-pressed="true">Cameras only</button><button class="btn small ghost" id="better" aria-pressed="false">Better sensor</button></div>
      </div>
      <div class="stack">
        <div class="card readout" id="readout"></div>
        <div class="card"><h4>Practice team</h4><div class="stepper"><button id="minus" aria-label="Fewer operators">−</button><span class="n num" id="team">${P.team}</span><button id="plus" aria-label="More operators">+</button><span class="muted small">operators, each able to check ${P.cap} shapes a night</span></div></div>
      </div>
    </div>
    <div class="card" style="margin-top:22px">
      <h3>Your five levers each quarter</h3>
      <p class="muted">Each choice changes a different part of the AI system. In Prediction Machines terms, they touch the data, the prediction, your judgment, the action, or how you measure the outcome.</p>
      <div class="levers">${Object.entries(S.levers).map(([k, l]) => `<div class="lever"><img src="/img/${l.icon}" alt=""><b>${esc(l.label)}</b><span class="chip ${l.stage}">${l.stage}</span><p class="small" style="margin-top:8px">${esc(l.help)}</p></div>`).join("")}</div>
      <div class="foot"><span class="muted">At the end of the year, the board looks at three things: whether you kept the permit, how much cash is left, and how riders rate the service.</span><button class="btn" id="go" disabled>Start the investigation</button></div>
    </div></div>`;
  const draw = () => {
    const n = practiceNight(P.d, P.t, P.team, P.cap);
    $("#dist").innerHTML = distSvg(P.d, P.t, { note: true });
    $("#team").textContent = P.team;
    $("#readout").innerHTML = `
      <div class="stat ${n.recall >= 0.95 ? "good" : "bad"}"><div class="v num">${pct(n.recall)}</div>of the people and cyclists get sent to an operator. This is recall, and the city needs it at 95% or higher.</div>
      <div class="stat"><div class="v num">${pct(n.precision)}</div>of the shapes sent to an operator really are people. This is precision.</div>
      <div class="stat ${n.stalls > 10 ? "bad" : "good"}"><div class="v num">${Math.round(n.stalls)}</div>cars left stuck waiting. The car sends ${Math.round(n.flags)} shapes tonight and your team can check ${n.capacity}. The city allows 10 stuck cars.</div>`;
    return n;
  };
  const steps = [
    { target: "#dist", text: "Let's walk through a single foggy night. The car's cameras spot a lot of shapes. The top chart shows the 40 real people and cyclists it meets tonight, and the bottom chart shows about 480 things that only look like people in the fog, like steam, signs and shadows. The car gives every shape a score, and anything to the right of the orange line gets sent to a remote operator to check.", next: "Got it" },
    { target: "#t", text: "The city wants the car to send at least 95% of the real people and cyclists to an operator. Drag the slider to the left until the car catches 95% of them.", until: () => practiceNight(P.d, P.t, P.team, P.cap).recall >= 0.95 },
    { target: "#readout", text: "You're catching enough people now, but look at the bottom chart. The car is also sending a lot of steam and shadows. Your operators can't check them all, and every shape they don't get to leaves a car stopped in its lane, waiting.", next: "I see the problem" },
    { target: "#plus", text: "One fix is more operators. Keep adding them until no more than 10 cars are left waiting. It works, but every operator costs money every quarter.", until: () => practiceNight(P.d, P.t, P.team, P.cap).stalls <= 10 },
    { target: "#better", text: "Another fix is a better sensor, like radar. Click Better sensor and watch the top chart.", until: () => P.sensor },
    { target: "#t", text: "Real people now get higher scores, so the car catches almost all of them at the same setting. That means you can afford to be less jumpy. Slide the threshold to the right until you're back near 95%.",
      until: () => { const r = practiceNight(P.d, P.t, P.team, P.cap).recall; return P.sensor && r >= 0.95 && r < 0.97; } },
    { target: "#readout", text: () => {
        const b = P.before, n = practiceNight(P.d, P.t, P.team, P.cap);
        return `Same 95% catch rate, but now the car sends ${Math.round(n.fp)} false alarms a night instead of ${Math.round(b.fp)}. You'd need about ${Math.ceil(n.flags / P.cap)} operators instead of ${Math.ceil(b.flags / P.cap)}. Moving the slider only trades one kind of mistake for the other. A better sensor makes both kinds less likely, but it costs money and takes a quarter to install.`;
      }, next: "Next" },
    { target: "#go", text: "That's the job. You need to catch enough people, keep your team from drowning in false alarms, and spend wisely. The real numbers come from the people you're about to meet.", next: "Close", onShow: () => { $("#go").disabled = false; $("#go").classList.add("glow"); } },
  ];
  const t = $("#t");
  t.oninput = () => { P.t = Number(t.value); draw(); coachCheck(); };
  $("#minus").onclick = () => { P.team = Math.max(1, P.team - 1); draw(); coachCheck(); };
  $("#plus").onclick = () => { P.team = Math.min(15, P.team + 1); draw(); coachCheck(); };
  $("#cam").onclick = () => { P.d = 2.0; P.sensor = false; $("#cam").setAttribute("aria-pressed", "true"); $("#better").setAttribute("aria-pressed", "false"); draw(); };
  $("#better").onclick = () => { if (!P.sensor) { let t95 = 1; while (t95 > 0 && practiceNight(2.0, t95, P.team, P.cap).recall < 0.95) t95 -= 0.005; P.before = practiceNight(2.0, t95, P.team, P.cap); } P.d = 2.7; P.sensor = true; $("#better").setAttribute("aria-pressed", "true"); $("#cam").setAttribute("aria-pressed", "false"); draw(); coachCheck(); };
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
      <div class="card" id="notebook"><h3>Your notebook</h3>${notebookHtml()}</div>
    </div></div></div>`;
  bindPeople();
  folder();
  planCard(ratedAll);
  if (!invGuided && (!V.chats || !Object.keys(V.chats).length)) { invGuided = true; coach([
    { target: "#leads", text: "Start here. Ingrid has listed who you should talk to and what to ask them. When someone tells you a number, it shows up on your decision screen.", next: "Next" },
    { target: "#notebook", text: "This is your notebook. When someone tells you something useful, it's saved here automatically, and any number appears on your decision screen. Until you find a number, the decision screen shows a question mark and who to ask.", next: "Next" },
    { target: "#people", text: "Click Interview to talk to anyone on the list. You can type, listen to their answers, or talk out loud. Ask specific questions, because people won't volunteer everything they know.", next: "Next" },
    { target: "#folder", text: "Your board gave you a folder of claims about self-driving cars. Dana will walk you through one famous claim first, showing how to check who measured it, what it counts and under what conditions. Then you'll judge four on your own.", next: "Next" },
    { target: "#mentorBtn", text: "If you get stuck, click here to ask your mentor, Sam. Sam knows how the game works and can help you figure out what to do next.", next: "Let's go" },
  ], pointToFirstLead); }
}
let invGuided = false;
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
function leadHtml(l) {
  const c = char(l.to);
  return `<div class="lead ${l.done ? "done" : ""}">${avatar(l.to, 48)}<div><div>${esc(l.ask)}</div><div class="why">${l.done ? "Found ✓" : `Informs: ${esc(S.levers[l.informs].label)}`}</div></div>
    ${l.done ? `<span class="chip good">Done</span>` : `<button class="btn small dark" data-talk="${l.to}">Talk to ${esc(c.name.split(" ")[0])}</button>`}</div>`;
}
const personHtml = (c) => `<div class="person">${avatar(c.id, 48)}<div class="who"><b>${esc(c.name)}</b><small>${esc(c.role)} · ${esc(c.org)}</small></div><button class="btn small ghost" data-talk="${c.id}">Interview</button></div>`;
function bindPeople(root = document) { $$("[data-talk]", root).forEach((b) => b.onclick = () => openDrawer({ kind: "character", id: b.dataset.talk })); }
function notebookHtml() {
  if (!V.notes.length) return `<p class="muted small">Empty for now. When someone tells you something useful in an interview, it's saved here, and any number they give you appears on your decision screen. Numbers you haven't found show as question marks.</p>`;
  return `<ul class="notebook">${V.notes.map((n) => `<li><b>${esc(n.label)}</b> <span>(from ${esc(n.name.split(" ")[0])})</span><br>${esc(n.text)}</li>`).join("")}</ul>`;
}
let exampleSeen = false;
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
    $("#dist").innerHTML = distSvg(dp, D.threshold).replace("(40 tonight)", `(${Math.round(pv.hazards)} on a typical fog night)`).replace("(480 tonight)", `(${Math.round(pv.lookalikes)} on a typical fog night)`).replace("of 40", `of ${Math.round(pv.hazards)}`).replace("of 480", `of ${Math.round(pv.lookalikes)}`);
    const op = D.fog_service === "operate";
    const capKnown = pv.capacity != null;
    $("#bars").innerHTML = !op ? `<p>You're pausing fog nights: no flags, no stalls, no fares on ${Q.fog_nights} nights.</p>` : `
      <div class="barrow"><div class="lbl"><span>Real hazards flagged (recall)</span><b class="num">${pct(pv.recall)}</b></div>
        <div class="track"><div class="fill ${pv.recall >= 0.95 ? "" : "bad"}" style="width:${pv.recall * 100}%"></div><div class="mark" style="left:95%"></div></div>
        <div class="sub">Permit line at 95%. ${pv.recall >= 0.95 ? "You meet the safety rule." : `About ${(pv.fn).toFixed(1)} real hazards a night go unflagged.`}</div></div>
      <div class="barrow"><div class="lbl"><span>Flags a night vs. what your team can answer</span><b class="num">${Math.round(pv.flags)}${capKnown ? ` / ${Math.round(pv.capacity)}` : " / ?"}</b></div>
        <div class="track"><div class="fill ${capKnown && pv.flags > pv.capacity ? "bad" : ""}" style="width:${Math.min(100, pv.flags / 3)}%"></div>${capKnown ? `<div class="mark" style="left:${Math.min(100, pv.capacity / 3)}%"></div>` : ""}</div>
        <div class="sub">Only ${pct(pv.precision)} of the shapes sent to an operator really are people. This is precision.. ${capKnown ? (pv.stalls > 0.5 ? `<b style="color:var(--brick-ink)">About ${Math.round(pv.stalls)} stalled cars a night</b> (permit allows 10).` : "No stalls expected.") : `<span class="chip unknown">Team capacity unknown</span> <button class="linkish" data-talk="marco">Ask Marco</button>`}</div></div>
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
    { target: "#dThreshold", text: "This is the same chart as the practice round, but now it's your real fleet. Use the slider to decide how cautious the car should be this quarter.", next: "Next" },
    { target: "#forecast", text: "This forecast shows what one foggy night will look like with your settings. Check whether you're above the city's 95% line and whether your team can keep up. A question mark means you haven't found that number yet.", next: "Next" },
    { target: "#dTeam", text: "Decide how many remote operators to staff. You want enough to check what the car sends them, but each one costs money.", next: "Next" },
    { target: "#dInvest", text: "An upgrade makes the car better at telling people from look-alikes, starting next quarter. Find out the price before you buy.", next: "Next" },
    { target: "#dNote", text: "Tell the board what your main move is, which part of the AI system it changes, and what you expect to happen. They'll ask you about it at the end of the year.", until: () => D.main_lever && D.main_stage },
    { target: "#go", text: "When you're ready, run the quarter and see how it turns out.", next: "Close" },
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
    <rect x="${x(0.95)}" y="14" width="${x(1) - x(0.95)}" height="${H - 44}" fill="#d6efef"/>
    <text x="${x(0.95) - 4}" y="28" font-size="11" text-anchor="end" fill="#00686a">permit zone →</text>
    ${[0, 0.5, 1].map((p) => `<text x="8" y="${y(p) + 4}" font-size="11" fill="#6d6e71">${p}</text><line x1="40" x2="${W - 20}" y1="${y(p)}" y2="${y(p)}" stroke="#f3f3f3"/>`).join("")}
    ${(curves.compare || []).map((c) => `<path d="${path(c.points)}" fill="none" stroke="#9a9b9e" stroke-width="2" stroke-dasharray="6 5"/><text x="${x(0.6)}" y="${y(c.points.find((q) => q.recall < 0.62)?.precision ?? 0.9) - 6}" font-size="11" fill="#6d6e71">${names[c.stack]}</text>`).join("")}
    <path d="${path(curves.current.points)}" fill="none" stroke="#000000" stroke-width="3.5"/>
    ${pv ? `<circle cx="${x(Math.max(0.5, pv.recall))}" cy="${y(pv.precision)}" r="8" fill="#c41230" stroke="#000000" stroke-width="2"/>` : ""}
    <text x="40" y="${H - 8}" font-size="11" fill="#6d6e71">recall 50%</text><text x="${W - 20}" y="${H - 8}" font-size="11" fill="#6d6e71" text-anchor="end">100%</text>
    <text x="${W / 2}" y="${H - 8}" font-size="11" fill="#6d6e71" text-anchor="middle">↑ precision · → recall</text>
    ${curves.compare ? "" : `<text x="${W - 24}" y="${H - 52}" font-size="11" fill="#6b4a00" text-anchor="end">Ask Dana how radar or lidar would shift this curve</text>`}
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
async function openDrawer(state) {
  drawerState = state;
  if (state.kind !== "people") {
    const cid = state.kind === "mentor" ? "mentor" : state.id;
    const history = cid === "mentor" ? (V.mentor || []) : (V.chats?.[cid] || []);
    if (!history.length) {
      try {
        const g = await runApi(`/greet/${cid}`);
        V = g.view;
        if (g.greeted && voiceMode !== "text" && (cid === "mentor" ? S.mentor_voice : S.voice_enabled)) playUrl(g.audio);
      } catch (e) { /* the conversation still works without a greeting */ }
    }
  }
  renderDrawer();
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
  const c = isMentor ? { name: "Sam Whitaker, your mentor", role: "Retired transportation-safety director. Knows how this game works.", org: "" } : char(st.id);
  const turns = isMentor ? (V.mentor || []) : (V.chats?.[st.id] || []);
  const voiceOK = isMentor ? S.mentor_voice : S.voice_enabled && c.voice;
  const mode = voiceOK ? voiceMode : "text";
  const lead = !isMentor && V.leads.find((l) => l.to === st.id && !l.done);
  D.innerHTML = `<div class="dhead">${avatar(isMentor ? "mentor" : c.id, 72)}<div><b style="font-family:var(--display);font-size:20px">${esc(c.name)}</b><small>${esc(c.role)}${c.org ? " · " + esc(c.org) : ""}</small></div><button class="x" id="dx" aria-label="Close">×</button></div>
    ${`<div class="modes" role="tablist">${[["text", "Type"], ["listen", "Type + listen"], ["talk", "Talk"]].map(([k, l]) => `<button data-mode="${k}" class="${mode === k ? "on" : ""}" ${voiceOK || k === "text" ? "" : "disabled title='Voice is not set up yet'"}>${l}</button>`).join("")}</div>`}
    <div class="dbody"><div class="dhint">${isMentor ? "Ask what to do next, what a number means, or how to think about a decision. Sam coaches; you decide." : `${lead ? `<b>Ingrid's note:</b> ${esc(lead.ask)}<br>` : ""}Talk to ${esc(c.name.split(" ")[0])} the way you would a colleague: say what you're trying to decide. When you learn something useful, it goes in your notebook and shows up on your decision screen.`}</div>
      <div class="chat" id="dchat">${turns.map((t) => turnHtml(t, isMentor ? "mentor" : st.id, turns.indexOf(t))).join("")}</div></div>
    <div class="dfoot">${mode === "talk" ? `<button class="mic" id="mic">Tap to talk</button><div class="small muted" style="margin-top:8px">Your audio is transcribed by ElevenLabs. Tap again to send.</div>`
      : `<div class="row"><textarea id="dmsg" placeholder="${isMentor ? "Ask Sam…" : `Ask ${esc(c.name.split(" ")[0])}…`}"></textarea><button class="btn" id="dsend">Send</button></div>`}<div class="err" id="derr"></div></div>`;
  $("#dx").onclick = closeDrawer;
  $$("[data-mode]", D).forEach((b) => b.onclick = () => { if (b.disabled) return; voiceMode = b.dataset.mode; try { localStorage.setItem("fog_mode", voiceMode); } catch (e) {} renderDrawer(); });
  $$("[data-play]", D).forEach((b) => b.onclick = () => playTurn(isMentor ? "mentor" : st.id, Number(b.dataset.play)));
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
  const found = (t.revealed || []).length ? `<span class="found">Added to your notebook: ${esc((t.revealed || []).map((r) => V.notes.find((n) => n.id === r)?.label || r).join(", "))}. You'll see it on your decision screen.</span>` : "";
  const play = (who === "mentor" ? S.mentor_voice : S.voice_enabled && char(who)?.voice) ? `<button class="play" data-play="${i}">▶ Play</button>` : "";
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
      if (voiceMode !== "text" && S.mentor_voice) playTurn("mentor", V.mentor.length - 1);
    } else {
      const r = await runApi(`/chat/${st.id}`, { message: msg });
      V = r.view; renderDrawer();
      if (voiceMode !== "text" && S.voice_enabled && char(st.id).voice) playTurn(st.id, r.index);
      if (r.revealed.length) toast(`Added to your notebook: ${r.revealed_labels.join(", ")}`);
    }
  } catch (e) { $("#typing")?.remove(); $("#derr").textContent = e.message; if (box) box.disabled = false; }
}
function screenSummary() {
  const q = V.quarters.length;
  return `${V.phase}${V.phase === "quarter" ? ` (planning Q${q + 1})` : ""}; open leads: ${V.leads.filter((l) => !l.done).length}; folder cards rated: ${Object.keys(V.evidence || {}).length}`;
}
let audioEl = null;
function playUrl(url) {
  if (audioEl) audioEl.pause();
  audioEl = new Audio(url);
  audioEl.play().catch(() => {});
}
function playTurn(cid, i) {
  const turns = cid === "mentor" ? (V.mentor || []) : (V.chats?.[cid] || []);
  if (turns[i]?.greeting != null) return playUrl(`/audio/greet-${cid}-${turns[i].greeting}.mp3`);
  if (audioEl) audioEl.pause();
  audioEl = new Audio(cid === "mentor" ? `/api/runs/${V.id}/mentor/audio?i=${i}` : `/api/runs/${V.id}/chat/${cid}/audio?i=${i}`);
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
    b.innerHTML = `${avatar("mentor", 36)} Ask my mentor`;
    b.onclick = () => openDrawer({ kind: "mentor" });
    document.body.append(b);
  }
}
function toast(msg) {
  const t = document.createElement("div"); t.className = "toast"; t.textContent = msg; document.body.append(t);
  setTimeout(() => t.remove(), 3200);
}

boot().catch((e) => { $("#main").innerHTML = `<div class="page"><div class="card err">Could not load: ${esc(e.message)}</div></div>`; });
