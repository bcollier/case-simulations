/**
 * A quarter: the decision screen (five levers with live forecasts) and the results screen.
 *
 * The decision screen keeps the student's choices in one object, `D`, and redraws the
 * forecast (from /preview) and the spend table whenever a choice changes. Numbers the
 * student hasn't uncovered in interviews arrive as null and show as "ask <name>".
 */
"use strict";

/** The detector's separation (d') for a stack, matching fogline/engine.py, for the chart. */
const STACK_DPRIME = { vision: 2.0, hybrid: 2.7, fusion: 3.4 };
const FOG_DATA_GAIN = 0.2;
const PERMIT_RECALL = 0.95;

/* ---------------------------------------------------------------- decision screen */

/** Show the decision screen for the next quarter. */
async function decision() {
  const qi = V.quarters.length, Q = S.quarters[qi];
  header(`q${qi + 1}`);
  const D = startingDecision();
  $("#main").innerHTML = `<div class="page">${quarterBanner(Q)}
    <div class="grid2">
      <div class="stack">${thresholdCard(D)}${forecastCard()}${curveCard()}</div>
      <div class="stack">${teamCard(D)}${fogServiceCard(Q, qi)}${upgradeCard(Q)}${measureCard()}${noteCard()}${spendCard(Q)}</div>
    </div></div>`;
  bindPeople($("#main"));

  const curves = await runApi("/curves");
  let preview = null, timer = null;
  const refresh = () => { clearTimeout(timer); timer = setTimeout(loadPreview, 60); renderSpend(D, Q); };
  const loadPreview = async () => {
    preview = await runApi(`/preview?threshold=${D.threshold}&team=${D.team}`);
    renderForecast(D, Q, preview, curves);
    coachCheck();
  };

  bindDecisionControls(D, refresh);
  await loadPreview();
  renderSpend(D, Q);
  if (qi === 0) coachFirstQuarter(D);
}

/** Choices carried over from last quarter (threshold, service, measurement); the rest start fresh. */
function startingDecision() {
  const last = V.quarters.at(-1)?.decision;
  return {
    threshold: last?.threshold ?? 0.45, team: V.state.team, fog_service: last?.fog_service ?? "operate",
    invest: "none", measure: last?.measure ?? "incidents", main_lever: "", main_stage: "",
  };
}

/** Quarter art, briefing and Ingrid's open leads. */
function quarterBanner(Q) {
  const leads = V.leads.filter((l) => !l.done).map((l) =>
    `<div class="qlead">${avatar(l.to, 36)}<span style="flex:1">${esc(l.ask)}</span><button class="btn small" data-talk="${l.to}">Talk</button></div>`).join("");
  return `<div class="qbanner"><div class="art" style="background-image:url(/img/${Q.image})"></div><div class="txt">
    <div class="kicker-dark">${esc(Q.season)} · ${Q.fog_nights} fog nights forecast</div><h2>${esc(Q.name)}</h2><p>${esc(Q.briefing)}</p>
    ${leads ? `<div class="qleads">${leads}</div>` : ""}</div></div>`;
}

/** Card heading with the lever's icon and its Prediction Machines stage. */
const leverTitle = (icon, label, stage) =>
  `<h4><span><img src="/img/${icon}" alt="">${label}</span><span class="chip ${stage}">${stage}</span></h4>`;

function thresholdCard(D) {
  return `<div class="card decision" id="dThreshold">${leverTitle("icon-threshold.svg", "Flag threshold", "Judgment")}
    <div class="dist" id="dist"></div>
    <input class="slider" id="t" type="range" min="0" max="1" step="0.01" value="${D.threshold}" aria-label="Flag threshold">
    <div class="slider-ends"><span>Flag almost anything</span><span>Flag only when sure</span></div></div>`;
}
const forecastCard = () => `<div class="card" id="forecast"><h4>Forecast for one fog night</h4><div class="bars" id="bars"></div></div>`;
const curveCard = () => `<div class="card" id="curveCard"><h4>Your detector's curve</h4><div id="curve"></div></div>`;

function teamCard(D) {
  return `<div class="card decision" id="dTeam">${leverTitle("icon-team.svg", "Remote-assist team", "Action")}
    <div class="stepper"><button id="minus" aria-label="Fewer operators">−</button><span class="n num" id="team">${D.team}</span>
    <button id="plus" aria-label="More operators">+</button><span class="small muted" id="teamcost"></span></div></div>`;
}

function fogServiceCard(Q, qi) {
  const K = V.known;
  const pauseCost = K.pause_per_car_night
    ? `Lose about ${money(K.pause_per_car_night * V.state.cars * Q.fog_nights)} in fares this quarter.`
    : `<span class="price unknown">Cost unknown: ask Ingrid</span>`;
  const permitWarning = K.pause_q4_clear_only && qi === 3 ? " Pausing now means a clear-weather-only permit." : "";
  return `<div class="card decision">${leverTitle("icon-fog.svg", "Fog-night service", "Judgment")}
    <div class="tiles" id="svc">
      <button class="tile" data-k="operate"><b>Run on fog nights</b><small>Earn fares; take the fog risk.</small></button>
      <button class="tile" data-k="pause"><b>Pause on fog nights</b><small>${pauseCost}${permitWarning}</small></button></div></div>`;
}

function upgradeCard(Q) {
  const tiles = Object.entries(S.investments).map(([k, v]) =>
    `<button class="tile" data-k="${k}"><b>${esc(v.label)}</b><small>${esc(v.note)}</small>${priceTag(k)}</button>`).join("");
  return `<div class="card decision" id="dInvest">${leverTitle("icon-invest.svg", "Upgrade", "Prediction")}<div class="tiles" id="inv">${tiles}</div></div>`;
}

function measureCard() {
  const share = V.known.incident_share;
  const tiles = Object.entries(S.measures).map(([k, v]) => {
    const hint = k === "incidents" && share ? ` Priya: reports catch about 1 in ${Math.round(1 / share)} misses.` : "";
    return `<button class="tile" data-k="${k}"><b>${esc(v.label)}</b><small>${esc(v.note)}${hint}</small></button>`;
  }).join("");
  return `<div class="card decision" id="dMeasure">${leverTitle("icon-measure.svg", "How you measure misses", "Outcome")}<div class="tiles" id="meas">${tiles}</div></div>`;
}

function noteCard() {
  const levers = Object.entries(S.levers).map(([k, l]) => `<option value="${k}">${esc(l.label)}</option>`).join("");
  const stages = S.stages.map((g) => `<option>${g}</option>`).join("");
  return `<div class="card" id="dNote"><h4>Note to the board</h4>
    <label class="field small" for="ml">Your main move this quarter</label>
    <select id="ml"><option value="">Choose…</option>${levers}</select>
    <label class="field small" for="ms" style="margin-top:10px">Which part of the AI system does it change?</label>
    <select id="ms"><option value="">Choose…</option>${stages}</select>
    <textarea id="note" placeholder="What do you expect to happen, and why?" style="margin-top:10px"></textarea></div>`;
}

function spendCard(Q) {
  return `<div class="card" id="spendCard"><h4>This quarter's spend, as far as you know</h4><table class="spend" id="spend"></table>
    <div class="err" id="err"></div><div class="foot"><span></span><button class="btn" id="go">Run ${esc(Q.name.split(" ")[0])}</button></div></div>`;
}

/** Price label for an upgrade: the real price if the student found it, otherwise who to ask. */
function priceTag(k) {
  const K = V.known, cars = V.state.cars;
  if (k === "none") return "";
  if (k === "fog_data") return `<span class="price">${money(S.constants.label_cost)}${K.label_needs_fog ? " · only if you run on fog nights" : ""}</span>`;
  const perCar = k === "radar" ? K.radar_per_car : K.lidar_per_car;
  if (!perCar) return `<span class="price unknown">Price unknown: ask Kenji</span>`;
  const downtime = k === "lidar" && K.lidar_downtime ? " · a quarter of the fleet in the shop next quarter" : "";
  return `<span class="price">${money(perCar * cars)} for the fleet${downtime}</span>`;
}

/** Wire up every control on the decision screen. */
function bindDecisionControls(D, refresh) {
  const pickTiles = (id, key) => $$(`#${id} .tile`).forEach((tile) => {
    tile.classList.toggle("on", tile.dataset.k === D[key]);
    tile.onclick = () => { D[key] = tile.dataset.k; pickTiles(id, key); refresh(); };
  });
  pickTiles("svc", "fog_service");
  pickTiles("inv", "invest");
  pickTiles("meas", "measure");

  const slider = $("#t");
  slider.oninput = () => { D.threshold = Number(slider.value); refresh(); };
  const setTeam = (n) => { D.team = Math.max(0, Math.min(20, n)); $("#team").textContent = D.team; refresh(); };
  $("#minus").onclick = () => setTeam(D.team - 1);
  $("#plus").onclick = () => setTeam(D.team + 1);

  $("#ml").onchange = () => { D.main_lever = $("#ml").value; coachCheck(); };
  $("#ms").onchange = () => { D.main_stage = $("#ms").value; coachCheck(); };
  $("#go").onclick = () => runQuarter(D);
}

/** Send the decision, then show the results. */
async function runQuarter(D) {
  D.note = $("#note").value;
  if (!D.main_lever || !D.main_stage) {
    $("#err").textContent = "Name your main move and the part of the AI system it changes.";
    return;
  }
  $("#go").disabled = true;
  try {
    const r = await runApi("/quarter", D);
    V = r.view;
    results(r.quarter);
  } catch (e) {
    $("#err").textContent = e.message;
    $("#go").disabled = false;
  }
}

/** Redraw the distribution chart, the forecast bars and the curve from a /preview response. */
function renderForecast(D, Q, pv, curves) {
  const st = V.state;
  const dprime = STACK_DPRIME[st.stack] + FOG_DATA_GAIN * Math.min(st.fog_data, 4);
  $("#dist").innerHTML = distSvg(dprime, D.threshold)
    .replace("(800 tonight)", `(${Math.round(pv.hazards).toLocaleString()} on a typical fog night)`)
    .replace("(9,600 tonight)", `(${Math.round(pv.lookalikes).toLocaleString()} on a typical fog night)`)
    .replace("of 800", `of ${Math.round(pv.hazards).toLocaleString()}`)
    .replace("of 9,600", `of ${Math.round(pv.lookalikes).toLocaleString()}`);
  $("#bars").innerHTML = D.fog_service === "operate"
    ? recallBar(pv) + flagsBar(pv) + operatorsHint(pv)
    : `<p>You're pausing fog nights: no flags, no stalls, no fares on ${Q.fog_nights} nights.</p>`;
  bindPeople($("#bars"));
  $("#curve").innerHTML = curveSvg(curves, pv);
}

/** Recall against the permit's 95% line. */
function recallBar(pv) {
  const ok = pv.recall >= PERMIT_RECALL;
  return `<div class="barrow"><div class="lbl"><span>Sightings of people double-checked (recall)</span><b class="num">${pct(pv.recall)}</b></div>
    <div class="track"><div class="fill ${ok ? "" : "bad"}" style="width:${pv.recall * 100}%"></div><div class="mark" style="left:95%"></div></div>
    <div class="sub">Permit line at 95%. ${ok ? "You meet the safety rule." : `About ${Math.round(pv.fn).toLocaleString()} sightings of people a night skip a check. That isn't a crash, but about 1 in 250 becomes a close call.`}</div></div>`;
}

/** Flags a night against the team's capacity (a question mark until Marco tells you). */
function flagsBar(pv) {
  const known = pv.capacity != null;
  const over = known && pv.flags > pv.capacity;
  const capacityMark = known ? `<div class="mark" style="left:${Math.min(100, pv.capacity / 60)}%"></div>` : "";
  const stallText = !known
    ? `<span class="chip unknown">Team capacity unknown</span> <button class="linkish" data-talk="marco">Ask Marco</button>`
    : pv.stalls > 0.5 ? `<b style="color:var(--brick-ink)">About ${Math.round(pv.stalls)} cars a night left blocking a lane</b> (permit allows 10).`
    : "No stalls expected.";
  return `<div class="barrow"><div class="lbl"><span>Checks a night vs. what your team can clear</span>
      <b class="num">${Math.round(pv.flags).toLocaleString()}${known ? ` / ${Math.round(pv.capacity).toLocaleString()}` : " / ?"}</b></div>
    <div class="track"><div class="fill ${over ? "bad" : ""}" style="width:${Math.min(100, pv.flags / 60)}%"></div>${capacityMark}</div>
    <div class="sub">Only ${pct(pv.precision)} of checks are real people. This is precision. ${stallText}</div></div>`;
}

const operatorsHint = (pv) => pv.capacity != null && pv.operators_needed_at_permit
  ? `<div class="sub">To double-check 95% on your current sensors, you'd need about <b>${Math.ceil(pv.operators_needed_at_permit)} operators</b>.</div>` : "";

/** The spend table: only costs the student has uncovered; unknown ones link to who knows. */
function renderSpend(D, Q) {
  const K = V.known, cars = V.state.cars;
  const rows = [["Remote-assist team", K.operator_cost ? D.team * K.operator_cost : null, "marco"],
                ["Upgrade", upgradeCost(D, K, cars), "kenji"],
                ["Replay review", D.measure === "replay" ? S.constants.replay_cost : 0]];
  if (D.fog_service === "pause") rows.push(["Fares lost on fog nights", K.pause_per_car_night ? K.pause_per_car_night * cars * Q.fog_nights : null, "ingrid"]);
  const allKnown = rows.every((r) => r[1] != null);
  const total = rows.reduce((sum, r) => sum + (r[1] || 0), 0);
  $("#teamcost").textContent = K.operator_cost ? `${money(D.team * K.operator_cost)} this quarter` : "cost: ask Marco";
  $("#spend").innerHTML = rows.map(([label, value, who]) => `<tr><td>${label}</td><td>${value == null
      ? `<button class="linkish" data-talk="${who}">ask ${esc(char(who).name.split(" ")[0])}</button>` : money(value)}</td></tr>`).join("")
    + `<tr class="total"><td>Total you can see</td><td>${allKnown ? "" : "≥ "}${money(total)}</td></tr>`;
  bindPeople($("#spend"));
}

/** Cost of the chosen upgrade, or null when the student hasn't found the price yet. */
function upgradeCost(D, K, cars) {
  if (D.invest === "none") return 0;
  if (D.invest === "fog_data") return D.fog_service === "operate" ? S.constants.label_cost : 0;
  const perCar = D.invest === "radar" ? K.radar_per_car : K.lidar_per_car;
  return perCar ? perCar * cars : null;
}

/** The guided walk-through on the first quarter only. */
function coachFirstQuarter(D) {
  coach([
    { target: "#dThreshold", text: "This is the same chart as the practice round, but now it's your real fleet. Use the slider to decide how cautious the car should be this quarter.", next: "Next" },
    { target: "#forecast", text: "This forecast shows what one foggy night will look like with your settings. Check whether you're above the city's 95% line and whether your team can keep up. A question mark means you haven't found that number yet.", next: "Next" },
    { target: "#dTeam", text: "Decide how many remote operators to staff. You want enough to check what the car sends them, but each one costs money.", next: "Next" },
    { target: "#dInvest", text: "An upgrade makes the car better at telling people from look-alikes, starting next quarter. Find out the price before you buy.", next: "Next" },
    { target: "#dNote", text: "Tell the board what your main move is, which part of the AI system it changes, and what you expect to happen. They'll ask you about it at the end of the year.", until: () => D.main_lever && D.main_stage, success: "Your plan is on record for the board." },
    { target: "#go", text: "When you're ready, run the quarter and see how it turns out.", next: "Close" },
  ]);
}

/* ---------------------------------------------------------------- results screen */

/** Show what happened in the quarter just played. */
function results(q) {
  const qi = V.quarters.length, r = q.results;
  header(`q${qi}`);
  const finished = V.phase !== "quarter";
  const quarter = S.quarters[qi - 1];
  $("#main").innerHTML = `<div class="page">
    <div class="qbanner"><div class="art" style="background-image:url(/img/${quarter.image})"></div>
      <div class="txt"><div class="kicker-dark">${esc(q.name)} results</div><p class="event">${esc(quarter.event)}</p></div></div>
    <div class="grid2">
      <div class="stack">${r.operated ? confusionCard(r) : ""}${permitCard(r)}${driversCard(r)}</div>
      <div class="stack">${moneyCard(r)}${trustCard(r)}${toldBoardCard(q.decision, finished, qi)}</div>
    </div></div>`;
  $("#next").onclick = route;
}

/** The confusion matrix for the quarter's fog nights; unflagged hazards stay hidden without replay review. */
function confusionCard(r) {
  const c = r.counts, hidden = c.fn == null;
  const missed = hidden ? `skipped a check: you only see the <b>${c.incidents}</b> that became close calls` : "skipped a check (not crashes)";
  const recallLine = r.recall != null ? ` Recall ${pct(r.recall)}.` : " Check rate unknown: you didn't review replays.";
  return `<div class="card"><h3>Your detector on ${r.fog_nights} fog nights</h3>
    <div class="cm"><div></div><div class="h">Double-checked</div><div class="h">Not checked</div>
      <div class="r">Real person</div><div class="cell tp"><b class="num">${c.tp.toLocaleString()}</b>checked by an operator</div>
      <div class="cell fn"><b class="num">${hidden ? "?" : c.fn.toLocaleString()}</b>${missed}</div>
      <div class="r">Harmless shape</div><div class="cell fp"><b class="num">${c.fp.toLocaleString()}</b>false alarms</div>
      <div class="cell tn"><b class="num">${c.tn.toLocaleString()}</b>correctly ignored</div></div>
    <p class="small muted" style="margin-top:10px">Precision ${pct(r.precision)}: of every 10 checks, ${Math.round((r.precision || 0) * 10)} were real people.${recallLine}</p></div>`;
}

/** One permit rule as the student can see it: met, broken, or unknown. */
function permitStat(ok, label, unknownWhy = "") {
  const state = ok == null ? "unknown" : ok ? "good" : "bad";
  const word = ok == null ? "Unknown" : ok ? "Met" : "Broken";
  return `<div class="stat ${state}"><div class="v">${word}</div>${label}${ok == null ? `<div class="small">${unknownWhy}</div>` : ""}</div>`;
}

function permitCard(r) {
  const safety = r.operated
    ? permitStat(r.permit.recall_ok, "Double-check 95% of sightings of people", "Incident reports can't show your check rate.")
    : permitStat(true, "Double-check 95% of sightings of people (paused)");
  const traffic = permitStat(r.permit.stalls_ok, `No more than 10 stalls a night: you had about ${Math.round(r.per_night.stalls)}`);
  return `<div class="card"><h3>Permit check, as far as you can tell</h3><div class="permit-row">${safety}${traffic}</div></div>`;
}

const driversCard = (r) => `<div class="card"><h3>What drove this</h3>${r.notes.map((n) => `<p>${esc(n)}</p>`).join("")}</div>`;

function moneyCard(r) {
  const cost = r.costs;
  const lines = [["Fleet operations", cost.operations], ["Remote-assist team", cost.remote_team], ["Upgrade", cost.upgrade],
                 ["Replay review", cost.replay_review], ["Slower trips from checks", cost.check_delays], ["Close-call investigations", cost.incidents]]
    .filter(([, value]) => value)
    .map(([label, value]) => `<tr><td>${label}</td><td class="neg">−${money(value)}</td></tr>`).join("");
  return `<div class="card"><h3>Money this quarter</h3><table class="money">
    <tr><td>Fares</td><td class="pos">${money(r.revenue)}</td></tr>${lines}
    <tr><td><b>Net</b></td><td class="${r.cash_change >= 0 ? "pos" : "neg"}">${money(r.cash_change)}</td></tr></table></div>`;
}

function trustCard(r) {
  const sign = r.trust_change >= 0 ? "+" : "";
  return `<div class="card"><div class="readout">
    <div class="stat ${r.trust_change >= 0 ? "good" : "bad"}"><div class="v num">${Math.round(V.state.city_trust)}</div>City trust (${sign}${r.trust_change})</div>
    <div class="stat ${r.rider_rating >= 4.4 ? "good" : "bad"}"><div class="v num">${r.rider_rating.toFixed(2)}★</div>Rider rating</div></div></div>`;
}

function toldBoardCard(d, finished, qi) {
  const next = finished ? "Go to the city audit" : `Plan ${esc(S.quarters[qi].name)}`;
  return `<div class="card"><h4>You told the board</h4>
    <p class="small">Main move: <b>${esc(S.levers[d.main_lever]?.label)}</b> (${esc(d.main_stage)}). ${esc(d.note) || "<i>No note.</i>"}</p>
    <div class="foot"><span></span><button class="btn glow" id="next">${next}</button></div></div>`;
}
