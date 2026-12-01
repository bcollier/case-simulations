// The Fog Line: single-page front end. Plain JS, no libraries.
const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const money = (n) => `$${(n / 1e6).toFixed(1)}M`;

let S = null;        // scenario
let run = null;      // run from the server
let lastQuarter = null;
let debriefTurns = [];
let reveal = [];

async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}
function saveId(id) { try { localStorage.setItem("fogline_run", id); } catch (e) {} }
function loadId() { try { return localStorage.getItem("fogline_run"); } catch (e) { return null; } }

const STEPS = [["pre", "Pre-check"], ["orientation", "Orientation"], ["evidence", "Data room"], ["q1", "Q1"], ["q2", "Q2"], ["q3", "Q3"], ["q4", "Q4"], ["debrief", "Debrief"], ["post", "Post-check"], ["final", "Final"]];
function header(current) {
  const idx = STEPS.findIndex((s) => s[0] === current);
  $("#stepper").innerHTML = STEPS.map((s, i) => `<span class="${i < idx ? "done" : i === idx ? "now" : ""}">${i < idx ? "✓ " : ""}${s[1]}</span>`).join("");
  const st = run?.state;
  $("#status").innerHTML = st ? `<div>Stack<b>${esc(st.stack)}</b></div><div>Cash<b>${money(st.cash)}</b></div><div>Trust<b>${Math.round(st.trust)}</b></div>` : "";
}

async function boot() {
  S = await api("/api/scenario");
  const id = new URLSearchParams(location.search).get("run") || loadId();
  if (id) { try { run = await api(`/api/runs/${id}`); } catch (e) { run = null; } }
  route();
}

function route() {
  if (!run) return intro();
  const p = run.phase;
  if (p === "pre") return check("pre");
  if (p === "orientation") return orientation();
  if (p === "evidence") return evidence();
  if (p === "quarter") return decision();
  if (p === "debrief") return debriefView();
  if (p === "post") return check("post");
  if (p === "final") return finalView();
}

// ---------- intro ----------
function intro() {
  header("pre");
  $("#main").innerHTML = `
  <div class="col" style="flex:1;max-width:760px;margin:0 auto">
    <div class="panel"><h2>The Fog Line</h2>
      <p>You run Confluence Mobility, a robotaxi startup in Pittsburgh, for four quarters. Each quarter you decide how cautious the car's pedestrian detector is, whether to pay for better sensors or data, and what to measure. About 40 minutes, including a short check before and after.</p>
      <p style="color:var(--muted);font-size:13px">Your name appears only on your final screen. It is never sent to the AI.</p>
      <div style="display:flex;gap:10px;margin-top:10px"><input id="name" type="text" placeholder="Your name" style="flex:2"><input id="course" type="text" placeholder="Course, e.g. 45-884" style="flex:1"></div>
      ${S.engine_ready ? "" : `<div class="warnbox" style="margin-top:12px">Development mode: the detector engine is a placeholder, so numbers are not real.</div>`}
      <div style="display:flex;justify-content:flex-end;margin-top:14px"><button class="btnw" id="start">Start →</button></div>
    </div></div>`;
  $("#start").onclick = async () => {
    const r = await api("/api/runs", { name: $("#name").value, course: $("#course").value });
    saveId(r.id); run = await api(`/api/runs/${r.id}`); route();
  };
}

// ---------- pre/post check ----------
function check(which) {
  header(which);
  const items = which === "pre" ? S.pre : S.post;
  $("#main").innerHTML = `<div class="col" style="flex:1;max-width:900px;margin:0 auto"><div class="panel">
    <h2>${which === "pre" ? "Before you start: a 4-minute check" : "Last step: the same kind of check"}</h2>
    <p style="color:var(--muted)">Not graded. It shows what the game taught you.</p>
    ${items.map(itemHtml).join("")}
    <div class="err" id="err"></div>
    <div style="display:flex;justify-content:flex-end"><button class="btnw" id="submit">Submit →</button></div></div></div>`;
  $("#submit").onclick = async () => {
    const answers = {};
    for (const it of items) {
      if (it.kind === "numbers") answers[it.id] = Object.fromEntries(it.fields.map((f) => [f, $(`#${it.id}_${f}`).value]));
      else if (it.kind === "choice") { const c = document.querySelector(`input[name=${it.id}]:checked`); answers[it.id] = c ? Number(c.value) : null; }
      else if (it.kind === "sort") answers[it.id] = it.statements.map((_, i) => $(`#${it.id}_${i}`).value);
      else answers[it.id] = $(`#${it.id}`).value;
    }
    await api(`/api/runs/${run.id}/${which}`, { answers });
    run = await api(`/api/runs/${run.id}`); route();
  };
}
function itemHtml(it) {
  let body = "";
  if (it.kind === "numbers") body = it.fields.map((f) => `<label style="margin-right:14px">${f} <input id="${it.id}_${f}" type="number" step="0.01" min="0" max="1" style="width:90px"></label>`).join("");
  else if (it.kind === "choice") body = `<div class="opt-row">${it.options.map((o, i) => `<label><input type="radio" name="${it.id}" value="${i}"> ${esc(o)}</label>`).join("")}</div>`;
  else if (it.kind === "sort") body = it.statements.map((s, i) => `<div style="display:flex;gap:10px;align-items:center;margin:4px 0"><select id="${it.id}_${i}"><option value="">stage…</option>${it.stages.map((g) => `<option>${g}</option>`).join("")}</select> ${esc(s)}</div>`).join("");
  else body = `<textarea id="${it.id}"></textarea>`;
  return `<div class="item"><div class="q">${esc(it.prompt)}</div>${body}</div>`;
}

// ---------- orientation ----------
function orientation() {
  header("orientation");
  $("#main").innerHTML = `
  <div class="col" style="flex:1.45">${S.experts.map((e) => `
    <div class="panel"><div class="ptitle">Expert call · ${esc(e.name)} · ${esc(e.role)}</div>
      ${e.dialogue.map(([who, t]) => `<div class="msg ${who === "you" ? "me" : "them"}">${esc(t)}</div>`).join("")}
    </div>`).join("")}</div>
  <div class="col" style="flex:1">
    <div class="panel"><div class="ptitle">Your job</div><p>After a near-miss in fog on the Hot Metal Bridge, the board wants your plan for the next four quarters: <b>how cautious should the car be, and what is worth paying for?</b></p></div>
    <div class="panel"><div class="ptitle">How to think about it</div><p>The detector is a classifier. A <b>low threshold</b> brakes for anything: few missed pedestrians, many phantom brakes. A <b>high threshold</b> brakes only when sure: the reverse. Better sensors or data <b>raise the whole curve</b>; a threshold only <b>moves along it</b>.</p></div>
    <div style="display:flex;justify-content:flex-end"><button class="btnw dark" id="next">Next: data room →</button></div>
  </div>`;
  $("#next").onclick = () => { run.phase = "evidence"; evidence(); };
}

// ---------- data room ----------
function evidence() {
  header("evidence");
  const ratings = {};
  $("#main").innerHTML = `
  <div class="col" style="flex:1.7"><div class="panel"><div class="ptitle">Rate the evidence before you decide <span class="stagebadge data">Data</span></div>
    ${S.evidence.map((c) => `<div class="item"><div class="q">${esc(c.title)} <span class="pill grey">${esc(c.source)}</span></div>
      <div class="rate" data-id="${c.id}" style="display:flex;gap:6px">${["trust", "discount", "reject"].map((r) => `<span class="${r[0]}" data-r="${r}" style="flex:1;text-align:center;padding:6px;border:1px solid var(--line);border-radius:8px">${r}</span>`).join("")}</div>
      <input type="text" id="why_${c.id}" placeholder="One-line reason" style="width:100%;margin-top:6px"></div>`).join("")}
  </div></div>
  <div class="col" style="flex:1">
    <div class="panel"><div class="ptitle">Your judgment, before Q1 <span class="stagebadge">Judgment</span></div>
      <p>How many phantom brakes would you accept to avoid one missed pedestrian?</p>
      <p>1 missed pedestrian = <input id="ratio" type="number" min="1" max="1000" value="" style="width:90px"> phantom brakes</p></div>
    <div class="panel"><div class="ptitle">Starting stack</div>
      ${Object.entries(S.stacks).map(([k, v]) => `<label class="choice"><input type="radio" name="stack" value="${k}" ${k === "vision" ? "checked" : ""}> <b>${esc(v.label)}</b> · $${v.sensor_cost.toLocaleString()} per car · ${esc(v.note)}</label>`).join("")}</div>
    <div class="err" id="err"></div>
    <div style="display:flex;justify-content:flex-end"><button class="btnw" id="lock">Lock in and start Q1 →</button></div>
  </div>`;
  document.querySelectorAll(".rate").forEach((row) => row.querySelectorAll("span").forEach((sp) => sp.onclick = () => {
    row.querySelectorAll("span").forEach((x) => x.classList.remove("on")); sp.classList.add("on"); ratings[row.dataset.id] = sp.dataset.r;
  }));
  $("#lock").onclick = async () => {
    const ratio = Number($("#ratio").value);
    if (Object.keys(ratings).length < S.evidence.length || !ratio) { $("#err").textContent = "Rate every card and state your ratio."; return; }
    const payload = Object.fromEntries(Object.entries(ratings).map(([id, r]) => [id, { rating: r, why: $(`#why_${id}`).value }]));
    await api(`/api/runs/${run.id}/evidence`, { ratings: payload, stated_ratio: ratio, stack: document.querySelector("input[name=stack]:checked").value });
    run = await api(`/api/runs/${run.id}`); route();
  };
}

// ---------- quarter decision ----------
async function decision() {
  const qi = run.quarters.length, Q = S.quarters[qi], st = run.state;
  header(`q${qi + 1}`);
  $("#main").innerHTML = `
  <div class="col" style="flex:1.65">
    <div class="panel"><div class="ptitle">Your detector this quarter <span class="stagebadge pred">Prediction</span></div><div id="chart"></div></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">
      ${["clear", "fog"].map((c) => `<div class="panel"><div class="ptitle">${c === "clear" ? "① Threshold: clear" : "② Threshold: fog / night"} <span class="stagebadge">Judgment</span></div>
        <input type="range" id="t_${c}" min="0" max="1" step="0.01" value="${run.quarters.at(-1)?.decision[c + "_threshold"] ?? 0.5}">
        <div class="ticks2"><span>Brake for anything</span><span>Brake only when sure</span></div><div id="read_${c}" style="font-size:14px;margin-top:8px"></div></div>`).join("")}
    </div>
    <div class="judg" id="judg"></div>
  </div>
  <div class="col" style="flex:1">
    <div class="panel"><div class="ptitle">${esc(Q.name)} briefing</div><p>${esc(Q.briefing)}</p></div>
    <div class="panel"><div class="ptitle">③ Invest (pick one) <span class="stagebadge data">Data</span></div>
      ${Object.entries(S.investments).map(([k, v]) => `<label class="choice"><input type="radio" name="invest" value="${k}" ${k === "none" ? "checked" : ""}> <b>${esc(v.label)}</b> · ${k === "lidar" ? `$${(Q.lidar_price_per_car / 1000).toFixed(0)}K per car · fleet offline next quarter` : esc(v.note)}</label>`).join("")}</div>
    <div class="panel"><div class="ptitle">④ What you measure <span class="stagebadge out">Outcome → data</span></div>
      <label class="choice"><input type="radio" name="tel" value="airbag" checked> Airbag-only (free)</label>
      <label class="choice"><input type="radio" name="tel" value="full"> Full telemetry (+$40K)</label></div>
    <div class="panel"><div class="ptitle">We expect…</div>
      <select id="stage">${["Data", "Prediction", "Judgment", "Action", "Outcome"].map((g) => `<option ${g === "Judgment" ? "selected" : ""}>${g}</option>`).join("")}</select>
      <textarea id="expect" placeholder="What do you expect to happen, and why?"></textarea></div>
    <div class="err" id="err"></div>
    <div style="display:flex;justify-content:flex-end"><button class="btnw" id="go">Run ${esc(Q.name.split(" ")[0])} →</button></div>
  </div>`;
  const curves = { clear: await api(`/api/curve?stack=${st.stack}&condition=clear&fog_data=${st.fog_data}`), fog: await api(`/api/curve?stack=${st.stack}&condition=fog&fog_data=${st.fog_data}`) };
  const refresh = async () => {
    const pts = {};
    for (const c of ["clear", "fog"]) {
      const t = $(`#t_${c}`).value;
      const p = await api(`/api/preview?stack=${st.stack}&condition=${c}&threshold=${t}&fog_data=${st.fog_data}&quarter=${qi + 1}`);
      pts[c] = p;
      $(`#read_${c}`).innerHTML = `Recall <b>${p.recall.toFixed(2)}</b> · Precision <b>${p.precision.toFixed(2)}</b><br>≈ <b style="color:#8a5a00">${p.fp.toFixed(1)} phantom brakes</b> and <b style="color:var(--red)">${p.fn.toFixed(1)} missed</b> per 100K miles`;
    }
    $("#judg").innerHTML = `<b>Your judgment, in numbers:</b> this fog threshold treats <b>1 missed pedestrian as worth ≈ ${pts.fog.implied_ratio ?? "—"} phantom brakes</b>. Before Q1 you said <b>${run.stated_ratio}</b>.`;
    drawChart(curves, pts);
  };
  ["clear", "fog"].forEach((c) => $(`#t_${c}`).oninput = refresh);
  refresh();
  $("#go").onclick = async () => {
    $("#go").disabled = true;
    try {
      const r = await api(`/api/runs/${run.id}/quarter`, {
        clear_threshold: Number($("#t_clear").value), fog_threshold: Number($("#t_fog").value),
        invest: document.querySelector("input[name=invest]:checked").value, telemetry: document.querySelector("input[name=tel]:checked").value,
        expect_stage: $("#stage").value, expect_text: $("#expect").value });
      lastQuarter = r.quarter; run = await api(`/api/runs/${run.id}`); results();
    } catch (e) { $("#err").textContent = e.message; $("#go").disabled = false; }
  };
}

function drawChart(curves, pts) {
  const W = 640, H = 300, x = (r) => 50 + (r - 0.5) / 0.5 * 560, y = (p) => 20 + (1 - p) * 260;
  const path = (c) => c.filter((q) => q.recall >= 0.5).map((q, i) => `${i ? "L" : "M"}${x(q.recall).toFixed(1)},${y(q.precision).toFixed(1)}`).join(" ");
  $("#chart").innerHTML = `<svg width="100%" viewBox="0 0 ${W} ${H + 30}">
    <g stroke="#e6e9ee">${[0, .25, .5, .75, 1].map((p) => `<line x1="50" x2="610" y1="${y(p)}" y2="${y(p)}"/>`).join("")}</g>
    <g font-size="11" fill="#677385">${[0, .5, 1].map((p) => `<text x="16" y="${y(p) + 4}">${p.toFixed(1)}</text>`).join("")}<text x="44" y="${H + 14}">recall 0.5</text><text x="590" y="${H + 14}">1.0</text><text x="230" y="${H + 28}">Recall: share of real pedestrians the car brakes for</text></g>
    <path d="${path(curves.clear)}" fill="none" stroke="#3570c8" stroke-width="4"/>
    <path d="${path(curves.fog)}" fill="none" stroke="#9ec0f0" stroke-width="4" stroke-dasharray="9 6"/>
    <circle cx="${x(pts.clear.recall)}" cy="${y(pts.clear.precision)}" r="9" fill="#f0a530" stroke="#2a1b00" stroke-width="2"/>
    <circle cx="${x(pts.fog.recall)}" cy="${y(pts.fog.precision)}" r="9" fill="#fff" stroke="#f0a530" stroke-width="4"/>
    <text x="440" y="40" font-size="12" fill="#3570c8">— clear</text><text x="440" y="56" font-size="12" fill="#6f9fe6">- - fog / night</text></svg>`;
}

// ---------- quarter results ----------
function results() {
  const q = lastQuarter, qi = run.quarters.length;
  header(`q${qi}`);
  const cm = (c) => `<div class="panel"><div class="ptitle">${c === "clear" ? "Clear" : "Fog / night"}: your detector <span class="stagebadge out">Outcome</span></div>
    <div class="cm"><div></div><div class="h">Car braked</div><div class="h">Didn't brake</div>
    <div class="r">Real hazard</div><div class="cell tp"><b>${q.results[c].tp}</b>correct stops</div><div class="cell fn"><b>${q.results[c].fn_logged}${q.decision.telemetry === "airbag" ? " ?" : ""}</b>missed${q.decision.telemetry === "airbag" ? ", as logged" : ""}</div>
    <div class="r">No hazard</div><div class="cell fp"><b>${q.results[c].fp}</b>phantom brakes</div><div class="cell tn"><b>—</b>normal driving</div></div></div>`;
  const done = run.phase !== "quarter";
  $("#main").innerHTML = `
  <div class="col" style="flex:1.5">
    <div class="panel" style="background:var(--night);color:#fff"><b style="color:var(--amber)">${esc(S.quarters[qi - 1].event)}</b></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">${cm("clear")}${cm("fog")}</div>
    ${q.decision.telemetry === "airbag" ? `<div class="warnbox">⚠ <b>Airbag-only logging</b> counts a missed pedestrian only if an airbag fired. The real number could be several times higher.</div>` : ""}
    ${(q.results.notes || []).map((n) => `<div class="panel" style="font-size:14px">${esc(n)}</div>`).join("")}
  </div>
  <div class="col" style="flex:1">
    <div class="panel"><div class="ptitle">Company</div><p>Cash <b>${money(run.state.cash)}</b> · Rider rating <b>${run.state.rider_rating.toFixed(1)}</b> · Trust <b>${Math.round(run.state.trust)}</b></p></div>
    <div class="judg">Your fog threshold treated <b>1 missed pedestrian as worth ≈ ${q.implied_ratio.fog ?? "—"} phantom brakes</b>. You said ${run.stated_ratio} before Q1.</div>
    <div class="panel"><div class="ptitle">Your "we expect…"</div><p>[${esc(q.decision.expect_stage)}] ${esc(q.decision.expect_text) || "<i>(blank)</i>"}</p></div>
    <div style="display:flex;justify-content:flex-end"><button class="btnw dark" id="next">${done ? "Go to the board debrief →" : `Next: ${esc(S.quarters[qi].name)} →`}</button></div>
  </div>`;
  $("#next").onclick = () => route();
}

// ---------- debrief ----------
async function debriefView() {
  header("debrief");
  $("#main").innerHTML = `
  <div class="col" style="flex:1"><div class="panel"><div class="ptitle">The reveal: missed pedestrians</div><div id="reveal">Loading…</div></div></div>
  <div class="col" style="flex:1.6"><div class="panel"><div class="ptitle">AI board debrief</div><div id="turns"></div>
    <textarea id="ans" placeholder="Your answer (2–4 sentences)"></textarea><div class="err" id="err"></div>
    <div style="display:flex;justify-content:flex-end;margin-top:8px"><button class="btnw" id="send">Send answer</button></div></div></div>`;
  const show = (r) => {
    debriefTurns = run.debrief?.turns || debriefTurns;
    reveal = r?.reveal || reveal;
    $("#turns").innerHTML = debriefTurns.map((t) => `<div class="msg ${t.role === "student" ? "me" : "them"}">${esc(t.text)}</div>`).join("");
    $("#reveal").innerHTML = reveal.length ? `<table style="width:100%;font-size:14px"><tr><th align="left">Quarter</th><th>Dashboard</th><th>Actually</th></tr>${reveal.map((q) => `<tr><td>${esc(q.name)}</td><td align="center">${q.fog_logged + q.clear_logged}</td><td align="center" style="color:var(--red);font-weight:800">${q.fog_true + q.clear_true}</td></tr>`).join("")}</table>` : "";
  };
  const step = async (answer) => {
    $("#send").disabled = true;
    try {
      const r = await api(`/api/runs/${run.id}/debrief`, { answer });
      run = await api(`/api/runs/${run.id}`); show(r); $("#ans").value = "";
      if (r.phase === "post") { $("#send").textContent = "Continue to the post-check →"; $("#send").onclick = () => route(); }
    } catch (e) { $("#err").textContent = e.message; }
    $("#send").disabled = false;
  };
  $("#send").onclick = () => step($("#ans").value);
  if (!(run.debrief?.turns || []).length) step(""); else show();
}

// ---------- final ----------
async function finalView() {
  header("final");
  const f = await api(`/api/runs/${run.id}/final`);
  const labels = { 1: "Choose a threshold (FP vs. FN)", 2: "Apply Prediction Machines", 3: "Move the curve or along it", 4: "Evaluate the metric, monitor", 5: "Recommend and defend" };
  $("#main").innerHTML = `
  <div class="col" style="flex:1"><div class="panel" style="background:var(--night);color:#fff">
    <div style="display:flex;justify-content:space-between;align-items:flex-end"><div><div class="proj-eyebrow" style="font-size:12px">The Fog Line · final screen</div><h2 style="color:#fff">Confluence Mobility, after ${run.quarters.length} quarters</h2>
    <div style="color:#b8c4d4">${esc(f.name)} · ${esc(f.course)} · ${f.minutes} min</div></div><div style="text-align:right"><div class="code">${f.code}</div><small style="color:#b8c4d4">Completion code</small></div></div></div>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px">
      <div class="panel"><div class="ptitle">Your company</div><p>Cash <b>${money(f.state.cash)}</b> · Trust <b>${Math.round(f.state.trust)}</b><br>Missed pedestrians: dashboard <b>${f.missed_logged}</b> → actually <b style="color:var(--red)">${f.missed_true}</b><br>Final fog judgment: 1 miss = <b>${f.fog_ratio ?? "—"}</b> phantom brakes (you said ${f.stated_ratio})</p></div>
      <div class="panel"><div class="ptitle">Learning objectives</div>${Object.entries(f.objectives).map(([k, v]) => `<p>${k}. ${labels[k]} · <b style="color:${v === "shown" ? "var(--green)" : v === "partly" ? "#8a5a00" : "var(--muted)"}">${v}</b></p>`).join("")}</div>
      <div class="panel"><div class="ptitle">Board's verdict</div><p>${esc(f.verdict || "")}</p><div class="ptitle">Your last answer</div><p>${esc(f.takeaway)}</p></div>
    </div>
    <div class="panel" style="border:2px dashed var(--amber)"><b>Screenshot this page and upload it to Canvas</b> for your participation point.</div>
  </div>`;
}

boot().catch((e) => { $("#main").innerHTML = `<div class="panel err">Could not load: ${esc(e.message)}</div>`; });
