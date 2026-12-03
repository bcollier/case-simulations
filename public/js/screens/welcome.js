/**
 * Welcome screen: title, the bridge illustration, and sign-in with Andrew ID.
 */
"use strict";

/** The title screen with the bridge illustration and Andrew ID sign-in. */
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
