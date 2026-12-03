/**
 * The side panel ("drawer"): the people list, interviews with characters, and Sam the mentor.
 *
 * Conversations work in three modes: type, type + listen (replies are spoken), and talk
 * (the student speaks; ElevenLabs transcribes; replies are spoken). The first time a
 * conversation opens, the character greets the student with a recorded line.
 */
"use strict";

const SAM = { name: "Sam Whitaker, your mentor", role: "Retired transportation-safety director. Knows how this game works.", org: "" };
const MODES = [["text", "Type"], ["listen", "Type + listen"], ["talk", "Click to talk"], ["handsfree", "Hands-free"]];

/* ---------------------------------------------------------------- open, close, draw */

/** Open the panel. Conversations opened for the first time start with a recorded greeting. */
async function openDrawer(state) {
  drawerState = state;
  if (state.kind !== "people") await greetIfNew(state.kind === "mentor" ? "mentor" : state.id);
  renderDrawer();
  $("#drawer").classList.add("open");
  $("#drawer").setAttribute("aria-hidden", "false");
  $("#scrim").hidden = false;
}

let greetingAudio = null;   // hands-free waits for the greeting to finish before listening
async function greetIfNew(cid) {
  if (conversation(cid).length) return;
  try {
    const g = await runApi(`/greet/${cid}`, {});   // POST: stores the greeting as the first turn
    V = g.view;
    if (g.greeted && speaks(cid) && voiceMode !== "text") greetingAudio = playUrl(g.audio);
  } catch (e) { /* the conversation still works without a greeting */ }
}

function closeDrawer() {
  stopRecording();
  stopHandsfree();
  if (audioEl) audioEl.pause();
  drawerState = null;
  $("#notespane").hidden = true;
  $("#drawer").classList.remove("open");
  $("#drawer").setAttribute("aria-hidden", "true");
  $("#scrim").hidden = true;
  if (V && V.phase === "investigate") investigate();   // refresh leads and the notebook
}

/** Redraw the panel for the current state. */
function renderDrawer() {
  if (!drawerState) return;
  if (drawerState.kind === "people") return renderPeople();
  renderConversation(drawerState.kind === "mentor" ? "mentor" : drawerState.id);
}

function renderPeople() {
  $("#notespane").hidden = true;
  const openLeads = V.leads.filter((l) => !l.done).map((l) => `<p class="small">${avatar(l.to, 36)} ${esc(l.ask)}</p>`).join("");
  $("#drawer").innerHTML = `<div class="dhead"><span></span><div><b>People</b><small>Who knows what you need?</small></div>
      <button class="x" id="dx" aria-label="Close">×</button></div>
    <div class="dbody">${S.characters.map(personHtml).join("")}
      <h4 style="margin-top:18px">Open leads</h4>${openLeads || `<p class="small muted">None. Nice work.</p>`}</div>`;
  $("#dx").onclick = closeDrawer;
  bindPeople($("#drawer"));
}

/** One conversation: header, mode switch, hint, transcript, and the input (box or microphone). */
function renderConversation(cid) {
  const person = cid === "mentor" ? SAM : char(cid);
  const mode = speaks(cid) ? voiceMode : "text";
  const turns = conversation(cid);
  $("#drawer").innerHTML = `<div class="dhead">${avatar(cid, 72)}<div><b style="font-family:var(--display);font-size:20px">${esc(person.name)}</b>
      <small>${esc(person.role)}${person.org ? " · " + esc(person.org) : ""}</small>
      <button class="notes-toggle" id="dnotes">${notesShown() ? "Hide my notes" : "Show my notes"}</button></div>
      <button class="x" id="dx" aria-label="Close">×</button></div>
    ${modeSwitch(mode, speaks(cid))}
    <div class="dbody"><div class="dhint">${conversationHint(cid, person)}</div>
      <div class="chat" id="dchat">${turns.map((t, i) => turnHtml(t, cid, i)).join("")}</div></div>
    <div class="dfoot">${wrappedUp(cid) ? endHtml(cid, person, turns[turns.length - 1])
      : mode === "handsfree" ? handsfreeHtml() + orType(cid, person) : mode === "talk" ? micHtml() + orType(cid, person) : textInputHtml(cid, person)}<div class="err" id="derr"></div></div>`;
  bindConversation(cid, mode);
  renderNotesPane();
}

/* ---------------------------------------------------------------- notes beside the chat */

/** Notes sit open beside the chat unless the student hid them (on narrow screens they start hidden). */
function notesShown() {
  const saved = loadSetting("fog_notes");
  return saved ? saved === "show" : window.innerWidth >= 1100;
}

/** "What I know" in a pane next to the conversation, so the student can read numbers while talking. */
function renderNotesPane() {
  const pane = $("#notespane");
  const show = Boolean(drawerState) && drawerState.kind !== "people" && notesShown() && typeof notebookHtml === "function";
  pane.hidden = !show;
  if (!show) return;
  pane.innerHTML = `<div class="np-head"><h3>What I know</h3><button class="linkish" id="nphide">Hide</button></div>${notebookHtml()}`;
  $("#nphide").onclick = () => toggleNotes(false);
  $$("[data-talk]", pane).forEach((b) => b.onclick = () => { stopHandsfree(); openDrawer({ kind: "character", id: b.dataset.talk }); });
}

/** Open the notes if needed and make the facts a character mentioned glow, so the student can find them. */
function highlightNotes(ids) {
  if (!notesShown()) toggleNotes(true);
  const items = ids.map((id) => $(`#notespane [data-fact="${id}"]`)).filter(Boolean);
  if (!items.length) return;
  items[0].scrollIntoView({ behavior: "smooth", block: "center" });
  items.forEach((li) => { li.classList.remove("glow"); void li.offsetWidth; li.classList.add("glow"); });
}

function toggleNotes(show) {
  saveSetting("fog_notes", show ? "show" : "hide");
  renderDrawer();
}

const modeSwitch = (mode, voiceOK) => `<div class="modes" role="tablist">${MODES.map(([key, label]) =>
  `<button data-mode="${key}" class="${mode === key ? "on" : ""}" ${voiceOK || key === "text" ? "" : "disabled title='Voice is not set up yet'"}>${label}</button>`).join("")}</div>`;

function conversationHint(cid, person) {
  if (cid === "mentor") return "Ask what to do next, what a number means, or how to think about a decision. Sam coaches; you decide.";
  const lead = V.leads.find((l) => l.to === cid && !l.done);
  const first = person.name.split(" ")[0];
  return `${lead ? `<b>Ingrid's note:</b> ${esc(lead.ask)}<br>` : ""}Talk to ${esc(first)} the way you would a colleague: say what you're trying to decide. `
    + "When you learn something useful, it goes in <b>What I know</b> (your notes, beside this chat) and shows up on your decision screen.";
}

const micHtml = () => `<button class="mic" id="mic">Click to talk</button>
  <div class="small muted" style="margin-top:8px">Click once and speak, then click again to send. ElevenLabs turns your words into text.
    First time? Your browser will ask to use your microphone (look near the address bar). Choose <b>Allow while visiting the site</b>.</div>`;

/* ---------------------------------------------------------------- wrapping up */

const keptTalking = new Set();   // conversations the student reopened after the character said goodbye
const wrappedUp = (cid) => cid !== "mentor" && !keptTalking.has(cid) && conversation(cid).at(-1)?.ended;

/** After a goodbye: where to go next, back to the plan, or keep talking. */
function endHtml(cid, person, last) {
  const first = person.name.split(" ")[0];
  const next = last.send_to && char(last.send_to);
  return `<div class="endcard"><p><b>${esc(first)} headed back to work.</b> Come back any time.</p>
    <div class="endbtns">${next ? `<button class="btn" data-next="${last.send_to}">Go see ${esc(next.name.split(" ")[0])}</button>` : ""}
      <button class="btn ${next ? "ghost" : ""}" id="endclose">Back to my plan</button>
      <button class="linkish" id="endmore">I have one more question</button></div></div>`;
}

function bindEnd(cid) {
  $$("[data-next]", $("#drawer")).forEach((b) => b.onclick = () => openDrawer({ kind: "character", id: b.dataset.next }));
  $("#endclose").onclick = closeDrawer;
  $("#endmore").onclick = () => { keptTalking.add(cid); renderDrawer(); };
}

/** In voice modes, a typing box is always there too. */
const orType = (cid, person) => `<div class="or-type"><span>or type</span>${textInputHtml(cid, person)}</div>`;

const textInputHtml = (cid, person) => `<div class="row"><textarea id="dmsg" placeholder="${cid === "mentor" ? "Ask Sam…" : `Ask ${esc(person.name.split(" ")[0])}…`}"></textarea>
  <button class="btn" id="dsend">Send</button></div>`;

function bindConversation(cid, mode) {
  $("#dx").onclick = closeDrawer;
  $("#dnotes").onclick = () => toggleNotes(!notesShown());
  $$("[data-mode]", $("#drawer")).forEach((b) => b.onclick = () => {
    if (b.disabled) return;
    voiceMode = b.dataset.mode;
    saveSetting("fog_mode", voiceMode);
    if (voiceMode !== "handsfree") stopHandsfree();
    renderDrawer();
  });
  $$("[data-play]", $("#drawer")).forEach((b) => b.onclick = () => playTurn(cid, Number(b.dataset.play)));
  $$("[data-point]", $("#drawer")).forEach((b) => b.onclick = () => highlightNotes(b.dataset.point.split(",")));
  $("#dchat").scrollTop = 1e6;
  $(".dbody", $("#drawer")).scrollTop = 1e6;
  if (wrappedUp(cid)) { stopHandsfree(); bindEnd(cid); return; }
  if (mode === "talk") $("#mic").onclick = toggleRecording;
  if (mode === "handsfree") {
    const greeting = greetingAudio;
    greetingAudio = null;
    bindHandsfree();
    if (greeting && !greeting.ended) afterReply(greeting);   // let the character finish saying hello
  }
  bindTyping(mode);
}

/** The typing box (in every mode). In hands-free, typing pauses listening so the mic doesn't hear the keyboard. */
function bindTyping(mode) {
  const box = $("#dmsg");
  const send = () => {
    const m = box.value.trim();
    if (!m) return;
    if (mode === "handsfree" && HF) { HF.paused = false; HF.state = "sending"; }   // the reply resumes listening
    sendMessage(m);
  };
  $("#dsend").onclick = send;
  box.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } };
  if (mode === "handsfree") {
    box.onfocus = () => { if (HF && !HF.paused) { HF.paused = true; holdHandsfree("paused", "Typing… listening resumes after you send."); } };
    box.onblur = () => { if (HF && HF.paused && !box.value.trim() && HF.state === "paused") { HF.paused = false; HF.state = "idle"; listenAgain(); } };
  }
  if (mode === "text" || mode === "listen") box.focus();
}

/** One message bubble. Character replies can be replayed and show any fact they revealed. */
function turnHtml(t, cid, i) {
  if (t.role === "student") return `<div class="msg me"><div class="bubble">${esc(t.text)}</div></div>`;
  const labels = (t.revealed || []).map((id) => V.notes.find((n) => n.id === id)?.label || id);
  const found = labels.length ? `<span class="found">Added to What I know: ${esc(labels.join(", "))}. You'll see it on your decision screen.</span>` : "";
  const pointed = (t.points_to || []).map((id) => V.notes.find((n) => n.id === id)).filter(Boolean);
  const inNotes = pointed.length ? `<button class="in-notes" data-point="${pointed.map((n) => n.id).join(",")}">📌 In your notes: ${esc(pointed.map((n) => n.label).join(", "))}</button>` : "";
  const play = speaks(cid) ? `<button class="play" data-play="${i}">▶ Play</button>` : "";
  return `<div class="msg">${avatar(cid, 36)}<div class="bubble">${esc(t.text)}${play}${found}${inNotes}</div></div>`;
}

/* ---------------------------------------------------------------- sending */

/** Send a message (typed or transcribed), show the reply, and speak it if the mode says so. */
async function sendMessage(message) {
  const cid = drawerState.kind === "mentor" ? "mentor" : drawerState.id;
  showPending(cid, message);
  try {
    if (cid === "mentor") await askMentor(message);
    else await askCharacter(cid, message);
  } catch (e) {
    $("#typing")?.remove();
    $("#derr").textContent = e.message;
    const box = $("#dmsg"); if (box) box.disabled = false;
  }
}

function showPending(cid, message) {
  const who = cid === "mentor" ? "Sam is thinking" : `${esc(char(cid).name.split(" ")[0])} is answering`;
  $("#dchat").insertAdjacentHTML("beforeend", `<div class="msg me"><div class="bubble">${esc(message)}</div></div><p class="typing" id="typing">${who}…</p>`);
  $(".dbody").scrollTop = 1e6;
  const box = $("#dmsg"); if (box) { box.value = ""; box.disabled = true; }
}

async function askMentor(message) {
  const r = await runApi("/mentor", { message, screen: screenSummary() });
  V.mentor = [...(V.mentor || []), { role: "student", text: message }, { role: "mentor", text: r.reply }];
  renderDrawer();
  const audio = voiceMode !== "text" && speaks("mentor") ? playTurn("mentor", V.mentor.length - 1) : null;
  afterReply(audio);
}

async function askCharacter(cid, message) {
  const r = await runApi(`/chat/${cid}`, { message });
  V = r.view;
  keptTalking.delete(cid);   // a new goodbye shows the wrap-up again
  renderDrawer();
  const audio = voiceMode !== "text" && speaks(cid) ? playTurn(cid, r.index) : null;
  afterReply(audio);
  if (r.revealed.length) toast(`Added to What I know: ${r.revealed_labels.join(", ")}`);
  if (r.points_to?.length) highlightNotes(r.points_to);
}

/** A one-line description of where the student is, so Sam can coach the next step. */
function screenSummary() {
  const planning = V.phase === "quarter" ? ` (planning Q${V.quarters.length + 1})` : "";
  return `${V.phase}${planning}; open leads: ${V.leads.filter((l) => !l.done).length}; folder cards rated: ${Object.keys(V.evidence || {}).length}`;
}

/* ---------------------------------------------------------------- voice */

const conversation = (cid) => (cid === "mentor" ? V.mentor : V.chats?.[cid]) || [];
const speaks = (cid) => (cid === "mentor" ? S.mentor_voice : S.voice_enabled && char(cid)?.voice);

let audioEl = null;

/** Play one audio URL, stopping anything already playing. Returns the audio element. */
function playUrl(url, onError = () => {}) {
  if (audioEl) audioEl.pause();
  audioEl = new Audio(url);
  audioEl.play().catch(onError);
  return audioEl;
}

/** Play a reply: greetings are recorded files; other replies are spoken on demand. */
function playTurn(cid, i) {
  const turn = conversation(cid)[i];
  if (turn?.greeting != null) return playUrl(`/audio/greet-${cid}-${turn.greeting}.mp3`);
  const url = cid === "mentor" ? `/api/runs/${V.id}/mentor/audio?i=${i}` : `/api/runs/${V.id}/chat/${cid}/audio?i=${i}`;
  return playUrl(url, () => { const e = $("#derr"); if (e) e.textContent = "Couldn't play audio. Check your sound, or switch to Type."; });
}

let recorder = null, chunks = [];

/** Click once to start recording, click again to stop, transcribe and send. */
async function toggleRecording() {
  const btn = $("#mic");
  if (recorder && recorder.state === "recording") {
    recorder.stop();
    btn.textContent = "Turning your words into text…"; btn.classList.remove("rec"); btn.disabled = true;
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = () => transcribeAndSend(stream);
    recorder.start();
    btn.textContent = "Listening… click to send"; btn.classList.add("rec");
    if (audioEl) audioEl.pause();
  } catch (e) {
    $("#derr").textContent = "Your microphone is blocked. Click the microphone icon at the left of the address bar, choose Allow, then click Click to talk again. Or switch to Type.";
  }
}

async function transcribeAndSend(stream) {
  stream.getTracks().forEach((t) => t.stop());
  const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
  const resetMic = () => { const b = $("#mic"); if (b) { b.disabled = false; b.textContent = "Click to talk"; } };
  try {
    const r = await fetch(`/api/runs/${V.id}/stt`, { method: "POST", headers: { "Content-Type": blob.type }, body: blob });
    const j = await r.json();
    if (!r.ok) throw new Error(j.detail || "Transcription failed");
    if (j.text) return sendMessage(j.text);
    resetMic();
    $("#derr").textContent = "I didn't catch that. Try again.";
  } catch (e) {
    $("#derr").textContent = e.message;
    resetMic();
  }
}

function stopRecording() { try { if (recorder && recorder.state === "recording") recorder.stop(); } catch (e) { /* already stopped */ } }

/* ---------------------------------------------------------------- mentor button */

/** The floating "Ask my mentor" button, shown on every screen after the intro. */
function mentorButton(show) {
  let b = $("#mentorBtn");
  if (!show) { if (b) b.remove(); return; }
  if (b) return;
  b = document.createElement("button");
  b.id = "mentorBtn";
  b.className = "mentor-btn";
  b.innerHTML = `${avatar("mentor", 36)} Ask my mentor`;
  b.onclick = () => openDrawer({ kind: "mentor" });
  document.body.append(b);
}
