/**
 * Warm-up and final check (the pre/post assessment). The same kinds of questions are asked
 * before the practice round and after the debrief, so the instructor can see what changed.
 */
"use strict";

/** The warm-up ("pre") or final check ("post"). Not graded; it measures what the game taught. */
function check(which) {
  header(which === "pre" ? "pre" : "post");
  // Each run sees form A then B, or B then A (counterbalanced); older runs fall back to pre/post.
  const form = (V.forms || {})[which];
  const items = form && S.forms ? (which === "pre" ? S.forms[form] : [...S.forms[form], ...(S.post_only || [])])
    : (which === "pre" ? S.pre : S.post);
  const answers = {};   // choice answers are saved on click; the rest are read on submit
  $("#main").innerHTML = `<div class="page" style="max-width:860px">
    <div class="card">
      <h2>${which === "pre" ? `Warm-up: ${items.length} quick questions` : "Last step: the same kind of questions"}</h2>
      <p class="muted">Not graded. ${which === "pre" ? "We ask similar ones at the end to see what the simulation taught you. Guess if you're not sure." : "Compare with your warm-up: these show what you learned."}</p>
      ${items.map((it, n) => qHtml(it, n, items.length)).join("")}
      <div class="err" id="err"></div>
      <div class="foot"><span class="muted small">${items.length} questions</span><button class="btn" id="submit">${which === "pre" ? "Start the practice round" : "See my final screen"}</button></div>
    </div></div>`;
  $$(".tile[data-q]").forEach((t) => t.onclick = () => {
    $$(`.tile[data-q="${t.dataset.q}"]`).forEach((x) => x.classList.remove("on")); t.classList.add("on"); answers[t.dataset.q] = Number(t.dataset.v);
  });
  $("#submit").onclick = async () => {
    readTypedAnswers(items, answers);
    const submit = $("#submit");
    try {
      V = await runApi(`/${which}`, { answers });
      if (submit.isConnected) route();   // skip if the student left (Save & exit) while it saved
    } catch (e) {
      if (submit.isConnected) $("#err").textContent = e.message;
    }
  };
}

/** Copy the typed answers (number boxes, stage menus, free text) into `answers`. */
function readTypedAnswers(items, answers) {
  for (const it of items) {
    if (it.kind === "numbers") answers[it.id] = Object.fromEntries(it.fields.map((f) => [f, $(`#${it.id}_${f}`).value]));
    else if (it.kind === "sort") answers[it.id] = it.statements.map((_, i) => $(`#${it.id}_${i}`).value);
    else if (it.kind === "text") answers[it.id] = $(`#${it.id}`).value;
  }
}

/** One question: number boxes, choice tiles, stage matching, or free text. */
function qHtml(it, n, total) {
  return `<div class="q"><div class="small muted">Question ${n + 1} of ${total}</div><div class="prompt">${esc(it.prompt)}</div>${answerHtml(it)}</div>`;
}

/** The answer area for one question, by its kind. */
function answerHtml(it) {
  if (it.kind === "numbers") return `<div class="nums">${it.fields.map((f) => `<label>${f[0].toUpperCase() + f.slice(1)}<input id="${it.id}_${f}" type="number" step="0.01" min="0" max="1" placeholder="0.00"></label>`).join("")}</div>`;
  if (it.kind === "choice") return `<div class="tiles">${it.options.map((o, i) => `<button type="button" class="tile" data-q="${it.id}" data-v="${i}">${esc(o)}</button>`).join("")}</div>`;
  if (it.kind === "sort") return it.statements.map((s, i) => `<div class="sortrow"><select id="${it.id}_${i}"><option value="">Stage…</option>${it.stages.map((g) => `<option>${g}</option>`).join("")}</select><span>${esc(s)}</span></div>`).join("");
  return `<textarea id="${it.id}" placeholder="3–4 sentences"></textarea>`;
}
