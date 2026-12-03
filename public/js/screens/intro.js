/**
 * Intro: the sound / talk-or-type setup card, then Ingrid's narrated introduction.
 *
 * Ingrid's lines live in /intro.json. Her voice was recorded once with ElevenLabs
 * (scripts/make_narration.py) together with word timings, so captions light up word by
 * word as she speaks. Without a recording, captions run at a natural speaking pace.
 */
"use strict";

let INTRO = null;              // /intro.json plus the audio manifest, loaded once
let soundChecked = false;      // the setup card is shown once per visit

/** Load the intro script and, if recorded, its audio manifest. */
async function loadIntro() {
  if (INTRO) return INTRO;
  INTRO = await api("/intro.json");
  try { INTRO.audio = await api("/audio/intro-manifest.json"); } catch (e) { INTRO.audio = null; }
  return INTRO;
}

/* ---------------------------------------------------------------- setup card */

/** "Before we start": sound on or off, and type or talk. Sets defaults for the intro and every interview. */
function soundCheck() {
  header("story");
  let sound = true, talk = false;
  $("#main").innerHTML = `<section class="intro setup"><div class="fogA"></div><div class="fogB"></div>
    <div class="setup-card">
      <img class="setup-icon" src="/img/icon-team.svg" alt="">
      <h2>Before we start</h2>
      <p>This game is best played with <b>sound on</b>. Your boss and your team talk to you, so <b>headphones</b> are a good idea.</p>
      <div class="setup-q">Sound</div>
      <div class="tiles two" id="snd">
        <button class="tile on" data-v="on"><b>Sound on</b><small>Hear the characters' voices, with captions.</small></button>
        <button class="tile" data-v="off"><b>Sound off</b><small>Captions only.</small></button></div>
      <div class="setup-q">When you talk to people in the game</div>
      <div class="tiles two" id="mode">
        <button class="tile on" data-v="type"><b>I'll type</b><small>Good for a library or anywhere quiet.</small></button>
        <button class="tile" data-v="talk"><b>I'll talk out loud</b><small>Uses your microphone. Your words appear as text.</small></button></div>
      <p class="small muted" style="margin-top:10px">You can switch any time inside a conversation.</p>
      <div class="foot"><span></span><button class="btn" id="go">Start</button></div>
    </div></section>`;
  const pick = (id, set) => $$(`#${id} .tile`).forEach((tile) => tile.onclick = () => {
    $$(`#${id} .tile`).forEach((x) => x.classList.remove("on"));
    tile.classList.add("on");
    set(tile.dataset.v);
  });
  pick("snd", (v) => { sound = v === "on"; });
  pick("mode", (v) => { talk = v === "talk"; });
  $("#go").onclick = () => {
    voiceMode = talk ? "talk" : sound ? "listen" : "text";
    saveSetting("fog_mode", voiceMode);
    saveSetting("fog_intro_muted", sound ? "0" : "1");
    soundChecked = true;
    story();   // this click counts as the user gesture browsers require before audio can play
  };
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

function introHtml(intro) {
  const who = char(intro.speaker), muted = loadSetting("fog_intro_muted") === "1";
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
    <div class="tap" id="tap" hidden><button class="btn" id="tapbtn">Play with sound</button></div>
  </section>`;
}

/**
 * The scene player. One animation loop reads the audio clock (or a simulated clock when
 * there is no recording), lights up the caption words already spoken, and moves to the
 * next scene shortly after the last word.
 */
function introPlayer(intro) {
  const N = intro.scenes.length;
  const p = { i: 0, paused: false, muted: loadSetting("fog_intro_muted") === "1", words: [], audio: null, raf: 0, clock: 0, last: 0 };

  p.stop = () => { cancelAnimationFrame(p.raf); if (p.audio) { p.audio.pause(); p.audio = null; } };
  p.go = (k) => { p.stop(); p.i = Math.max(0, Math.min(N - 1, k)); showScene(); };

  async function showScene() {
    const sc = intro.scenes[p.i];
    $("#slide").innerHTML = sc.avatar
      ? `<div class="slide-card"><img src="/img/logo.svg" alt="Confluence Mobility" style="width:60%"></div>`
      : `<div class="slide-art ${sc.contain ? "contain" : ""}"><img src="/img/${sc.art}" alt=""></div>`;
    $$("#chips li").forEach((li, k) => li.className = k < p.i ? "done" : k === p.i ? "now" : "");
    $("#back").disabled = p.i === 0;
    $("#next").textContent = p.i === N - 1 ? "Start the warm-up" : "Next";
    p.words = await sceneWords(intro, p.i, sc.line);
    $("#captions").innerHTML = p.words.map((w) => `<span>${esc(w.w)}</span>`).join(" ");
    p.clock = 0; p.last = performance.now();
    $(".speaker").classList.toggle("talking", !p.paused);
    if (intro.audio && !p.muted) playSceneAudio();
    p.raf = requestAnimationFrame(tick);
  }

  function playSceneAudio() {
    p.audio = new Audio(`/audio/intro-${p.i}.mp3`);
    if (!p.paused) p.audio.play().catch(() => {   // autoplay blocked: ask for a tap
      p.paused = true; p.updatePauseButton(); $("#tap").hidden = false;
    });
  }

  function tick() {
    const now = performance.now();
    if (!p.paused) p.clock += (now - p.last) / 1000;
    p.last = now;
    const t = p.audio ? p.audio.currentTime : p.clock;
    $$("#captions span").forEach((span, k) => span.classList.toggle("said", p.words[k].s <= t));
    const lastWordEnds = p.words.length ? p.words[p.words.length - 1].e : 0;
    const audioDone = !p.audio || p.audio.ended || p.audio.paused;
    if (!p.paused && p.i < N - 1 && t >= lastWordEnds + 0.9 && audioDone) { p.go(p.i + 1); return; }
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
    route();
  };
  p.count = N;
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
