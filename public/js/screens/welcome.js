/**
 * Welcome screen: title, the bridge illustration, and sign-in.
 *
 * Students sign in with their first and last name, or with a class code from their
 * instructor. An invite link opens the code tab with that student's code filled in.
 */
"use strict";

let welcomeCode = "";

/** The title screen. */
function welcome() {
  $("#bar").hidden = true;
  mentorButton(false);
  const code = welcomeCode;
  $("#main").innerHTML = `
  <section class="hero"><div class="hero-in">
    <img class="logo" src="/img/logo-light.svg" alt="Confluence Mobility">
    <h1>The Fog Line</h1>
    <div class="subtitle">An AI Strategy Simulation</div>
    <p class="lede">Run a robotaxi company through a Pittsburgh winter, and decide how cautious your cars should be when they can't see.</p>
    <div class="signin">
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
  bindSignIn();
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
  <input id="code" type="text" autocomplete="off" spellcheck="false" maxlength="40" value="${esc(code)}">
  <button class="btn" type="submit">Start or continue</button></form>`;

/** Tabs, live code checking, and both sign-in forms. */
function bindSignIn() {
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

/** Start (or, with a class code, resume) a run, then go to the right screen. */
async function signIn(body) {
  try {
    const r = await api("/api/runs", body);
    welcomeCode = "";
    V = await api(`/api/runs/${r.id}`);
    if (r.resumed) toast("Welcome back. Picking up where you left off.");
    route();
  } catch (err) {
    $("#err").textContent = err.message;
  }
}
