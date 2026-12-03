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

/** Whose conversation a drawer state shows: "mentor" or a character id. */
const conversationId = (state) => (state.kind === "mentor" ? "mentor" : state.id);

/* ---------------------------------------------------------------- open, close, draw */

/** Open the panel. Conversations opened for the first time start with a recorded greeting. */
async function openDrawer(state) {
  stopRecording();
  stopHandsfree();
  drawerState = state;
  if (state.kind !== "people") await greetIfNew(conversationId(state));
  if (drawerState !== state) return;   // closed, or another conversation opened, while the greeting loaded
  renderDrawer();
  $("#drawer").classList.add("open");
  $("#drawer").setAttribute("aria-hidden", "false");
  $("#scrim").hidden = false;
}

let greetingAudio = null;   // hands-free waits for the greeting to finish before listening

/** The first time a conversation opens, the server picks a recorded greeting and saves it as the first turn. */
async function greetIfNew(cid) {
  if (conversation(cid).length) return;
  const runId = V.id;
  try {
    const g = await runApi(`/greet/${cid}`, {});   // POST: stores the greeting as the first turn
    if (V?.id !== runId) return;
    V = g.view;
    if (g.greeted && speaks(cid) && voiceMode !== "text") greetingAudio = playUrl(g.audio);
  } catch (e) { /* the conversation still works without a greeting */ }
}

/** Close the panel, stop any recording or speech, and refresh the investigation behind it. */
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
  renderConversation(conversationId(drawerState));
}

/** The People panel: everyone you can interview, then Ingrid's open leads. */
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
    <div class="dfoot">${conversationFooter(cid, person, mode, turns)}<div class="err" id="derr"></div></div>`;
  bindConversation(cid, mode);
  renderNotesPane();
}

/** Below the chat: the wrap-up card after a goodbye, otherwise the input for the current mode. */
function conversationFooter(cid, person, mode, turns) {
  if (wrappedUp(cid)) return endHtml(person, turns[turns.length - 1]);
  if (mode === "handsfree") return handsfreeHtml() + orType(cid, person);
  if (mode === "talk") return micHtml() + orType(cid, person);
  return textInputHtml(cid, person);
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

/** Show or hide the notes pane, and remember the choice. */
function toggleNotes(show) {
  saveSetting("fog_notes", show ? "show" : "hide");
  renderDrawer();
}

/** Type / listen / talk / hands-free tabs; voice modes are disabled until voices are set up. */
const modeSwitch = (mode, voiceOK) => `<div class="modes" role="tablist">${MODES.map(([key, label]) =>
  `<button data-mode="${key}" class="${mode === key ? "on" : ""}" ${voiceOK || key === "text" ? "" : "disabled title='Voice is not set up yet'"}>${label}</button>`).join("")}</div>`;

/** The tip above the chat: Ingrid's open lead for this person (if any) and how interviews work. */
function conversationHint(cid, person) {
  if (cid === "mentor") return "Ask what to do next, what a number means, or how to think about a decision. Sam coaches; you decide.";
  const lead = V.leads.find((l) => l.to === cid && !l.done);
  return `${lead ? `<b>Ingrid's note:</b> ${esc(lead.ask)}<br>` : ""}Talk to ${esc(firstName(person.name))} the way you would a colleague: say what you're trying to decide. `
    + "When you learn something useful, it goes in <b>What I know</b> (your notes, beside this chat) and shows up on your decision screen.";
}

/** The "Click to talk" button and its microphone instructions. */
const micHtml = () => `<button class="mic" id="mic">Click to talk</button>
  <div class="small muted" style="margin-top:8px">Click once and speak, then click again to send. ElevenLabs turns your words into text.
    First time? Your browser will ask to use your microphone (look near the address bar). Choose <b>Allow while visiting the site</b>.</div>`;

/* ---------------------------------------------------------------- wrapping up */

const keptTalking = new Set();   // conversations the student reopened after the character said goodbye
const wrappedUp = (cid) => cid !== "mentor" && !keptTalking.has(cid) && conversation(cid).at(-1)?.ended;

/** After a goodbye: where to go next, back to the plan, or keep talking. */
function endHtml(person, last) {
  const next = last.send_to && char(last.send_to);   // the character may suggest who to see next
  return `<div class="endcard"><p><b>${esc(firstName(person.name))} headed back to work.</b> Come back any time.</p>
    <div class="endbtns">${next ? `<button class="btn" data-next="${last.send_to}">Go see ${esc(firstName(next.name))}</button>` : ""}
      <button class="btn ${next ? "ghost" : ""}" id="endclose">Back to my plan</button>
      <button class="linkish" id="endmore">I have one more question</button></div></div>`;
}

/** Wire the wrap-up card's buttons. */
function bindEnd(cid) {
  $$("[data-next]", $("#drawer")).forEach((b) => b.onclick = () => openDrawer({ kind: "character", id: b.dataset.next }));
  $("#endclose").onclick = closeDrawer;
  $("#endmore").onclick = () => { keptTalking.add(cid); renderDrawer(); };
}

/** In voice modes, a typing box is always there too. */
const orType = (cid, person) => `<div class="or-type"><span>or type</span>${textInputHtml(cid, person)}</div>`;

/** The message box and Send button. */
const textInputHtml = (cid, person) => `<div class="row"><textarea id="dmsg" placeholder="${cid === "mentor" ? "Ask Sam…" : `Ask ${esc(firstName(person.name))}…`}"></textarea>
  <button class="btn" id="dsend">Send</button></div>`;

/** Wire a freshly drawn conversation: close, notes, mode tabs, replay buttons, and the input. */
function bindConversation(cid, mode) {
  $("#dx").onclick = closeDrawer;
  $("#dnotes").onclick = () => toggleNotes(!notesShown());
  $$("[data-mode]", $("#drawer")).forEach((b) => b.onclick = () => {
    if (b.disabled) return;
    stopRecording();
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
  const cid = conversationId(drawerState);
  showPending(cid, message);
  try {
    if (cid === "mentor") await askMentor(message);
    else await askCharacter(cid, message);
  } catch (e) {
    $("#typing")?.remove();
    const errorLine = $("#derr"); if (errorLine) errorLine.textContent = e.message;   // gone if the panel closed meanwhile
    const box = $("#dmsg"); if (box) box.disabled = false;
  }
}

/** False once the student closed the panel or switched to another conversation (say, while a reply loaded). */
const stillTalkingTo = (cid) => Boolean(drawerState) && drawerState.kind !== "people" && conversationId(drawerState) === cid;

/** Show the student's message right away, with "… is answering" until the reply arrives. */
function showPending(cid, message) {
  const who = cid === "mentor" ? "Sam is thinking" : `${esc(firstName(char(cid).name))} is answering`;
  $("#dchat").insertAdjacentHTML("beforeend", `<div class="msg me"><div class="bubble">${esc(message)}</div></div><p class="typing" id="typing">${who}…</p>`);
  $(".dbody").scrollTop = 1e6;
  const box = $("#dmsg"); if (box) { box.value = ""; box.disabled = true; }
}

/** Ask Sam. The server saves both turns but returns only the reply, so the local copy is updated here. */
async function askMentor(message) {
  const runId = V.id;
  const r = await runApi("/mentor", { message, screen: screenSummary() });
  if (V?.id !== runId) return;
  V.mentor = [...(V.mentor || []), { role: "student", text: message }, { role: "mentor", text: r.reply }];
  if (!stillTalkingTo("mentor")) return;
  renderDrawer();
  const audio = voiceMode !== "text" && speaks("mentor") ? playTurn("mentor", V.mentor.length - 1) : null;
  afterReply(audio);
}

/** Interview a character; the server returns the updated run, including any facts revealed. */
async function askCharacter(cid, message) {
  const runId = V.id;
  const r = await runApi(`/chat/${cid}`, { message });
  if (V?.id !== runId) return;
  V = r.view;
  keptTalking.delete(cid);   // a new goodbye shows the wrap-up again
  const open = stillTalkingTo(cid);
  if (open) {
    renderDrawer();
    const audio = voiceMode !== "text" && speaks(cid) ? playTurn(cid, r.index) : null;
    afterReply(audio);
  }
  if (r.revealed.length) toast(`Added to What I know: ${r.revealed_labels.join(", ")}`);   // the fact is saved either way
  if (open && r.points_to?.length) highlightNotes(r.points_to);
}

/** A one-line description of where the student is, so Sam can coach the next step. */
function screenSummary() {
  const planning = V.phase === "quarter" ? ` (planning Q${V.quarters.length + 1})` : "";
  return `${V.phase}${planning}; open leads: ${V.leads.filter((l) => !l.done).length}; folder cards rated: ${Object.keys(V.evidence || {}).length}`;
}

/* ---------------------------------------------------------------- voice */

/** The turns of one conversation so far. */
const conversation = (cid) => (cid === "mentor" ? V.mentor : V.chats?.[cid]) || [];
/** Whether this person has a voice (and voices are switched on for this deployment). */
const speaks = (cid) => (cid === "mentor" ? S.mentor_voice : S.voice_enabled && char(cid)?.voice);

let audioEl = null;   // the reply that is playing, so a new one (or the microphone) can stop it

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

let manualRecording = null;

/** Click once to start recording, click again to stop, transcribe and send. */
async function toggleRecording() {
  const btn = $("#mic");
  if (manualRecording?.recorder.state === "recording") {
    manualRecording.recorder.stop();
    btn.textContent = "Turning your words into text…"; btn.classList.remove("rec"); btn.disabled = true;
    return;
  }
  const state = drawerState, runId = V.id;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    if (drawerState !== state || !btn.isConnected || manualRecording) {
      stream.getTracks().forEach((t) => t.stop());
      return;
    }
    let recorder;
    try { recorder = new MediaRecorder(stream); }
    catch (e) { stream.getTracks().forEach((t) => t.stop()); throw e; }
    const recording = { recorder, stream, state, runId, chunks: [], controller: new AbortController() };
    manualRecording = recording;
    recorder.ondataavailable = (e) => recording.chunks.push(e.data);
    recorder.onstop = () => transcribeAndSend(recording);
    recorder.start();
    btn.textContent = "Listening… click to send"; btn.classList.add("rec");
    if (audioEl) audioEl.pause();
  } catch (e) {
    if (manualRecording?.state === state) stopRecording();
    if (btn.isConnected) $("#derr").textContent = "Your microphone is blocked. Click the microphone icon at the left of the address bar, choose Allow, then click Click to talk again. Or switch to Type.";
  }
}

/** Speech to text on the server (ElevenLabs). Returns the words heard, possibly "". */
async function transcribeRecording(blob, runId, signal) {
  const audio = await recordingWav(blob);
  if (signal.aborted) return "";
  const response = await fetch(`/api/runs/${runId}/stt`, {
    method: "POST", headers: { "Content-Type": "audio/wav" }, body: audio, signal,
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || "Transcription failed");
  return result.text;
}

/** Send a canonical mono PCM WAV so the server can verify the billable audio duration. */
async function recordingWav(blob) {
  const rate = 16000;
  const buffer = await blob.arrayBuffer();
  const decoder = new OfflineAudioContext(1, 1, rate);
  const decoded = await decoder.decodeAudioData(buffer);
  const samples = decoded.length;
  if (!samples || samples > 75 * rate) throw new Error("Keep recorded questions under 75 seconds.");
  const mixer = new OfflineAudioContext(1, samples, rate);
  const source = mixer.createBufferSource();
  source.buffer = decoded;
  source.connect(mixer.destination);
  source.start();
  const pcm = (await mixer.startRendering()).getChannelData(0);
  const bytes = new DataView(new ArrayBuffer(44 + samples * 2));
  const word = (at, value) => [...value].forEach((char, i) => bytes.setUint8(at + i, char.charCodeAt(0)));
  word(0, "RIFF"); bytes.setUint32(4, bytes.byteLength - 8, true); word(8, "WAVE");
  word(12, "fmt "); bytes.setUint32(16, 16, true); bytes.setUint16(20, 1, true);
  bytes.setUint16(22, 1, true); bytes.setUint32(24, rate, true); bytes.setUint32(28, rate * 2, true);
  bytes.setUint16(32, 2, true); bytes.setUint16(34, 16, true);
  word(36, "data"); bytes.setUint32(40, samples * 2, true);
  pcm.forEach((v, i) => bytes.setInt16(44 + i * 2, Math.max(-32768, Math.min(32767, v * 32768)), true));
  return bytes.buffer;
}

/** The recording stopped: release the microphone, transcribe, and send the words. */
async function transcribeAndSend(recording) {
  const { stream, recorder, chunks, state, runId, controller } = recording;
  stream.getTracks().forEach((t) => t.stop());
  const current = () => manualRecording === recording && drawerState === state && V?.id === runId;
  if (!current()) return;
  const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
  const resetMic = () => { const b = $("#mic"); if (b) { b.disabled = false; b.textContent = "Click to talk"; } };
  try {
    const text = await transcribeRecording(blob, runId, controller.signal);
    if (!current()) return;
    if (text) return sendMessage(text);
    resetMic();
    $("#derr").textContent = "I didn't catch that. Try again.";
  } catch (e) {
    if (!current()) return;
    $("#derr").textContent = e.message;
    resetMic();
  } finally {
    if (manualRecording === recording) manualRecording = null;
  }
}

/** Cancel without uploading, including while decoding or transcribing. */
function stopRecording() {
  if (!manualRecording) return;
  const { recorder, stream, controller } = manualRecording;
  manualRecording = null;
  controller.abort();
  recorder.onstop = null;
  if (recorder.state !== "inactive") recorder.stop();
  stream.getTracks().forEach((t) => t.stop());
}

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
