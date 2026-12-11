/**
 * Class analytics on the instructor screen: learning gains, time and completion, outcomes,
 * decisions, investigation, the debrief rubric and cost. Hand-built SVG, no libraries.
 *
 * Chart rules (dataviz method): titles state the finding; thin marks with 4px rounded data
 * ends; 2px surface gaps between touching marks; hairline grid; a legend for 2+ series plus
 * sparing direct labels; text never wears a series color; every chart has a hover tooltip
 * and a table view. Colors: Carnegie Red for the one thing that matters, grays for context,
 * a validated 3-hue categorical set for sensors, one-hue teal ramps for ordered levels.
 *
 * Uses $, esc and adminFetch from instructor.js, which loads first. Under node (tests/js) the
 * page code is skipped and only the pure helpers listed at the bottom are exported.
 */
"use strict";

// Page state: the last response, the filters, and the class size typed into the cost projection.
const AN = { data: null, source: null, course: "", semester: "", classSize: 50 };

// Chart colors (see the header for the rules behind them).
const C = {
  axis: "#c9c9cb", pre: "#8a8b8f", accent: "#c41230", context: "#4a4b4e", wash: "rgba(196,18,48,.07)",
  sensor: { vision: "#257de0", hybrid: "#f47230", fusion: "#00b894" },               // validated: all-pairs CVD ΔE ≥ 12.6
  outcome: { all_weather: "#00575a", conditions: "#7fbcbd", clear_only: "#c9c9cb", suspended: "#c41230" },
  level: { shown: "#00575a", partly: "#2f8f90", not_yet: "#7fbcbd", no_evidence: "#c9cacc" },                // validated one-hue ordinal ramp
};
// Text color that stays readable on each fill, for labels drawn inside bars.
const INK_ON = { "#00575a": "#ffffff", "#2f8f90": "#ffffff", "#c41230": "#ffffff", "#7fbcbd": "#0b0b0b", "#c9c9cb": "#0b0b0b",
                 "#257de0": "#ffffff", "#f47230": "#0b0b0b", "#00b894": "#0b0b0b" };

/* ---------------------------------------------------------------- number formats ("—" for a missing value) */

/** A share as a whole percent: 0.404 -> "40%". */
const pct = (x) => (x == null ? "—" : `${Math.round(x * 100)}%`);
/** A change in shares as signed percentage points: 0.213 -> "+21 pts". */
const pts = (x) => (x == null ? "—" : `${x >= 0 ? "+" : "−"}${Math.abs(Math.round(x * 100))} pts`);
/** Dollars: whole dollars with separators from $100 up, cents below. */
const money = (x) => (x == null ? "—" : x >= 100 ? `$${Math.round(x).toLocaleString()}` : `$${x.toFixed(2)}`);
/** Minutes, rounded. */
const mins = (x) => (x == null ? "—" : `${Math.round(x)} min`);
/** A section label with a short semester, for narrow charts: "45-884 A · Spring 2026" -> "45-884 A · S26". */
const shortSection = (s) => s.replace(/(Spring|Summer|Fall) \d{2}(\d{2})$/, (m, season, yy) => ({ Spring: "S", Summer: "U", Fall: "F" }[season] + yy));
/** A label with its first letter lower-cased, so it reads mid-sentence in a chart title. */
const lowerFirst = (s) => s.replace(/^./, (c) => c.toLowerCase());

/* ---------------------------------------------------------------- loading */

/** Fetch analytics for the current source and filters, then draw them. Sample data is the default. */
async function loadAnalytics() {
  const host = $("#analytics");
  if (!host) return;
  if (!AN.source) {
    let saved = null;
    try { saved = sessionStorage.getItem("fog_an_source"); } catch (e) { /* storage blocked: use the default */ }
    AN.source = saved || "sample";
  }
  host.innerHTML = `<div class="an-loading muted">Loading class analytics…</div>`;
  const q = new URLSearchParams({ source: AN.source, course: AN.course, semester: AN.semester });
  const r = await adminFetch(`/api/admin/analytics?${q}`);
  if (!r.ok) { host.innerHTML = `<p class="err">Couldn't load analytics (${r.status}).</p>`; return; }
  AN.data = await r.json();
  drawAnalytics();
}

/** Switch between "sample" and "real" data. The filters reset because the two have different sections. */
function setSource(source) {
  AN.source = source; AN.course = ""; AN.semester = "";
  try { sessionStorage.setItem("fog_an_source", source); } catch (e) { /* only remembered until reload */ }
  loadAnalytics();
}

/* ---------------------------------------------------------------- page */

/** Draw the header, filters and sample-data note, then every chapter (or the empty state). */
function drawAnalytics() {
  const d = AN.data, host = $("#analytics");
  const sample = d.source === "sample";
  host.innerHTML = `
    <div class="an-head">
      <div><h2>Class analytics</h2>
        <p class="muted">How students learn, decide and spend in The Fog Line, by section and semester.</p></div>
      <div class="an-controls">
        <div class="seg" role="group" aria-label="Data source">
          <button data-src="real" class="${sample ? "" : "on"}">Your classes</button>
          <button data-src="sample" class="${sample ? "on" : ""}">Sample data</button></div>
        <label>Course <select id="anCourse"><option value="">All courses</option>${d.options.courses.map((c) => `<option ${c === AN.course ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></label>
        <label>Semester <select id="anSem"><option value="">All semesters</option>${d.options.semesters.map((s) => `<option ${s === AN.semester ? "selected" : ""}>${esc(s)}</option>`).join("")}</select></label>
      </div>
    </div>
    ${sample ? `<div class="sample-band" role="note"><b>Sample data</b> Made-up classes, generated by playing the real game engine with simulated students.
      Nothing here is a real student, and none of it is stored or counted in your costs. Switch to <button class="linkish" data-src="real">Your classes</button> for real results.</div>` : ""}
    ${d.n_runs ? body(d) : emptyState()}`;
  host.querySelectorAll("[data-src]").forEach((b) => b.onclick = () => setSource(b.dataset.src));
  $("#anCourse").onchange = (e) => { AN.course = e.target.value; loadAnalytics(); };
  $("#anSem").onchange = (e) => { AN.semester = e.target.value; loadAnalytics(); };
  if (d.n_runs) { plotAll(d); bindProjection(d); }
}

/** Shown on "Your classes" before any student has played. */
const emptyState = () => `<div class="card an-empty"><h3>No runs yet</h3>
  <p>When students play, their learning gains, choices and costs appear here. Until then, <button class="linkish" data-src="sample">explore the sample data</button> to see what you'll get.</p></div>`;

/** The KPI strip and every chapter, as HTML. The charts are drawn into it afterwards by plotAll(). */
function body(d) {
  return `${kpiStrip(d)}
  ${learningChapter(d)}
  ${timeChapter(d)}
  ${outcomesChapter(d)}
  ${decisionsChapter(d)}
  ${investigationChapter(d)}
  ${rubricChapter(d)}
  ${costChapter(d)}`;
}

/** Pre/post checks: gains by section, confidence intervals, gains by objective and mastery. */
function learningChapter(d) {
  const beforeAfter = (before) => legend([[before, C.pre, "dot"], ["After", C.accent, "dot"]]);
  return chapter("Learning", "Did students get better at the decisions the game teaches? Pre and post checks are six scored items each, on counterbalanced forms.",
    figure("fDumbbell", learningTitle(d), "Average share of check items right, before and after the game, by section", { span: 7, legend: beforeAfter("Before the game") }, tableDumbbell(d))
    + figure("fForest", `Mean gain ${pts(d.learning.overall.mean)} (95% CI ${pts(d.learning.overall.lo)} to ${pts(d.learning.overall.hi)})`,
      "Gain per student, percentage points, with 95% confidence intervals", { span: 5 }, tableForest(d))
    + figure("fLo", loTitle(d), "Share of items right for each learning objective (LO 5 is scored in the debrief)", { span: 6, legend: beforeAfter("Before") }, tableLo(d))
    + figure("fMastery", masteryTitle(d), "Final-screen status for each objective, share of students who reached the debrief", { span: 6, legend: legend([["Shown", C.level.shown], ["Partly", C.level.partly], ["Not yet", C.level.not_yet], ["No evidence", C.level.no_evidence]]) }, tableMastery(d)));
}

/** Where students stop, and how long the game takes. */
function timeChapter(d) {
  return chapter("Time and completion", "How long the game takes and where students stop.",
    figure("fFunnel", funnelTitle(d), "Students reaching each part of the game", { span: 6 }, tableFunnel(d))
    + figure("fHist", `A typical game takes ${mins(d.time.median)}`, "Minutes from sign-in to the final screen, students who finished", { span: 6 }, tableHist(d.time.histogram, "Minutes"))
    + figure("fBoxSection", "Time by section", "Minutes to finish; box = middle half of students, line = median", { span: 6 }, tableBox(d.time.by_course, "section"))
    + figure("fBoxOutcome", timeOutcomeTitle(d), "Minutes to finish, by the city's permit decision", { span: 6 }, tableBox(d.time.by_outcome, "label")));
}

/** The permit decision, final cash and rider rating. */
function outcomesChapter(d) {
  return chapter("Outcomes", "The city's audit and the company's year.",
    figure("fMix", mixTitle(d), "Permit decision after the year, share of students who finished, by section", { span: 12, legend: legend(d.outcomes.order.map((o) => [d.outcomes.labels[o], C.outcome[o]])) }, tableMix(d))
    + figure("fCash", `Students finish with ${money(d.outcomes.cash_median)}M in cash at the median`, "Final cash, $ millions (the company starts with $10M)", { span: 6 }, tableHist(d.outcomes.cash, "Cash ($M)"))
    + figure("fRating", `Median rider rating ${d.outcomes.rating_median?.toFixed(2) ?? "—"}`, "Final rider rating (stars)", { span: 6 }, tableHist(d.outcomes.rating, "Rating")));
}

/** Thresholds against true recall, sensor upgrades, team size and replay review. */
function decisionsChapter(d) {
  // The same sensor legend twice: dots for the scatter plot, squares for the stacked columns.
  const sensorLegend = (shape) => legend(Object.entries(d.decisions.stack_labels).map(([k, l]) => [l, C.sensor[k], shape]));
  return chapter("Decisions", "What students actually set each quarter, and what it got them.",
    figure("fScatter", "Better sensors let students relax the threshold and still clear 95%", "Each dot is one student-quarter run on fog nights: the threshold they set and the true share of real people double-checked", { span: 12, legend: sensorLegend("dot") }, tableScatter(d))
    + figure("fStack", stackTitle(d), "Sensor suite in use each quarter (upgrades take effect the quarter after purchase)", { span: 4, legend: sensorLegend() }, tableStack(d))
    + figure("fTeam", teamTitle(d), "Remote-assist operators staffed; line = median, band = middle half", { span: 4 }, tableTeam(d))
    + figure("fReplay", replayTitle(d), "Share renewed for all weather, by quarters paid for replay review", { span: 4 }, tableReplay(d)));
}

/** Facts found in interviews against outcomes and gains, and who students talk to. */
function investigationChapter(d) {
  return chapter("Investigation", "Interviews are where students find the numbers.",
    figure("fFactsOutcome", factsTitle(d), "Share renewed for all weather, by facts found in interviews", { span: 4 }, tableFacts(d, "all_weather"))
    + figure("fFactsGain", "…and learned more", "Mean pre-to-post gain, percentage points, by facts found", { span: 4 }, tableFacts(d, "gain"))
    + figure("fPeople", peopleTitle(d), "Share of students who interviewed each person", { span: 4 }, tablePeople(d)));
}

/** The board's rubric scores by section. */
function rubricChapter(d) {
  return chapter("The board debrief", "The AI board scores two answers on three dimensions, 0 to 2 each.",
    figure("fRubric", rubricTitle(d), "Mean rubric score by section (0-2)", { span: 12 }, tableRubric(d)));
}

/** Daily spend against the limit, the class-cost projection, and spend by service and section. */
function costChapter(d) {
  return chapter("Cost", "What the AI costs to run, and how close you get to the daily limit.",
    figure("fDaily", dailyTitle(d), `Spend per day students played, with the daily limit ($${d.cost.daily_limit})`, { span: 8 }, tableDaily(d))
    + projectionCard(d)
    + figure("fParts", partsTitle(d), "Total spend by service and model", { span: 6 }, tableParts(d))
    + figure("fPerSection", perSectionTitle(d), "All AI spend in the section ÷ students who started", { span: 6 }, tablePerSection(d)));
}

/** A chapter: a ruled heading with a one-line deck, then a 12-column grid of figures. */
function chapter(title, deck, inner) {
  return `<section class="an-chapter"><div class="an-chead"><h3>${title}</h3><p class="muted">${deck}</p></div><div class="an-grid">${inner}</div></section>`;
}

/** One chart card: a title that states the finding, a subtitle, an optional legend, the plot area and its table. */
function figure(id, title, sub, opts, table) {
  return `<figure class="viz card" style="grid-column: span ${opts.span || 6}" id="${id}">
    <figcaption><h4>${esc(title)}</h4><p>${esc(sub)}</p></figcaption>${opts.legend || ""}
    <div class="plot"></div>
    <details class="vtable"><summary>Table</summary>${table}</details></figure>`;
}

/** A legend from [label, color, shape] items; shape is "dot" or the default square. */
function legend(items) {
  return `<ul class="legend">${items.map(([label, color, shape]) =>
    `<li><span class="key ${shape || "sq"}" style="background:${color}"></span>${esc(label)}</li>`).join("")}</ul>`;
}

/** Six headline numbers across the top. */
function kpiStrip(d) {
  const k = d.kpis;
  const tile = (label, value, note) => `<div class="kpi"><div class="kpi-l">${label}</div><div class="kpi-v num">${value}</div><div class="kpi-n">${note}</div></div>`;
  return `<div class="kpis card">
    ${tile("Students", k.runs.toLocaleString(), `${k.finished.toLocaleString()} finished`)}
    ${tile("Completion", pct(k.completion), "reached the final screen")}
    ${tile("Median time", mins(k.median_minutes), "to finish")}
    ${tile("Learning gain", pts(k.gain.mean), k.gain.lo != null ? `95% CI ${pts(k.gain.lo)} to ${pts(k.gain.hi)}` : "needs two or more students")}
    ${tile("All-weather permits", pct(k.all_weather), "of students who finished")}
    ${tile("AI cost per finished student", money(k.cost_per_finished), `${money(k.cost_total)} in total`)}</div>`;
}

/* ---------------------------------------------------------------- titles that state the finding */

/** How many sections improved, and which gained most. */
function learningTitle(d) {
  const rows = d.learning.by_course;
  if (!rows.length) return "Learning gains appear once students finish";
  const up = rows.filter((r) => r.post > r.pre).length;
  return `${up === rows.length ? "Every section" : `${up} of ${rows.length} sections`} improved; ${rows[0].section} gained most (${pts(rows[0].gain.mean)})`;
}
/** The objective with the biggest pre-to-post gain. */
function loTitle(d) {
  const lo = [...d.learning.by_lo].sort((a, b) => (b.post - b.pre) - (a.post - a.pre));
  return lo.length ? `Biggest gain: ${lowerFirst(lo[0].label)} (${pts(lo[0].post - lo[0].pre)})` : "Gains by objective";
}
/** The objectives most and least often marked "shown". */
function masteryTitle(d) {
  const m = d.learning.mastery.filter((x) => x.n);
  if (!m.length) return "Objective mastery appears after the debrief";
  const s = [...m].sort((a, b) => b.shown / b.n - a.shown / a.n);
  return `Strongest: ${lowerFirst(s[0].label)}; weakest: ${lowerFirst(s[s.length - 1].label)}`;
}
/** The finish rate and the step where the most students drop out. */
function funnelTitle(d) {
  const f = d.funnel, start = f[0].count || 1;
  let worst = null;
  for (let i = 1; i < f.length; i++) { const drop = f[i - 1].count - f[i].count; if (!worst || drop > worst.drop) worst = { drop, at: f[i].label }; }
  return `${pct(f[f.length - 1].count / start)} finish; the biggest drop comes just before the ${lowerFirst(worst.at)}`;
}
/** Whether all-weather students took longer than suspended ones (under 5 minutes apart counts as no real difference). */
function timeOutcomeTitle(d) {
  const b = d.time.by_outcome, aw = b.find((x) => x.outcome === "all_weather"), sus = b.find((x) => x.outcome === "suspended");
  if (!aw || !sus) return "Time by permit decision";
  const gap = Math.round(aw.median - sus.median);
  return Math.abs(gap) < 5 ? `Time barely predicts the outcome: medians differ by ${Math.abs(gap)} min`
    : `All-weather students took ${Math.abs(gap)} min ${gap > 0 ? "longer" : "less"} than suspended ones`;
}
/** The all-weather rate overall and the section that led. */
function mixTitle(d) {
  const mix = d.outcomes.mix;
  if (!mix.length) return "Permit outcomes appear after the audit";
  const share = (m) => m.all_weather / m.n;
  const best = [...mix].sort((a, b) => share(b) - share(a))[0];
  return `${pct(d.kpis.all_weather)} renewed for all weather; ${best.section} led at ${pct(share(best))}`;
}
/** The share running upgraded sensors by Q4. */
function stackTitle(d) {
  const q4 = d.decisions.stack_mix[3], n = q4.vision + q4.hybrid + q4.fusion;
  return n ? `By Q4, ${pct((q4.hybrid + q4.fusion) / n)} had upgraded sensors` : "Sensor choices";
}
/** The largest median team and the quarter it happens in. */
function teamTitle(d) {
  const t = d.decisions.team.filter((x) => x.median != null);
  return t.length ? `Teams peak at ${Math.round(Math.max(...t.map((x) => x.median)))} operators in Q${t.reduce((a, b) => (b.median > a.median ? b : a)).quarter}` : "Team size";
}
/** All-weather rates with replay review every quarter vs never. */
function replayTitle(d) {
  const r = d.decisions.replay;
  if (r.length < 2) return "Replay review and the audit";
  return `Replay every quarter: ${pct(r[r.length - 1].all_weather)} all-weather vs ${pct(r[0].all_weather)} with none`;
}
/** The all-weather rate for students who found the most facts (the next chart's title finishes the sentence). */
function factsTitle(d) {
  const f = d.investigation.by_facts;
  return f.length > 1 ? `Students who found 12+ facts renewed all-weather ${pct(f[f.length - 1].all_weather)} of the time…` : "Facts found and outcomes";
}
/** The character students interview least (the list arrives sorted, most interviewed first). */
function peopleTitle(d) {
  const p = d.investigation.people;
  return p.length ? `${p[p.length - 1].name.split(" ")[0]} is the least-interviewed character (${pct(p[p.length - 1].share)})` : "Who students interview";
}
/** The weakest rubric dimension, averaged over every answer (sections weighted by their answer counts). */
function rubricTitle(d) {
  const g = d.rubric.grid;
  if (!g.length) return "Debrief rubric scores appear after the board debrief";
  const dims = d.rubric.dimensions.map((x) => ({ ...x, mean: g.reduce((s, r) => s + r[x.id] * r.n, 0) / g.reduce((s, r) => s + r.n, 0) }));
  const lo = [...dims].sort((a, b) => a.mean - b.mean)[0];
  return `"${lo.label}" is the weakest dimension (${lo.mean.toFixed(2)} of 2)`;
}
/** The busiest day's spend as a share of the daily limit. */
function dailyTitle(d) {
  const days = d.cost.daily;
  if (!days.length) return "No AI spend yet";
  const peak = days.reduce((a, b) => (b.cost > a.cost ? b : a));
  return `Peak day: ${money(peak.cost)} (${pct(peak.cost / d.cost.daily_limit)} of the daily limit)`;
}
/** The biggest single cost (the list arrives sorted, largest first). */
function partsTitle(d) {
  const p = d.cost.by_part, total = p.reduce((s, x) => s + x.cost, 0);
  return p.length ? `${partName(p[0])} is ${pct(p[0].cost / total)} of all spend` : "Where the money goes";
}
/** The most expensive section per student (sorted by the server). */
function perSectionTitle(d) {
  const r = d.cost.per_course;
  return r.length ? `Most expensive: ${r[0].section} at ${money(r[0].per_student)} per student` : "Cost per student by section";
}
/** A plain name for what an API call was for. */
const partName = (p) => `${{ interview: "Interviews", debrief: "Board debrief", mentor: "Sam (mentor)", tts: "Character voices", stt: "Speech to text" }[p.purpose] || p.purpose}`;
/** A readable model name: "claude-haiku-4-5" -> "Claude Haiku 4.5", "eleven_flash_v2_5" -> "ElevenLabs Flash". */
const modelName = (m) => m.replace("claude-", "Claude ").replace(/-(\d)-(\d)$/, " $1.$2").replace("eleven_flash_v2_5", "ElevenLabs Flash").replace("eleven_multilingual_v2", "ElevenLabs Multilingual").replace("scribe_v2", "ElevenLabs Scribe").replace(/\b(haiku|sonnet|opus|fable)\b/, (w) => w[0].toUpperCase() + w.slice(1));

/* ---------------------------------------------------------------- the projection card */

/** "What will my class cost?": a class-size input whose answer bindProjection() fills in. */
function projectionCard(d) {
  const s = d.cost.per_run_stats;
  return `<div class="card viz proj" style="grid-column: span 4">
    <figcaption><h4>What will my class cost?</h4><p>From the cost per finished student in this data</p></figcaption>
    ${s ? `<label class="proj-in">Students <input id="projN" type="number" min="1" max="500" value="${AN.classSize}"></label>
    <div class="proj-out" id="projOut"></div>` : `<p class="muted">Appears once students finish.</p>`}</div>`;
}

/** Recompute the projected class cost, and its share of the daily limit, as the class size changes. */
function bindProjection(d) {
  const s = d.cost.per_run_stats, input = $("#projN");
  if (!s || !input) return;
  const draw = () => {
    const n = Math.max(1, Number(input.value) || 1);
    AN.classSize = n;
    const share = (s.mean * n) / d.cost.daily_limit;
    $("#projOut").innerHTML = `<div class="kpi-v num">≈ ${money(s.mean * n)}</div>
      <p>${money(s.mean)} per student on average; most students cost between <b>${money(s.p10)}</b> and <b>${money(s.p90)}</b>
        (10th to 90th percentile), mostly depending on whether they turn voices on.</p>
      <div class="meter"><span style="width:${Math.min(100, share * 100)}%;background:${share > 0.8 ? C.accent : C.level.partly}"></span></div>
      <p class="small muted">${pct(share)} of the $${d.cost.daily_limit} daily limit if everyone plays the same day.${share > 1 ? " <b>Raise the limit before class.</b>" : ""}</p>`;
  };
  input.oninput = draw;
  draw();
}

/* ---------------------------------------------------------------- tables (the accessible view of every chart) */

/** A plain table from a header list and rows of values (every value is escaped). */
const table = (head, rows) => `<table class="audit"><tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr>${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table>`;
// One table per chart, named after its figure: tableDumbbell is the "Table" view of #fDumbbell, and so on.
const tableDumbbell = (d) => table(["Section", "Students", "Before", "After", "Gain"], d.learning.by_course.map((r) => [r.section, r.n, pct(r.pre), pct(r.post), pts(r.gain.mean)]));
const tableForest = (d) => table(["Section", "Gain", "95% CI low", "95% CI high"], d.learning.by_course.map((r) => [r.section, pts(r.gain.mean), pts(r.gain.lo), pts(r.gain.hi)]));
const tableLo = (d) => table(["Objective", "Before", "After"], d.learning.by_lo.map((r) => [`LO${r.lo} ${r.label}`, pct(r.pre), pct(r.post)]));
const tableMastery = (d) => table(["Objective", "Shown", "Partly", "Not yet", "No evidence"], d.learning.mastery.map((r) => [`LO${r.lo} ${r.label}`, r.shown, r.partly, r.not_yet, r.no_evidence || 0]));
const tableFunnel = (d) => table(["Part", "Students", "Of starters"], d.funnel.map((f) => [f.label, f.count, pct(f.count / (d.funnel[0].count || 1))]));
const tableHist = (bins, label) => table([label, "Students"], bins.map((b) => [`${+b.lo.toFixed(2)} to ${+b.hi.toFixed(2)}`, b.count]));
const tableBox = (rows, key) => table(["Group", "Students", "Min", "25th pct", "Median", "75th pct", "Max"], rows.map((r) => [r[key], r.n, ...["min", "q1", "median", "q3", "max"].map((k) => Math.round(r[k]))]));
const tableMix = (d) => table(["Section", "Students", ...d.outcomes.order.map((o) => d.outcomes.labels[o])], d.outcomes.mix.map((m) => [m.section, m.n, ...d.outcomes.order.map((o) => m[o])]));
const tableScatter = (d) => table(["Sensors", "Student-quarters", "Met 95%"], Object.entries(d.decisions.stack_labels).map(([k, l]) => {
  const p = d.decisions.points.filter((x) => x.stack === k);
  return [l, p.length, pct(p.filter((x) => x.recall >= d.decisions.permit_recall).length / (p.length || 1))];
}));
const tableStack = (d) => table(["Quarter", ...Object.values(d.decisions.stack_labels)], d.decisions.stack_mix.map((q) => [`Q${q.quarter}`, q.vision, q.hybrid, q.fusion]));
const tableTeam = (d) => table(["Quarter", "25th pct", "Median", "75th pct"], d.decisions.team.map((q) => [`Q${q.quarter}`, q.q1 ?? "—", q.median ?? "—", q.q3 ?? "—"]));
const tableReplay = (d) => table(["Replay quarters", "Students", "All weather"], d.decisions.replay.map((r) => [r.replays, r.n, pct(r.all_weather)]));
const tableFacts = (d, key) => table(["Facts found", "Students", key === "gain" ? "Mean gain" : "All weather"], d.investigation.by_facts.map((r) => [r.label, r.n, key === "gain" ? pts(r.gain) : pct(r.all_weather)]));
const tablePeople = (d) => table(["Person", "Interviewed"], d.investigation.people.map((p) => [p.name, pct(p.share)]));
const tableRubric = (d) => table(["Section", "Answers", ...d.rubric.dimensions.map((x) => x.label)], d.rubric.grid.map((r) => [r.section, r.n, ...d.rubric.dimensions.map((x) => r[x.id].toFixed(2))]));
const tableDaily = (d) => table(["Date", "Spend"], d.cost.daily.map((x) => [x.date, money(x.cost)]));
const tableParts = (d) => table(["Service", "Model", "Spend"], d.cost.by_part.map((p) => [partName(p), modelName(p.model), money(p.cost)]));
const tablePerSection = (d) => table(["Section", "Students", "Total", "Per student"], d.cost.per_course.map((r) => [r.section, r.students, money(r.total), money(r.per_student)]));

/* ---------------------------------------------------------------- SVG primitives */

/** A linear scale from the data range [d0, d1] to the pixel range [r0, r1]. */
const lin = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / ((d1 - d0) || 1)) * (r1 - r0);
/** A round tick step (1, 2, 5 or 10 times a power of ten) giving about `count` ticks over `span`. */
function step(span, count) {
  const raw = span / Math.max(1, count), mag = 10 ** Math.floor(Math.log10(raw || 1)), e = raw / mag;
  return mag * (e >= 7.5 ? 10 : e >= 3.5 ? 5 : e >= 1.5 ? 2 : 1);
}
/** Tick values on round numbers from lo to hi. The 1e-9 nudges absorb floating-point error at the ends. */
function ticks(lo, hi, count = 5) {
  const s = step(hi - lo, count), out = [];
  for (let v = Math.ceil(lo / s - 1e-9) * s; v <= hi + 1e-9; v += s) out.push(+v.toFixed(10));
  return out;
}
/** The opening <svg> tag, labeled for screen readers. */
const svgOpen = (w, h, label) => `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(label)}">`;
/** An SVG text label; o.anchor, o.cls, o.fill and o.base set alignment, class, color and baseline. */
const text = (x, y, s, o = {}) => `<text x="${x}" y="${y}" ${o.anchor ? `text-anchor="${o.anchor}"` : ""} class="${o.cls || "tick"}" ${o.fill ? `fill="${o.fill}"` : ""} ${o.base ? `dominant-baseline="${o.base}"` : ""}>${esc(s)}</text>`;
/** The attribute that gives a mark its hover tooltip. */
const tip = (s) => `data-tip="${esc(s)}"`;

/** A horizontal bar from x0 to x1 with a 4px rounded data end (square at the baseline). */
function barH(x0, y, x1, h, r = 4) {
  const w = x1 - x0; if (w <= 0) return "";
  r = Math.min(r, w, h / 2);
  return `M${x0},${y}H${x1 - r}Q${x1},${y} ${x1},${y + r}V${y + h - r}Q${x1},${y + h} ${x1 - r},${y + h}H${x0}Z`;
}
/** A column from the baseline y0 up to y1 with a rounded top. */
function colV(x, y1, w, y0, r = 4) {
  const h = y0 - y1; if (h <= 0) return "";
  r = Math.min(r, h, w / 2);
  return `M${x},${y0}V${y1 + r}Q${x},${y1} ${x + r},${y1}H${x + w - r}Q${x + w},${y1} ${x + w},${y1 + r}V${y0}Z`;
}
/** A block with all four corners rounded (segments of a 100% bar, heatmap cells). */
const block = (x, y, w, h, r = 4) => (w <= 0 ? "" : `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(r, w / 2)}"`);
/** Whether a plot is too narrow for full-length row labels. */
const narrow = (el) => el.clientWidth < 560;
/** Row labels shorten on narrow screens ("45-884 A · S26"). */
const fit = (el, label) => (narrow(el) ? shortSection(String(label)) : label);
/** The row-label column's width: as asked for, but at most 118px on narrow screens. */
const labelWidth = (el, labelW) => (narrow(el) ? Math.min(labelW, 118) : labelW);
/** A rough text width in pixels (about 0.56em per character), to decide whether a label fits inside a bar. */
const textWidth = (s, size = 12) => String(s).length * size * 0.56;
/** A right-aligned row label ending at x. */
const rowLabel = (x, y, label) => text(x, y, label, { anchor: "end", base: "middle", cls: "rowlabel" });

/** Vertical gridlines with tick labels below, for a horizontal value axis. */
function xAxis(x, ts, y0, y1, fmt) {
  return ts.map((v) => `<line x1="${x(v)}" x2="${x(v)}" y1="${y0}" y2="${y1}" class="gridline"/>${text(x(v), y1 + 16, fmt(v), { anchor: "middle" })}`).join("");
}
/** Horizontal gridlines with tick labels on the left, for a vertical value axis. */
function yAxis(y, ts, x0, x1, fmt) {
  return ts.map((v) => `<line x1="${x0}" x2="${x1}" y1="${y(v)}" y2="${y(v)}" class="gridline"/>${text(x0 - 8, y(v), fmt(v), { anchor: "end", base: "middle" })}`).join("");
}

/* ---------------------------------------------------------------- chart forms */

/** Before → after per row: a gray dot, a connecting line and a red dot, with a label at the right end. */
function dumbbell(el, rows, { fmt = pct, labelW = 190 } = {}) {
  const W = el.clientWidth, rowH = 32, top = 24, H = top + rows.length * rowH + 26, L = labelWidth(el, labelW), R = 56;
  const lo = Math.max(0, Math.floor(Math.min(...rows.map((r) => r.a)) * 10) / 10 - 0.1), hi = Math.min(1, Math.ceil(Math.max(...rows.map((r) => r.b)) * 10) / 10 + 0.05);
  const x = lin(lo, hi, L, W - R), ts = ticks(lo, hi, 5);
  let s = svgOpen(W, H, "Before and after") + xAxis(x, ts, top, H - 26, fmt);
  rows.forEach((r, i) => {
    const y = top + i * rowH + rowH / 2;
    s += rowLabel(L - 12, y, fit(el, r.label));
    s += `<line x1="${x(r.a)}" x2="${x(r.b)}" y1="${y}" y2="${y}" stroke="#bdbdbd" stroke-width="2" stroke-linecap="round"/>`;
    s += `<circle cx="${x(r.a)}" cy="${y}" r="5.5" fill="${C.pre}" stroke="#fff" stroke-width="2" ${tip(r.tipA)}/>`;
    s += `<circle cx="${x(r.b)}" cy="${y}" r="6.5" fill="${C.accent}" stroke="#fff" stroke-width="2" ${tip(r.tipB)}/>`;
    s += text(x(Math.max(r.a, r.b)) + 12, y, r.end, { base: "middle", cls: "endlabel" });
  });
  el.innerHTML = s + "</svg>";
}

/** Mean with a 95% CI per row, a zero line and the overall mean. */
function forest(el, rows, overall) {
  const W = el.clientWidth, rowH = 32, top = 24, H = top + rows.length * rowH + 26, L = 104, R = 64;
  const lo = Math.min(0, ...rows.map((r) => r.lo ?? r.mean)), hi = Math.max(...rows.map((r) => r.hi ?? r.mean));
  const x = lin(lo - 0.02, hi + 0.02, L, W - R), ts = ticks(lo - 0.02, hi + 0.02, 4);
  let s = svgOpen(W, H, "Mean gain with confidence intervals") + xAxis(x, ts.filter((v) => x(v) >= L), top, H - 26, (v) => `${Math.round(v * 100)}`);
  s += `<line x1="${x(0)}" x2="${x(0)}" y1="${top}" y2="${H - 26}" stroke="#9a9a9a" stroke-width="1"/>`;
  if (overall?.mean != null) {
    s += `<rect x="${x(overall.lo)}" y="${top}" width="${Math.max(0, x(overall.hi) - x(overall.lo))}" height="${H - 26 - top}" fill="${C.wash}"/>`;
    s += `<line x1="${x(overall.mean)}" x2="${x(overall.mean)}" y1="${top}" y2="${H - 26}" stroke="${C.accent}" stroke-width="1"/>`;
    s += text(x(overall.mean), top - 8, `All students ${pts(overall.mean)}`, { anchor: "middle", cls: "tick" });
  }
  rows.forEach((r, i) => {
    const y = top + i * rowH + rowH / 2;
    s += rowLabel(L - 10, y, shortSection(r.label));
    if (r.lo != null) s += `<line x1="${x(r.lo)}" x2="${x(r.hi)}" y1="${y}" y2="${y}" stroke="${C.context}" stroke-width="2" stroke-linecap="round"/>`;
    s += `<circle cx="${x(r.mean)}" cy="${y}" r="5.5" fill="${C.accent}" stroke="#fff" stroke-width="2" ${tip(`${r.label}\nGain ${pts(r.mean)}\n95% CI ${pts(r.lo)} to ${pts(r.hi)}\n${r.n} students`)}/>`;
    s += text(W - R + 10, y, `${pts(r.mean)}`, { base: "middle", cls: "endlabel" });
  });
  el.innerHTML = s + "</svg>";
}

/** 100% bars, one row per group, segments labeled inside when they fit. */
function stacked100(el, rows, keys, { labelW = 190, barH: bh = 26 } = {}) {
  const W = el.clientWidth, gap = 12, H = rows.length * (bh + gap) + 4, L = labelWidth(el, labelW), R = 8;
  const x = lin(0, 1, L, W - R);
  let s = svgOpen(W, H, "Shares");
  rows.forEach((r, i) => {
    const y = i * (bh + gap) + 2, total = keys.reduce((t, k) => t + (r[k.id] || 0), 0) || 1;
    s += rowLabel(L - 12, y + bh / 2, fit(el, r.label));
    let acc = 0;
    keys.forEach((k) => {
      const v = (r[k.id] || 0) / total; if (!v) return;
      const x0 = x(acc) + (acc ? 1 : 0), x1 = x(acc + v) - (acc + v < 0.999 ? 1 : 0);
      s += `${block(x0, y, x1 - x0, bh)} fill="${k.color}" ${tip(`${r.label}\n${k.label}: ${pct(v)} (${r[k.id]})`)}/>`;
      const lab = pct(v);
      if (x1 - x0 > textWidth(lab) + 14) s += text(x0 + 8, y + bh / 2, lab, { base: "middle", cls: "inlabel", fill: INK_ON[k.color] || "#fff" });
      acc += v;
    });
  });
  el.innerHTML = s + "</svg>";
}

/** Columns for a histogram (2px gaps), with an optional marker line. */
function histogramChart(el, bins, { fmtX = (v) => v, marker, color = C.context, every = 2 } = {}) {
  const W = el.clientWidth, H = 210, L = 40, R = 10, T = 18, B = 26;
  const max = Math.max(1, ...bins.map((b) => b.count));
  const x = lin(bins[0].lo, bins[bins.length - 1].hi, L, W - R), y = lin(0, max, H - B, T), ts = ticks(0, max, 4);
  let s = svgOpen(W, H, "Distribution") + yAxis(y, ts, L, W - R, (v) => v);
  bins.forEach((b, i) => {
    const x0 = x(b.lo) + 1, w = Math.max(1, x(b.hi) - x(b.lo) - 2);
    s += `<path d="${colV(x0, y(b.count), w, y(0))}" fill="${color}" ${tip(`${fmtX(b.lo)} to ${fmtX(b.hi)}: ${b.count} students`)}/>`;
    if (i % every === 0) s += text(x(b.lo), H - B + 16, fmtX(b.lo), { anchor: "middle" });
  });
  s += `<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" stroke="${C.axis}"/>`;
  if (marker?.value != null) {
    const mx = x(marker.value);
    s += `<line x1="${mx}" x2="${mx}" y1="${T - 6}" y2="${H - B}" stroke="${C.accent}" stroke-width="2"/>${text(mx + 6, T - 2, marker.label, { cls: "endlabel" })}`;
  }
  el.innerHTML = s + "</svg>";
}

/** Horizontal box plots: whisker min to max, box for the middle half, red tick at the median. */
function boxRows(el, rows, key, { fmt = (v) => Math.round(v), labelW = 190 } = {}) {
  const W = el.clientWidth, rowH = 30, T = 6, H = T + rows.length * rowH + 26, L = labelWidth(el, labelW), R = 46;
  const lo = Math.min(...rows.map((r) => r.min)), hi = Math.max(...rows.map((r) => r.max));
  const x = lin(Math.floor(lo / 10) * 10, Math.ceil(hi / 10) * 10, L, W - R), ts = ticks(Math.floor(lo / 10) * 10, Math.ceil(hi / 10) * 10, 6);
  let s = svgOpen(W, H, "Box plots") + xAxis(x, ts, T, H - 26, fmt);
  rows.forEach((r, i) => {
    const y = T + i * rowH + rowH / 2;
    s += rowLabel(L - 12, y, fit(el, r[key]));
    s += `<line x1="${x(r.min)}" x2="${x(r.max)}" y1="${y}" y2="${y}" stroke="#bdbdbd" stroke-width="1.5"/>`;
    s += `${block(x(r.q1), y - 8, Math.max(2, x(r.q3) - x(r.q1)), 16)} fill="#e4e4e6" ${tip(`${r[key]}\nMedian ${fmt(r.median)} · middle half ${fmt(r.q1)}–${fmt(r.q3)}\nRange ${fmt(r.min)}–${fmt(r.max)} · ${r.n} students`)}/>`;
    s += `<line x1="${x(r.median)}" x2="${x(r.median)}" y1="${y - 9}" y2="${y + 9}" stroke="${C.accent}" stroke-width="2.5" stroke-linecap="round"/>`;
    s += text(W - R + 10, y, fmt(r.median), { base: "middle", cls: "endlabel" });
  });
  s += text(W - R + 10, H - 10, "median", { cls: "tick faint" });
  el.innerHTML = s + "</svg>";
}

/** Horizontal bars with values at the tip (optional avatar per row). */
function barsH(el, rows, { fmt = pct, max, labelW = 190, color = C.context, avatars = false } = {}) {
  const W = el.clientWidth, rowH = avatars ? 40 : 30, H = rows.length * rowH + 4, L = labelWidth(el, labelW), R = 64, bh = 14;
  const x = lin(0, max ?? Math.max(...rows.map((r) => r.value)), L, W - R);
  let s = svgOpen(W, H, "Bars");
  rows.forEach((r, i) => {
    const y = i * rowH + rowH / 2;
    if (avatars) s += `<image href="/img/${r.avatar}" x="${L - 40}" y="${y - 15}" width="30" height="30" clip-path="circle(15px at 15px 15px)"/>`;
    s += rowLabel(L - (avatars ? 50 : 12), y, r.label);
    s += `<path d="${barH(L, y - bh / 2, x(r.value), bh)}" fill="${r.color || color}" ${tip(r.tip || `${r.label}: ${fmt(r.value)}`)}/>`;
    s += text(x(r.value) + 8, y, fmt(r.value), { base: "middle", cls: "endlabel" });
  });
  el.innerHTML = s + "</svg>";
}

/** Columns for categories, values on the caps. */
function columns(el, rows, { fmt = pct, max, highlight, signed = false } = {}) {
  const W = el.clientWidth, H = 236, L = 10, R = 10, T = 22, B = 46;
  const vals = rows.map((r) => r.value ?? 0), top = max ?? Math.max(...vals) * 1.12, bottom = Math.min(0, ...vals);
  const y = lin(bottom, top, H - B, T), band = (W - L - R) / rows.length, w = Math.min(44, band * 0.6);
  let s = svgOpen(W, H, "Columns");
  rows.forEach((r, i) => {
    const cx = L + band * i + band / 2, v = r.value ?? 0;
    s += `<path d="${colV(cx - w / 2, y(Math.max(v, 0)), w, y(0))}" fill="${i === highlight ? C.accent : C.context}" ${tip(r.tip)}/>`;
    s += text(cx, y(Math.max(v, 0)) - 7, signed ? pts(v) : fmt(v), { anchor: "middle", cls: "endlabel" });
    s += text(cx, H - B + 16, r.label, { anchor: "middle" }) + text(cx, H - B + 31, `n=${r.n}`, { anchor: "middle", cls: "tick faint" });
  });
  s += `<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" stroke="${C.axis}"/>`;
  el.innerHTML = s + "</svg>";
}

/** 100% columns per quarter, segments by sensor. */
function stackedColumns(el, rows, keys) {
  const W = el.clientWidth, H = 220, L = 34, R = 6, T = 8, B = 26;
  const y = lin(0, 1, H - B, T), band = (W - L - R) / rows.length, w = Math.min(46, band * 0.62);
  let s = svgOpen(W, H, "Sensor mix") + yAxis(y, [0, 0.5, 1], L, W - R, pct);
  rows.forEach((r, i) => {
    const x0 = L + band * i + (band - w) / 2, total = keys.reduce((t, k) => t + r[k.id], 0) || 1;
    let acc = 0;
    keys.forEach((k) => {
      const v = r[k.id] / total; if (!v) return;
      const y0 = y(acc) - (acc ? 1 : 0), y1 = y(acc + v) + (acc + v < 0.999 ? 1 : 0);
      s += `${block(x0, y1, w, Math.max(1, y0 - y1))} fill="${k.color}" ${tip(`Q${r.quarter} · ${k.label}: ${pct(v)} (${r[k.id]})`)}/>`;
      acc += v;
    });
    s += text(x0 + w / 2, H - B + 16, `Q${r.quarter}`, { anchor: "middle" });
  });
  el.innerHTML = s + "</svg>";
}

/** Median line with an IQR band across quarters. */
function lineBand(el, rows) {
  const W = el.clientWidth, H = 220, L = 34, R = 24, T = 14, B = 26;
  const ok = rows.filter((r) => r.median != null);
  const hi = Math.max(...ok.map((r) => r.q3)) + 1;
  const x = lin(1, 4, L + 14, W - R - 10), y = lin(0, hi, H - B, T), ts = ticks(0, hi, 4);
  let s = svgOpen(W, H, "Team size") + yAxis(y, ts, L, W - R, (v) => v);
  const band = ok.map((r) => `${x(r.quarter)},${y(r.q3)}`).join(" ") + " " + [...ok].reverse().map((r) => `${x(r.quarter)},${y(r.q1)}`).join(" ");
  s += `<polygon points="${band}" fill="${C.wash}"/>`;
  s += `<polyline points="${ok.map((r) => `${x(r.quarter)},${y(r.median)}`).join(" ")}" fill="none" stroke="${C.accent}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
  ok.forEach((r) => {
    s += `<circle cx="${x(r.quarter)}" cy="${y(r.median)}" r="5" fill="${C.accent}" stroke="#fff" stroke-width="2" ${tip(`Q${r.quarter}: median ${r.median} operators\nmiddle half ${r.q1}–${r.q3}`)}/>`;
    s += text(x(r.quarter), y(r.median) - 12, r.median, { anchor: "middle", cls: "endlabel" }) + text(x(r.quarter), H - B + 16, `Q${r.quarter}`, { anchor: "middle" });
  });
  el.innerHTML = s + "</svg>";
}

/** Threshold vs true recall, colored by sensor suite, with the permit line. */
function scatter(el, points, permit) {
  const W = el.clientWidth, H = 360, L = 48, R = 140, T = 14, B = 34;
  const ylo = Math.max(0.6, Math.floor(Math.min(...points.map((p) => p.recall)) * 20) / 20);
  const xmax = Math.min(1, Math.ceil(Math.max(...points.map((p) => p.t)) * 10) / 10);
  const x = lin(0, xmax, L, W - R), y = lin(ylo, 1, H - B, T);
  let s = svgOpen(W, H, "Threshold and recall");
  s += `<rect x="${L}" y="${y(permit)}" width="${W - R - L}" height="${y(ylo) - y(permit)}" fill="${C.wash}"/>`;
  s += xAxis(x, ticks(0, xmax, 6), T, H - B, (v) => v.toFixed(1));
  s += yAxis(y, ticks(ylo, 1, 5), L, W - R, pct);
  s += `<line x1="${L}" x2="${W - R}" y1="${y(permit)}" y2="${y(permit)}" stroke="${C.accent}" stroke-width="2"/>`;
  s += text(W - R + 8, y(permit), "City's 95% rule", { base: "middle", cls: "endlabel" }) + text(W - R + 8, y(permit) + 16, "Below: breaks the permit", { base: "middle", cls: "tick" });
  s += text((L + W - R) / 2, H - 4, "Threshold set (higher = less cautious)", { anchor: "middle", cls: "axislabel" });
  s += `<g class="scatter-dots">${points.map((p, i) => `<circle cx="${x(p.t).toFixed(1)}" cy="${y(Math.max(ylo, p.recall)).toFixed(1)}" r="3.5" fill="${C.sensor[p.stack]}" fill-opacity=".62" stroke="#fff" stroke-width="1" data-i="${i}"/>`).join("")}</g>`;
  el.innerHTML = s + "</svg>";
  // Nearest-dot hover: dots are small, so the hit target is a 14px radius around the cursor.
  const svg = el.querySelector("svg"), labels = AN.data.decisions.stack_labels;
  svg.onmousemove = (e) => {
    const rect = svg.getBoundingClientRect(), mx = e.clientX - rect.left, my = e.clientY - rect.top;
    let best = null, bd = 196;
    points.forEach((p) => { const dx = x(p.t) - mx, dy = y(Math.max(ylo, p.recall)) - my, dd = dx * dx + dy * dy; if (dd < bd) { bd = dd; best = p; } });
    if (best) showTip(e, `${labels[best.stack]}\nThreshold ${best.t.toFixed(2)} · true recall ${(best.recall * 100).toFixed(1)}%\n${best.recall >= permit ? "Met the 95% rule" : "Below the 95% rule"}`);
    else hideTip();
  };
  svg.onmouseleave = hideTip;
}

/** Section × dimension heatmap with values in the cells (one-hue teal ramp). */
function heatmap(el, rows, dims, max) {
  const W = el.clientWidth, L = narrow(el) ? 118 : 200, T = 30, cellH = 30, gap = 2, H = T + rows.length * (cellH + gap);
  const cw = (W - L) / dims.length;
  // Blend from a pale teal (0) to the darkest teal (max), channel by channel.
  const shade = (v) => { const t = Math.max(0, Math.min(1, v / max)); const pale = [227, 241, 241], dark = [0, 87, 90];
    return `rgb(${pale.map((c, i) => Math.round(c + (dark[i] - c) * t)).join(",")})`; };
  let s = svgOpen(W, H, "Rubric heatmap");
  dims.forEach((d, j) => { s += text(L + j * cw + cw / 2, T - 12, d.label, { anchor: "middle", cls: "rowlabel" }); });
  rows.forEach((r, i) => {
    const y = T + i * (cellH + gap);
    s += rowLabel(L - 12, y + cellH / 2, fit(el, r.section));
    dims.forEach((d, j) => {
      const v = r[d.id], fill = shade(v);
      s += `${block(L + j * cw + 1, y, cw - 2, cellH)} fill="${fill}" ${tip(`${r.section}\n${d.label}: ${v.toFixed(2)} of ${max} (${r.n} answers)`)}/>`;
      s += text(L + j * cw + cw / 2, y + cellH / 2, v.toFixed(2), { anchor: "middle", base: "middle", cls: "inlabel", fill: v / max > 0.5 ? "#fff" : "#0b0b0b" });
    });
  });
  el.innerHTML = s + "</svg>";
}

/** Spend per day with the daily limit. */
function dailyChart(el, days, limit) {
  const W = el.clientWidth, H = 240, L = 46, R = 120, T = 16, B = 40;
  const max = Math.max(limit, ...days.map((d) => d.cost)) * 1.08;
  const y = lin(0, max, H - B, T), band = (W - L - R) / Math.max(1, days.length), w = Math.max(2, Math.min(22, band - 2));
  let s = svgOpen(W, H, "Daily spend") + yAxis(y, ticks(0, max, 4), L, W - R, (v) => `$${v}`);
  let lastMonth = "";
  days.forEach((d, i) => {
    const x0 = L + band * i + (band - w) / 2, hot = d.cost > 0.8 * limit;
    s += `<path d="${colV(x0, y(d.cost), w, y(0))}" fill="${hot ? C.accent : C.context}" ${tip(`${d.date}: ${money(d.cost)}\n${pct(d.cost / limit)} of the daily limit`)}/>`;
    // Label the axis once per month, at the first day played in it.
    const month = d.date.slice(0, 7);
    if (month !== lastMonth) { s += text(x0, H - B + 16, new Date(d.date + "T12:00").toLocaleDateString(undefined, { month: "short", year: "2-digit" })); lastMonth = month; }
  });
  s += `<line x1="${L}" x2="${W - R}" y1="${y(limit)}" y2="${y(limit)}" stroke="${C.accent}" stroke-width="2"/>`;
  s += text(W - R + 8, y(limit), `Daily limit $${limit}`, { base: "middle", cls: "endlabel" });
  s += `<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" stroke="${C.axis}"/>`;
  s += text(L, H - 6, "Days with no play are left out", { cls: "tick faint" });
  el.innerHTML = s + "</svg>";
}

/* ---------------------------------------------------------------- drawing everything */

/** Draw every chart into its figure. Charts measure their figure, so this runs after the HTML is in the page (and on resize). */
function plotAll(d) {
  plotLearning(d.learning);
  plotTime(d);
  plotOutcomes(d.outcomes);
  plotDecisions(d.decisions);
  plotInvestigation(d.investigation);
  if (d.rubric.grid.length) heatmap(plotEl("fRubric"), d.rubric.grid, d.rubric.dimensions, d.rubric.max);
  else empty(plotEl("fRubric"), "Appears after the board debrief.");
  plotCost(d.cost);
}

/** The plot area of figure `id`. */
const plotEl = (id) => $(`#${id} .plot`);
/** A short note in place of a chart that has no data yet. */
const empty = (el, msg) => { el.innerHTML = `<p class="muted small an-none">${esc(msg)}</p>`; };
/** The same note in several figures. */
const emptyAll = (ids, msg) => ids.forEach((id) => empty(plotEl(id), msg));

/** Learning chapter: gains by section, the forest plot, gains by objective, mastery. */
function plotLearning(L) {
  if (L.by_course.length) {
    dumbbell(plotEl("fDumbbell"), L.by_course.map((r) => ({ label: r.section, a: r.pre, b: r.post, end: pct(r.post),
      tipA: `${r.section}\nBefore: ${pct(r.pre)} right`, tipB: `${r.section}\nAfter: ${pct(r.post)} right\n${r.n} students`})));
    forest(plotEl("fForest"), L.by_course.map((r) => ({ label: r.section, mean: r.gain.mean, lo: r.gain.lo, hi: r.gain.hi, n: r.n })), L.overall);
  } else emptyAll(["fDumbbell", "fForest"], "Needs students who finished both checks.");
  if (L.by_lo.length) dumbbell(plotEl("fLo"), L.by_lo.map((r) => ({ label: `LO${r.lo} ${r.label}`, a: r.pre, b: r.post, end: pts(r.post - r.pre),
    tipA: `LO${r.lo} before: ${pct(r.pre)}`, tipB: `LO${r.lo} after: ${pct(r.post)}` })), { labelW: 170 });
  else empty(plotEl("fLo"), "Needs students who finished both checks.");
  if (L.mastery.some((m) => m.n)) stacked100(plotEl("fMastery"), L.mastery.map((m) => ({ label: `LO${m.lo} ${m.label}`, ...m })),
    [{ id: "shown", label: "Shown", color: C.level.shown }, { id: "partly", label: "Partly", color: C.level.partly }, { id: "not_yet", label: "Not yet", color: C.level.not_yet }, { id: "no_evidence", label: "No evidence", color: C.level.no_evidence }], { labelW: 170 });
  else empty(plotEl("fMastery"), "Appears after students reach the debrief.");
}

/** Time chapter: the funnel (always drawn), the time histogram and the two box plots. */
function plotTime(d) {
  const start = d.funnel[0].count || 1;
  barsH(plotEl("fFunnel"), d.funnel.map((f, i) => ({ label: f.label, value: f.count / start, color: i === d.funnel.length - 1 ? C.accent : C.context,
    tip: `${f.label}: ${f.count} students (${pct(f.count / start)} of starters)` })), { max: 1, labelW: 120 });
  if (d.time.by_course.length) {
    histogramChart(plotEl("fHist"), d.time.histogram, { fmtX: (v) => v, marker: { value: d.time.median, label: `Median ${mins(d.time.median)}` } });
    boxRows(plotEl("fBoxSection"), d.time.by_course, "section");
    boxRows(plotEl("fBoxOutcome"), d.time.by_outcome, "label", { labelW: 150 });
  } else emptyAll(["fHist", "fBoxSection", "fBoxOutcome"], "Appears once students finish.");
}

/** Outcomes chapter: permit mix by section, final cash and rider rating. */
function plotOutcomes(O) {
  if (O.mix.length) {
    stacked100(plotEl("fMix"), O.mix.map((m) => ({ label: m.section, ...m })), O.order.map((o) => ({ id: o, label: O.labels[o], color: C.outcome[o] })), { labelW: 200 });
    histogramChart(plotEl("fCash"), O.cash, { fmtX: (v) => `$${v}`, marker: { value: O.cash_median, label: `Median $${O.cash_median.toFixed(1)}M` }, every: 4 });
    histogramChart(plotEl("fRating"), O.rating, { fmtX: (v) => v.toFixed(1), marker: { value: O.rating_median, label: `Median ${O.rating_median.toFixed(2)}` }, every: 4 });
  } else emptyAll(["fMix", "fCash", "fRating"], "Appears after the city's audit.");
}

/** Decisions chapter: threshold vs recall, sensor mix, team size and replay review. */
function plotDecisions(D) {
  const sensors = Object.entries(D.stack_labels).map(([id, label]) => ({ id, label, color: C.sensor[id] }));
  if (D.points.length) {
    scatter(plotEl("fScatter"), D.points, D.permit_recall);
    stackedColumns(plotEl("fStack"), D.stack_mix, sensors);
    lineBand(plotEl("fTeam"), D.team);
  } else emptyAll(["fScatter", "fStack", "fTeam"], "Appears once students play a quarter.");
  if (D.replay.length) columns(plotEl("fReplay"), D.replay.map((r) => ({ label: `${r.replays}`, value: r.all_weather, n: r.n, tip: `${r.replays} replay quarters: ${pct(r.all_weather)} all weather (${r.n} students)` })),
    { highlight: D.replay.length - 1, max: 1 });
  else empty(plotEl("fReplay"), "Appears after the audit.");
}

/** Investigation chapter: facts found against outcome and gain, and who gets interviewed (always drawn). */
function plotInvestigation(I) {
  if (I.by_facts.length) {
    columns(plotEl("fFactsOutcome"), I.by_facts.map((r) => ({ label: r.label, value: r.all_weather, n: r.n, tip: `${r.label} facts: ${pct(r.all_weather)} all weather (${r.n})` })), { highlight: I.by_facts.length - 1, max: 1 });
    columns(plotEl("fFactsGain"), I.by_facts.map((r) => ({ label: r.label, value: r.gain, n: r.n, tip: `${r.label} facts: mean gain ${pts(r.gain)}` })), { highlight: I.by_facts.length - 1, signed: true });
  } else emptyAll(["fFactsOutcome", "fFactsGain"], "Appears after the audit.");
  barsH(plotEl("fPeople"), I.people.map((p) => ({ label: p.name.split(" ")[0], value: p.share, avatar: p.avatar, tip: `${p.name}, ${p.role}: ${pct(p.share)} of students` })),
    { max: 1, labelW: 120, avatars: true });
}

/** Cost chapter: daily spend, spend by service and model (top 8), and cost per student by section. */
function plotCost(K) {
  if (K.daily.length) {
    dailyChart(plotEl("fDaily"), K.daily, K.daily_limit);
    const total = K.by_part.reduce((s, p) => s + p.cost, 0);
    barsH(plotEl("fParts"), K.by_part.slice(0, 8).map((p, i) => ({ label: `${partName(p)} · ${modelName(p.model)}`, value: p.cost, color: i === 0 ? C.accent : C.context,
      tip: `${partName(p)} on ${modelName(p.model)}: ${money(p.cost)} (${pct(p.cost / total)})` })), { fmt: money, labelW: 250 });
    barsH(plotEl("fPerSection"), K.per_course.map((r) => ({ label: r.section, value: r.per_student, tip: `${r.section}: ${money(r.per_student)} per student\n${money(r.total)} for ${r.students} students` })), { fmt: money });
  } else emptyAll(["fDaily", "fParts", "fPerSection"], "No AI spend yet.");
}

/* ---------------------------------------------------------------- tooltip */

/** Show the shared tooltip near the pointer, flipped left or up when it would run off the window. */
function showTip(e, s) {
  let t = $("#vizTip");
  if (!t) { t = document.createElement("div"); t.id = "vizTip"; t.setAttribute("role", "tooltip"); document.body.appendChild(t); }
  t.textContent = s;
  t.hidden = false;
  const pad = 14, w = t.offsetWidth, h = t.offsetHeight;
  let x = e.clientX + pad, y = e.clientY + pad;
  if (x + w > innerWidth - 8) x = e.clientX - w - pad;
  if (y + h > innerHeight - 8) y = e.clientY - h - pad;
  t.style.left = `${x}px`; t.style.top = `${y}px`;
}
/** Hide the tooltip. */
function hideTip() { const t = $("#vizTip"); if (t) t.hidden = true; }

// One page-wide listener instead of one per mark: any [data-tip] inside a chart shows its text.
// The scatter plot is skipped because it runs its own nearest-dot hover. The guard keeps node tests DOM-free.
let anResize = null;
if (typeof document !== "undefined") {
  document.addEventListener("mousemove", (e) => {
    const el = e.target.closest?.("[data-tip]");
    if (el && el.closest(".viz")) showTip(e, el.getAttribute("data-tip"));
    else if (!e.target.closest?.(".scatter-dots")) hideTip();
  });
  // Charts are sized in pixels from their figure, so redraw them (debounced) when the window changes size.
  window.addEventListener("resize", () => { clearTimeout(anResize); anResize = setTimeout(() => { if (AN.data?.n_runs) plotAll(AN.data); }, 150); });
}

if (typeof module !== "undefined") module.exports = { ticks, step, barH, colV, pct, pts, shortSection, lin };   // for node tests
