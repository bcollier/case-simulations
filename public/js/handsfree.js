/**
 * Hands-free conversation: listen, notice when the student has finished, send, let the
 * character answer out loud, then listen again.
 *
 * How it decides you've finished: it measures the microphone level many times a second.
 * Speech is anything clearly louder than the room's background noise (measured during the
 * first half second). Once you've said something, a pause of PAUSE_TO_SEND seconds sends it;
 * a countdown ring shows that pause, and talking again cancels it. Short breaths and
 * "um..." pauses don't cut you off. While the character is speaking, it stops listening,
 * so it never hears itself through your speakers.
 */
"use strict";

const PAUSE_TO_SEND = 2.2;        // seconds of quiet after speech before sending
const MIN_SPEECH = 0.4;           // seconds of speech needed before a pause counts (ignores coughs and clicks)
const MAX_TURN = 60;              // seconds; a single turn is sent after this no matter what
const IDLE_RESET = 30;            // seconds of silence before the recording restarts (keeps uploads small)
const NOISE_MULTIPLIER = 3.0;     // speech must be this many times louder than the measured background
const MIN_SPEECH_LEVEL = 0.018;   // ...and at least this loud (RMS), for very quiet rooms

let HF = null;   // {stream, ctx, analyser, recorder, chunks, state, ...} while hands-free is on

/** Turn hands-free on (asks for the microphone the first time) and start listening. */
async function startHandsfree() {
  if (HF) { listenAgain(); return; }
  const state = drawerState;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    if (drawerState !== state || voiceMode !== "handsfree" || !$("#hf") || HF) {
      stream.getTracks().forEach((t) => t.stop());
      return;
    }
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    ctx.createMediaStreamSource(stream).connect(analyser);
    HF = { stream, ctx, analyser, samples: new Float32Array(analyser.fftSize), noise: 0, noiseFrames: 0,
           recorder: null, chunks: [], state: "idle", speech: 0, quietSince: 0, turnStart: 0, raf: 0, paused: false };
    listenAgain();
    loop();
  } catch (e) {
    hfStatus("blocked", "Your microphone is blocked. Click the microphone icon at the left of the address bar, choose Allow, then click Start listening. Or switch to Type.");
  }
}

/** Turn hands-free off and release the microphone. */
function stopHandsfree() {
  if (!HF) return;
  HF.controller?.abort();
  cancelAnimationFrame(HF.raf);
  discardRecording();
  HF.stream.getTracks().forEach((t) => t.stop());
  HF.ctx.close().catch(() => {});
  HF = null;
}

/** Stop the current recording without sending it. */
function discardRecording() {
  try { if (HF.recorder && HF.recorder.state === "recording") { HF.recorder.onstop = null; HF.recorder.stop(); } } catch (e) { /* already stopped */ }
}

/** Start a fresh recording and wait for the student to speak. */
function listenAgain() {
  if (!HF || HF.paused || HF.state === "listening" || HF.state === "hearing") return;
  HF.chunks = [];
  HF.recorder = new MediaRecorder(HF.stream);
  HF.recorder.ondataavailable = (e) => HF && HF.chunks.push(e.data);
  HF.recorder.start(250);
  Object.assign(HF, { state: "listening", speech: 0, quietSince: 0, turnStart: performance.now() });
  hfStatus("listening", "Listening… speak whenever you're ready.");
}

/** Pause listening (for example while the character is talking). */
function holdHandsfree(state, text) {
  if (!HF) return;
  discardRecording();
  HF.state = state;
  hfStatus(state, text);
}

/** The level meter and the speech/pause detector, about 60 times a second. */
function loop() {
  if (!HF) return;
  HF.analyser.getFloatTimeDomainData(HF.samples);
  const level = Math.sqrt(HF.samples.reduce((sum, x) => sum + x * x, 0) / HF.samples.length);
  if (HF.noiseFrames < 30) { HF.noise += level; HF.noiseFrames++; }   // the first half second sets the background level
  const background = HF.noise / Math.max(HF.noiseFrames, 1);
  const speaking = level > Math.max(MIN_SPEECH_LEVEL, background * NOISE_MULTIPLIER);
  drawLevel(level);
  if (HF.state === "listening") detect(speaking);
  HF.raf = requestAnimationFrame(loop);
}

/** Decide, one frame at a time, whether the student is talking, pausing, or done. */
function detect(speaking) {
  const now = performance.now(), dt = 1 / 60;   // dt: one frame, in seconds
  if (speaking) {
    HF.speech += dt;
    HF.quietSince = 0;
    if (HF.speech > 0.15) hfStatus("hearing", "Go on, I'm listening…");
  } else if (HF.speech >= MIN_SPEECH) {
    HF.quietSince = HF.quietSince || now;
    const waited = (now - HF.quietSince) / 1000;
    drawCountdown(waited / PAUSE_TO_SEND);
    if (waited >= PAUSE_TO_SEND) return finishTurn();
  } else if ((now - HF.turnStart) / 1000 > IDLE_RESET) {
    holdHandsfree("idle", "");   // nothing said for a while: start a clean recording
    listenAgain();
  }
  if ((now - HF.turnStart) / 1000 > MAX_TURN && HF.speech >= MIN_SPEECH) finishTurn();
  if (HF.state === "listening" && !HF.quietSince) drawCountdown(0);
}

/** The student finished: transcribe what they said and send it. */
function finishTurn() {
  const session = HF, recorder = session.recorder, state = drawerState, runId = V.id;
  const controller = new AbortController();
  session.controller = controller;
  const current = () => HF === session && drawerState === state && V?.id === runId && !session.paused;
  HF.state = "sending";
  drawCountdown(0);
  hfStatus("sending", "Got it. Turning your words into text…");
  recorder.onstop = async () => {
    if (!current()) return;
    const blob = new Blob(session.chunks, { type: recorder.mimeType || "audio/webm" });
    try {
      const text = await transcribeRecording(blob, runId, controller.signal);
      if (!current()) return;
      if (!text) { HF.state = "idle"; listenAgain(); hfStatus("listening", "I didn't catch that. Try again."); return; }
      await sendMessage(text);   // the reply plays out loud, then afterReply() starts listening again
      if (current() && session.state === "sending") setTimeout(() => { if (current()) listenAgain(); }, 1500);
    } catch (e) {
      if (!current()) return;
      hfStatus("error", e.message);
      session.state = "idle";
      setTimeout(() => { if (current()) listenAgain(); }, 1500);
    }
  };
  recorder.stop();
}

/** Called when the character's reply has been shown (and spoken, if voices are on). */
function afterReply(audio) {
  if (!HF || voiceMode !== "handsfree") return;
  if (audio) {
    holdHandsfree("speaking", "");
    audio.addEventListener("ended", () => setTimeout(listenAgain, 400), { once: true });
    audio.addEventListener("error", () => listenAgain(), { once: true });
  } else {
    HF.state = "waiting";
    setTimeout(listenAgain, 600);
  }
}

/* ---------------------------------------------------------------- drawing */

/** The status line's title for each state. */
const HF_STATES = { listening: "Listening", hearing: "Hearing you", sending: "Sending", speaking: "Speaking", paused: "Paused", blocked: "Microphone blocked", error: "Something went wrong" };

/** The hands-free panel: a level orb with a countdown ring, a status line and a pause button. */
function handsfreeHtml() {
  return `<div class="hf" id="hf">
    <div class="orb" id="orb"><svg viewBox="0 0 120 120" aria-hidden="true"><circle class="hf-track" cx="60" cy="60" r="54"/><circle class="hf-count" id="hfCount" cx="60" cy="60" r="54"/></svg>
      <span class="orb-core"></span></div>
    <div><b id="hfTitle">Starting…</b><div class="small" id="hfText">Allow the microphone if your browser asks.</div>
      <div class="small muted" style="margin-top:6px">Speak naturally. When you pause for about two seconds, it sends. Keep talking to cancel the send.</div>
      <button class="btn ghost small" id="hfToggle" style="margin-top:8px">Pause listening</button></div></div>`;
}

/** Update the status line (title from the state, plus an optional message) and the orb's look.
 *  Uses textContent, so names are shown as typed and need no HTML escaping. */
function hfStatus(state, text) {
  const title = $("#hfTitle"), body = $("#hfText"), hf = $("#hf");
  if (!title) return;
  title.textContent = state === "speaking" ? `${drawerState?.kind === "mentor" ? "Sam" : (char(drawerState?.id)?.name.split(" ")[0] || "")} is speaking…` : HF_STATES[state] || "";
  if (text !== undefined && text !== "") body.textContent = text;
  else if (state === "speaking") body.textContent = "I'll listen again when they finish.";
  hf.dataset.state = state;
}

/** Make the orb pulse with the microphone level. */
function drawLevel(level) {
  const orb = $("#orb");
  if (orb) orb.style.setProperty("--level", Math.min(1, level * 12).toFixed(3));
}

/** Fill the countdown ring (0 = empty, 1 = about to send). */
function drawCountdown(fraction) {
  const ring = $("#hfCount");   // the ring's circumference is 2π × 54 ≈ 339.3
  if (ring) ring.style.strokeDashoffset = String(339.3 * (1 - Math.min(1, fraction)));
}

/** Wire the panel after each redraw of the conversation. */
function bindHandsfree() {
  $("#hfToggle").onclick = () => {
    if (!HF) return startHandsfree();
    HF.paused = !HF.paused;
    $("#hfToggle").textContent = HF.paused ? "Start listening" : "Pause listening";
    if (HF.paused) {
      HF.controller?.abort();
      holdHandsfree("paused", "Paused. Click Start listening when you're ready.");
    }
    else listenAgain();
  };
  if (HF) hfStatus(HF.state, HF.state === "listening" ? "Listening… speak whenever you're ready." : undefined);
  else startHandsfree();
}
