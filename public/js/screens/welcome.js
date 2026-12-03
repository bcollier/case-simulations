/**
 * Welcome screen: title, the bridge illustration, and sign-in.
 *
 * Students sign in with their first and last name, or with a class code from their
 * instructor. An invite link (/?code=45884-07-K3PX) opens the code tab with the code and
 * course filled in, and the same code always brings the student back to their game.
 */
"use strict";

/** The title screen. */
function welcome() {
  $("#bar").hidden = true;
  mentorButton(false);
  const code = new URLSearchParams(location.search).get("code") || "";
  $("#main").innerHTML = `
  <section class="hero"><div class="hero-in">
    <img class="logo" src="/img/logo-light.svg" alt="Confluence Mobility">
    <h1>The Fog Line</h1>
    <div class="subtitle">An AI Strategy Simulation</div>
    <p class="lede">Run a robotaxi company through a Pittsburgh winter, and decide how cautious your cars should be when they can't see.</p>
    ${continueCard()}
    <div class="signin" ${V ? 'style="opacity:.92"' : ""}>
      ${V ? `<p class="small muted" style="margin:0 0 10px">Someone else on this computer? Sign in below to start their own game.</p>` : ""}
      ${S.codes_only ? `<p style="margin:0 0 12px"><b>This game is invite-only.</b> Enter the class code from your instructor.</p>${codeForm(code, true)}`
        : `<div class="signin-tabs" role="tablist">
        <button role="tab" data-tab="name" class="${code ? "" : "on"}">Sign in with your name</button>
        <button role="tab" data-tab="code" class="${code ? "on" : ""}">I have a class code</button>
      </div>
      ${nameForm(code)}${codeForm(code)}`}
      <div class="err" id="err"></div>
      <p class="small muted" style="margin:10px 0 0">Your name or code appears only on your final screen and your instructor's report. It is never sent to the AI.</p>
    </div>
    <div class="facts"><span>About 40 minutes</span><span>Single player</span><span>Best on a laptop</span>
      <a href="/request.html">No code? Request an invitation</a></div>
  </div></section>`;
  bindSignIn(code);
  bindContinue();
}

/** Sign in with first and last name (hidden when an invite link brought a code). */
const nameForm = (code) => `<form id="byName" ${code ? "hidden" : ""}>
  <div class="row3">
    <div><label class="field" for="first">First name</label><input id="first" type="text" autocomplete="given-name" required></div>
    <div><label class="field" for="last">Last name</label><input id="last" type="text" autocomplete="family-name" required></div>
    <div><label class="field" for="course">Course</label><input id="course" type="text" placeholder="e.g. 45-884"></div>
  </div>
  <button class="btn" type="submit">Start the simulation</button></form>`;

/** Sign in with a class code. It starts hidden behind its tab unless there's a code, or codes are the only way in. */
const codeForm = (code, shown = Boolean(code)) => `<form id="byCode" ${shown ? "" : "hidden"}>
  <label class="field" for="code">Class code</label>
  <input id="code" type="text" autocomplete="off" spellcheck="false" placeholder="e.g. 45884-07-K3PX" value="${esc(code)}">
  <div class="small" id="codeStatus" style="margin:6px 0 10px"></div>
  <button class="btn" type="submit">Start or continue</button></form>`;

/** Tabs, live code checking, and both sign-in forms. */
function bindSignIn(code) {
  $("#code").oninput = () => checkCode($("#code").value);
  if (code) checkCode(code);
  $("#byCode").onsubmit = (e) => { e.preventDefault(); signIn({ code: $("#code").value }); };
  if (S.codes_only) return;   // invite-only: no name form and no tabs
  $$(".signin-tabs button").forEach((tab) => tab.onclick = () => {
    $$(".signin-tabs button").forEach((t) => t.classList.toggle("on", t === tab));
    $("#byName").hidden = tab.dataset.tab !== "name";
    $("#byCode").hidden = tab.dataset.tab !== "code";
    $("#err").textContent = "";
  });
  $("#byName").onsubmit = (e) => { e.preventDefault(); signIn({ first_name: $("#first").value, last_name: $("#last").value, course: $("#course").value }); };
}

/** Show whether a class code is valid, and which course it belongs to. */
async function checkCode(text) {
  const status = $("#codeStatus");
  if (text.trim().length < 9) { status.textContent = ""; return; }   // too short to be a code yet: say nothing
  try {
    const r = await api(`/api/codes/${encodeURIComponent(text.trim())}`);
    status.innerHTML = r.valid ? `<span class="chip good">Valid code for course ${esc(r.course)}</span>`
                               : `<span class="chip bad">That code doesn't look right</span>`;
  } catch (e) { status.textContent = ""; }
}

/** Start (or, with a class code, resume) a run, then go to the right screen. */
async function signIn(body) {
  try {
    const r = await api("/api/runs", body);
    saveId(r.id);
    V = await api(`/api/runs/${r.id}`);
    if (r.resumed) toast("Welcome back. Picking up where you left off.");
    route();
  } catch (err) {
    $("#err").textContent = err.message;
  }
}
