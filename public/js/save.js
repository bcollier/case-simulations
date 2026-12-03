/**
 * Saving and coming back. Every answer, interview and decision is saved on the server as it
 * happens, so "Save & exit" only has to say so, give a link back for another computer, and
 * leave. This browser remembers the game, so the title screen offers "Continue".
 */
"use strict";

/** A link that reopens this game on any computer. */
const resumeLink = () => `${location.origin}/index.html?run=${V.id}`;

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
    <p><b>On this computer:</b> open <a href="${location.origin}">${location.host}</a> in this browser and click Continue.</p>
    <p><b>On another computer:</b> ${V.class_code ? `sign in with your class code, or use this link:` : "use this link (keep it to yourself; anyone with it can play your game):"}</p>
    <div class="row"><input id="resumeLink" readonly value="${esc(resumeLink())}"><button class="btn small" id="copyLink">Copy link</button></div>
    <div class="endbtns" style="margin-top:16px"><button class="btn" id="keepPlaying">Keep playing</button>
      <button class="btn ghost" id="exitGame">Exit to the title screen</button></div></div>`;
  box.hidden = false;
  $("#keepPlaying").onclick = closeSaveBox;
  box.onclick = (e) => { if (e.target === box) closeSaveBox(); };
  $("#copyLink").onclick = async () => {
    try { await navigator.clipboard.writeText(resumeLink()); $("#copyLink").textContent = "Copied"; }
    catch (e) { $("#resumeLink").select(); }   // no clipboard access: select it so the student can copy it
  };
  $("#exitGame").onclick = exitGame;
  $("#keepPlaying").focus();
}

/** Close the dialog. */
function closeSaveBox() { $("#savebox").hidden = true; }

/** Back to the title screen. Nothing to save: the server already has everything. */
function exitGame() {
  closeSaveBox();
  closeDrawer();
  clearCoach();   // also takes down the guide's bar, which would otherwise stay on the title screen
  history.replaceState(null, "", "/index.html");
  welcome();
  toast("Saved. Click Continue when you're ready to come back.");
}

/** On the title screen, if this browser has a game in progress: continue it, or start a new one. */
function continueCard() {
  if (!V) return "";
  const who = V.student && !V.class_code ? `, ${esc(firstName(V.student))}` : "";
  return `<div class="continue-card"><div><b>Welcome back${who}.</b> Your game is saved. You were ${esc(whereYouAre())}.</div>
    <div class="endbtns"><button class="btn" id="continueGame">Continue</button>
      <button class="linkish" id="newGame">Start a new game</button></div></div>`;
}

/** Wire the Continue card's buttons (when it's shown). */
function bindContinue() {
  if (!$("#continueGame")) return;
  $("#continueGame").onclick = () => route();
  $("#newGame").onclick = () => { saveId(""); V = null; welcome(); };
}
