/**
 * Intro: the sound / talk-or-type setup card, then Ingrid's narrated introduction.
 *
 * Ingrid's lines live in /intro.json. Her voice was recorded once with ElevenLabs
 * (scripts/make_narration.py) together with word timings, so captions light up word by
 * word as she speaks. Without a recording, captions run at a natural speaking pace.
 */
"use strict";

let INTRO = null;              // /intro.json plus the audio manifest, loaded once
const ADVANCE_PAUSE = 1.0;     // seconds of quiet after Ingrid finishes before the next scene
let soundChecked = false;      // the setup card is shown once per visit

/** Load the intro script and, if recorded, its audio manifest. */
async function loadIntro() {
  if (INTRO) return INTRO;
  INTRO = await api("/intro.json");
  try { INTRO.audio = await api("/audio/intro-manifest.json"); } catch (e) { INTRO.audio = null; }
  return INTRO;
}

/* ---------------------------------------------------------------- setup card */

/** Line icons for the setup choices (stroke uses currentColor, so they follow the theme). */
const SETUP_ICONS = {
  sound: `<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M10 26h10l14-12v36L20 38H10z" fill="currentColor" opacity=".15"/><path d="M10 26h10l14-12v36L20 38H10z"/><path d="M42 24c4 4 4 12 0 16M48 18c8 8 8 20 0 28"/></svg>`,
  quiet: `<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M10 26h10l14-12v36L20 38H10z" fill="currentColor" opacity=".15"/><path d="M10 26h10l14-12v36L20 38H10z"/><path d="M42 24l14 16M56 24L42 40"/></svg>`,
  type: `<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="6" y="18" width="52" height="30" rx="5" fill="currentColor" opacity=".12"/><rect x="6" y="18" width="52" height="30" rx="5"/><path d="M14 27h4M24 27h4M34 27h4M44 27h6M14 35h4M24 35h4M34 35h4M44 35h6M20 42h24"/></svg>`,
  talk: `<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="24" y="8" width="16" height="30" rx="8" fill="currentColor" opacity=".15"/><rect x="24" y="8" width="16" height="30" rx="8"/><path d="M16 30c0 9 7 16 16 16s16-7 16-16M32 46v10M24 56h16"/></svg>`,
};

/** A big, clear choice card: icon, title, one line, and an optional "Shhh" badge for quiet places. */
const setupChoice = (group, value, icon, title, line, on, quiet = false) => `<button class="choice-card ${on ? "on" : ""}" data-group="${group}" data-v="${value}" aria-pressed="${on}">
  ${quiet ? `<span class="shh" aria-hidden="true">Shhh</span>` : ""}<span class="choice-icon">${SETUP_ICONS[icon]}</span>
  <b>${title}</b><small>${line}</small></button>`;

/** "Before we start": can you play sound, and do you want to type or talk? Sets defaults for the intro and every interview. */
function soundCheck() {
  header("story");
  let sound = true, talk = false;
  $("#main").innerHTML = `<section class="intro setup"><div class="fogA"></div><div class="fogB"></div>
    <div class="setup-card">
      <h2>Before we start</h2>
      <p>Your boss and your team <b>talk to you</b> in this game. It's best with sound on and headphones, but you can play anywhere.</p>
      <div class="setup-q">Can you play sound where you are?</div>
      <div class="choice-row">
        ${setupChoice("sound", "on", "sound", "Yes, sound on", "Hear every character's voice, with captions.", true)}
        ${setupChoice("sound", "off", "quiet", "No, I'm somewhere quiet", "Library, café or shared space? Read captions instead.", false, true)}
      </div>
      <div class="setup-q">How do you want to talk to the characters?</div>
      <div class="choice-row">
        ${setupChoice("mode", "type", "type", "Type my questions", "Quiet and private. Best in a library or anywhere you can't talk.", true, true)}
        ${setupChoice("mode", "talk", "talk", "Speak out loud", "Hands-free: just talk, and it sends when you pause. When your browser asks, click Allow.", false)}
      </div>
      <p class="small mic-help" id="micHelp" hidden>🎙️ Your browser will ask to use your microphone (look near the address bar). Choose <b>Allow while visiting the site</b>.</p>
      <p class="small muted" style="margin-top:12px">You can change both any time inside a conversation.</p>
      <div class="foot"><span></span><button class="btn" id="go">Start</button></div>
    </div></section>`;
  $$(".choice-card").forEach((card) => card.onclick = () => {
    $$(`.choice-card[data-group="${card.dataset.group}"]`).forEach((c) => { c.classList.remove("on"); c.setAttribute("aria-pressed", "false"); });
    card.classList.add("on");
    card.setAttribute("aria-pressed", "true");
    if (card.dataset.group === "sound") sound = card.dataset.v === "on";
    else { talk = card.dataset.v === "talk"; $("#micHelp").hidden = !talk; }
  });
  $("#go").onclick = async () => {
    if (talk) await askForMicrophone();   // ask now, while the directions are on screen
    if (!$(".setup-card")) return;        // the student left (Save & exit) while the browser asked
    voiceMode = talk ? "handsfree" : sound ? "listen" : "text";
    saveSetting("fog_mode", voiceMode);
    saveSetting("fog_intro_muted", sound ? "0" : "1");
    soundChecked = true;
    story();   // this click counts as the user gesture browsers require before audio can play
  };
}

/** Ask the browser for the microphone once, then release it. Returns false if the student said no. */
async function askForMicrophone() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((t) => t.stop());
    return true;
  } catch (e) {
    toast("Microphone not allowed. You can still type, or allow it later from the address bar.");
    return false;
  }
}

/* ---------------------------------------------------------------- narrated intro */

/** Ingrid's introduction: six scenes with face, art, captions and controls. */
async function story() {
  if (!soundChecked) return soundCheck();
  header("story");
  const intro = await loadIntro();
  $("#main").innerHTML = introHtml(intro);
  const player = introPlayer(intro);
  bindIntroControls(player);
  player.go(0);
}

/** The intro's page: Ingrid's portrait, the scene art, chapter chips, captions and controls. */
function introHtml(intro) {
  const who = char(intro.speaker), muted = soundIsOff();
  const chips = intro.scenes.map((sc, k) => `<li><button data-k="${k}">${esc(sc.chip)}</button></li>`).join("");
  const mute = intro.audio ? `<button class="btn ghost small" id="mute" aria-pressed="${muted}">${muted ? "Sound off" : "Sound on"}</button>` : "";
  return `<section class="intro" id="intro">
    <div class="fogA"></div><div class="fogB"></div>
    <div class="intro-stage">
      <div class="speaker">${avatar(who.id, 72).replace("s72", "s72 big")}
        <div class="speaker-name"><b>${esc(who.name)}</b><span>${esc(who.role.split(",")[0])}, ${esc(who.org)}</span></div></div>
      <div class="slide" id="slide"></div>
    </div>
    <ol class="chips" id="chips">${chips}</ol>
    <p class="captions" id="captions" aria-live="polite"></p>
    <div class="intro-btns">
      <button class="btn ghost small" id="skip">Skip intro</button><span class="spacer"></span>
      <button class="btn ghost small" id="back">Back</button>
      <button class="btn ghost small" id="pause" aria-pressed="false">Pause</button>${mute}
      <button class="btn" id="next">Next</button>
    </div>
    <div class="tap" id="tap" hidden><button class="btn" id="tapbtn">Click to play with sound</button></div>
  </section>`;
}

/**
 * The scene player. One animation loop reads the audio clock (or a simulated clock when
 * there is no recording), lights up the caption words already spoken, and moves to the
 * next scene shortly after the last word.
 */
function introPlayer(intro) {
  const sceneCount = intro.scenes.length;
  // i: current scene; words: caption timings; clock: seconds into a scene without a recording; last: previous frame time.
  // shown counts showScene() calls, so a scene whose captions load late doesn't start a second animation loop.
  const p = { i: 0, paused: false, muted: soundIsOff(), words: [], audio: null, raf: 0, clock: 0, last: 0, shown: 0 };

  p.stop = () => { cancelAnimationFrame(p.raf); if (p.audio) { p.audio.pause(); p.audio = null; } };
  p.go = (k) => { p.stop(); p.i = Math.max(0, Math.min(sceneCount - 1, k)); showScene(); };

  /** Draw scene p.i (art, chips, captions) and start its narration and clock. */
  async function showScene() {
    const shown = ++p.shown;
    const sc = intro.scenes[p.i];
    $("#slide").innerHTML = sc.avatar
      ? `<div class="slide-card"><img src="/img/logo.svg" alt="Confluence Mobility" style="width:60%"></div>`
      : `<div class="slide-art ${sc.contain ? "contain" : ""}"><img src="/img/${sc.art}" alt=""></div>`;
    $$("#chips li").forEach((li, k) => li.className = k < p.i ? "done" : k === p.i ? "now" : "");
    $("#back").disabled = p.i === 0;
    $("#next").textContent = p.i === sceneCount - 1 ? "Start the warm-up" : "Next";
    const words = await sceneWords(intro, p.i, sc.line);
    if (shown !== p.shown || !$("#intro")) return;   // another scene started, or the intro ended, while this one loaded
    p.words = words;
    $("#captions").innerHTML = p.words.map((w) => `<span>${esc(w.w)}</span>`).join(" ");
    p.clock = 0; p.last = performance.now();
    $(".speaker").classList.toggle("talking", !p.paused);
    if (intro.audio && !p.muted) playSceneAudio();
    p.raf = requestAnimationFrame(tick);
  }

  /** Play Ingrid's recording for this scene. If the browser blocks autoplay, ask for a click. */
  function playSceneAudio() {
    p.endedAt = 0;
    const audio = p.audio = new Audio(`/audio/intro-${p.i}.mp3`);
    if (!p.paused) audio.play().catch((e) => {
      // Only a real autoplay block should ask for a click; p.stop() pausing this clip also rejects play().
      if (e && e.name === "AbortError") return;
      if (p.audio !== audio) return;
      p.paused = true; p.updatePauseButton(); $("#tap").hidden = false;
    });
  }

  /**
   * The scene clock: the recording's playback position, or a simulated clock without one.
   * After the recording ends, the clock keeps counting from the end, so the scene moves on
   * a beat after Ingrid finishes (an ended <audio> element's currentTime stops at its duration).
   */
  function sceneTime(now) {
    if (!p.audio) return p.clock;
    if (p.audio.ended) {
      p.endedAt = p.endedAt || now;
      return p.audio.duration + (p.paused ? 0 : (now - p.endedAt) / 1000);
    }
    return p.audio.currentTime;
  }

  /** One animation frame: advance the clock, light up spoken words, and move on after the last one. */
  function tick() {
    const now = performance.now();
    if (!p.paused) p.clock += (now - p.last) / 1000;
    p.last = now;
    const t = sceneTime(now);
    $$("#captions span").forEach((span, k) => span.classList.toggle("said", p.words[k].s <= t));
    const lastWordEnds = p.words.length ? p.words[p.words.length - 1].e : 0;
    const speechDone = !p.audio || p.audio.ended;
    if (!p.paused && p.i < sceneCount - 1 && speechDone && t >= Math.max(lastWordEnds, p.audio ? p.audio.duration : 0) + ADVANCE_PAUSE) {
      p.go(p.i + 1);
      return;
    }
    p.raf = requestAnimationFrame(tick);
  }

  p.updatePauseButton = () => {
    $("#pause").textContent = p.paused ? "Play" : "Pause";
    $("#pause").setAttribute("aria-pressed", String(p.paused));
    $(".speaker").classList.toggle("talking", !p.paused);
  };
  p.setPaused = (paused) => {
    p.paused = paused;
    p.updatePauseButton();
    if (p.audio) { if (paused) p.audio.pause(); else p.audio.play().catch(() => {}); }
    p.last = performance.now();
  };
  p.toggleMute = () => {
    p.muted = !p.muted;
    saveSetting("fog_intro_muted", p.muted ? "1" : "0");
    $("#mute").textContent = p.muted ? "Sound off" : "Sound on";
    $("#mute").setAttribute("aria-pressed", String(p.muted));
    p.go(p.i);
  };
  p.finish = async () => {
    p.stop();
    document.onkeydown = null;
    V = await runApi("/phase", { to: "pre" });
    if ($("#intro")) route();   // skip if the student left (Save & exit) while it saved
  };
  p.count = sceneCount;
  return p;
}

/** Word timings for a scene: from the recording if there is one, otherwise paced at about 3.3 words a second. */
async function sceneWords(intro, i, line) {
  if (intro.audio) {
    try { return (await api(`/audio/intro-${i}.json`)).words; } catch (e) { /* fall through to pacing */ }
  }
  let t = 0.3;
  return line.split(" ").map((w) => { const start = t; t += 0.18 + w.length * 0.035; return { w, s: start, e: t }; });
}

/** Buttons, chips and keyboard shortcuts (arrows to move, space to pause). */
function bindIntroControls(p) {
  $("#next").onclick = () => (p.i < p.count - 1 ? p.go(p.i + 1) : p.finish());
  $("#back").onclick = () => p.go(p.i - 1);
  $("#pause").onclick = () => p.setPaused(!p.paused);
  $("#skip").onclick = p.finish;
  $$("#chips button").forEach((b) => b.onclick = () => p.go(Number(b.dataset.k)));
  if ($("#mute")) $("#mute").onclick = p.toggleMute;
  $("#tapbtn").onclick = () => { $("#tap").hidden = true; p.paused = false; p.updatePauseButton(); p.go(p.i); };
  document.onkeydown = (e) => {
    if (!$("#intro")) { document.onkeydown = null; p.stop(); return; }
    if (e.key === "ArrowRight") $("#next").click();
    else if (e.key === "ArrowLeft") p.go(p.i - 1);
    else if (e.key === " " && e.target === document.body) { e.preventDefault(); p.setPaused(!p.paused); }
  };
}
