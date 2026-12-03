/**
 * Warm-up and final check (the pre/post assessment).
 */
"use strict";

/** The warm-up ("pre") or final check ("post"). Not graded; it measures what the game taught. */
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
/** One question: number boxes, choice tiles, stage matching, or free text. */
function qHtml(it, n, total) {
  let body = "";
  if (it.kind === "numbers") body = `<div class="nums">${it.fields.map((f) => `<label>${f[0].toUpperCase() + f.slice(1)}<input id="${it.id}_${f}" type="number" step="0.01" min="0" max="1" placeholder="0.00"></label>`).join("")}</div>`;
  else if (it.kind === "choice") body = `<div class="tiles">${it.options.map((o, i) => `<button type="button" class="tile" data-q="${it.id}" data-v="${i}">${esc(o)}</button>`).join("")}</div>`;
  else if (it.kind === "sort") body = it.statements.map((s, i) => `<div class="sortrow"><select id="${it.id}_${i}"><option value="">Stage…</option>${it.stages.map((g) => `<option>${g}</option>`).join("")}</select><span>${esc(s)}</span></div>`).join("");
  else body = `<textarea id="${it.id}" placeholder="3–4 sentences"></textarea>`;
  return `<div class="q"><div class="small muted">Question ${n + 1} of ${total}</div><div class="prompt">${esc(it.prompt)}</div>${body}</div>`;
}
