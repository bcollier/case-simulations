/**
 * Celebrations: when the student completes a guided step, a short jingle (only with sound
 * on), a confetti burst from the control they used, and a message saying what they did.
 *
 * The jingle is synthesized with the Web Audio API, so there's no sound file to load.
 * Confetti respects "reduce motion": the message still appears, the confetti doesn't.
 */
"use strict";

const JINGLE = [523.25, 659.25, 783.99, 1046.5];   // C5 E5 G5 C6: a quick rising arpeggio
const CONFETTI_COLORS = ["#c41230", "#fdb515", "#008f91", "#ffffff", "#6d6e71"];
let audioContext = null;   // created on first use (browsers allow audio only after a click)

/** Celebrate a finished step at `target` with a short message. */
function celebrate(target, message) {
  playJingle();
  burstConfetti(target);
  showCheer(message);
}

/** A bright four-note arpeggio, skipped when the student chose "Sound off". */
function playJingle() {
  if (soundIsOff()) return;
  try {
    audioContext = audioContext || new (window.AudioContext || window.webkitAudioContext)();
    const start = audioContext.currentTime + 0.02;
    JINGLE.forEach((freq, i) => {
      const osc = audioContext.createOscillator(), gain = audioContext.createGain();
      osc.type = "triangle";
      osc.frequency.value = freq;
      const t = start + i * 0.09;
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.exponentialRampToValueAtTime(0.22, t + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + (i === JINGLE.length - 1 ? 0.6 : 0.22));
      osc.connect(gain).connect(audioContext.destination);
      osc.start(t);
      osc.stop(t + 0.7);
    });
  } catch (e) { /* audio isn't essential */ }
}

/** About 60 pieces of confetti fly up and fall from the target's center. */
function burstConfetti(target) {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const el = typeof target === "string" ? $(target) : target;
  const box = el ? el.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2, width: 0, height: 0 };   // no target: the screen's center
  const cx = box.left + box.width / 2, cy = box.top + box.height / 2;
  for (let i = 0; i < 60; i++) {
    const bit = document.createElement("i");
    bit.className = "confetti";
    const angle = Math.random() * Math.PI * 2, distance = 80 + Math.random() * 170;   // the CSS animation flies each piece out, up and down
    bit.style.cssText = `left:${cx}px;top:${cy}px;background:${CONFETTI_COLORS[i % CONFETTI_COLORS.length]};`
      + `--dx:${Math.cos(angle) * distance}px;--dy:${Math.sin(angle) * distance - 120}px;--rot:${Math.random() * 720 - 360}deg;`
      + `animation-delay:${Math.random() * 80}ms`;
    document.body.append(bit);
    setTimeout(() => bit.remove(), 1500);
  }
}

/** A big "You did it" banner with what the student achieved, gone after about two seconds. */
function showCheer(message) {
  $$(".cheer").forEach((c) => c.remove());
  const cheer = document.createElement("div");
  cheer.className = "cheer";
  cheer.setAttribute("role", "status");
  cheer.innerHTML = `<b>You did it!</b><span>${esc(message)}</span>`;
  document.body.append(cheer);
  setTimeout(() => cheer.remove(), 2400);
}
