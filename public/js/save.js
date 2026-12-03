/**
 * Saving and coming back. Every answer, interview and decision is saved on the server as it
 * happens. The dialog can issue a single-use resume link and sign out the browser.
 */
"use strict";

/** Where the student is, in plain words, for the save box and the Continue card. */
function whereYouAre() {
  const q = (V.quarters || []).length;
  return {
    story: "in the introduction", pre: "on the warm-up questions", briefing: "in the practice round",
    investigate: "getting ready for Q1", quarter: `planning Q${q + 1}`, debrief: "in the board debrief",
    post: "on the final questions", final: "looking at your results",
  }[V.phase] || "partway through";
}

/** The "Save & exit" dialog: how to come back here or elsewhere, then keep playing or exit. */
function openSaveBox() {
  const box = $("#savebox");
  box.innerHTML = `<div class="savebox" role="dialog" aria-modal="true" aria-labelledby="saveTitle">
    <h3 id="saveTitle">Your game is saved</h3>
    <p>Everything you do saves automatically, so you can stop any time. Right now you're ${esc(whereYouAre())}.</p>
    <p>${V.uses_class_code ? "Come back with your class code, or create a private resume link." : "Create and save a private resume link before signing out."} A link works once and expires in seven days.</p>
    <div class="row"><input id="resumeLink" aria-label="Private resume link" readonly><button class="btn small" id="copyLink">Create and copy link</button></div>
    <p class="err" id="saveErr" role="status"></p>
    <div class="endbtns" style="margin-top:16px"><button class="btn" id="keepPlaying">Keep playing</button>
      <button class="btn ghost" id="exitGame" ${V.uses_class_code ? "" : "disabled"}>Sign out</button></div></div>`;
  box.hidden = false;
  $("#keepPlaying").onclick = closeSaveBox;
  box.onclick = (e) => { if (e.target === box) closeSaveBox(); };
  $("#copyLink").onclick = async () => {
    const field = $("#resumeLink"), button = $("#copyLink");
    button.disabled = true;
    try {
      if (!field.value) {
        const { token } = await runApi("/resume-link", {});
        field.value = `${location.origin}/index.html#resume=${V.id}.${token}`;
      }
      try {
        await navigator.clipboard.writeText(field.value);
        button.textContent = "Copied";
      } catch (e) {
        field.select();
        $("#saveErr").textContent = "Copy the selected link before signing out.";
      }
      $("#exitGame").disabled = false;
    } catch (e) {
      $("#saveErr").textContent = e.message;
    } finally {
      button.disabled = false;
    }
  };
  $("#exitGame").onclick = exitGame;
  $("#keepPlaying").focus();
}

/** Close the dialog. */
function closeSaveBox() { $("#savebox").hidden = true; }

/** Back to the title screen. Nothing to save: the server already has everything. */
async function exitGame() {
  const button = $("#exitGame");
  button.disabled = true;
  closeDrawer();
  try {
    await runApi("/exit", {});
  } catch (e) {
    $("#saveErr").textContent = e.message;
    button.disabled = false;
    return;
  }
  V = null;
  closeSaveBox();
  clearCoach();   // also takes down the guide's bar, which would otherwise stay on the title screen
  history.replaceState(null, "", "/index.html");
  welcome();
  toast("Saved. Use your class code or resume link to come back.");
}
