/**
 * Detector math for the practice round: the same equal-variance binormal model as fogline/engine.py,
 * so the practice charts match the real game. Pure functions; unit-tested in tests/js/sim.test.mjs.
 */
"use strict";

// ---------- detector math (practice round, client side) ----------
const erf = (x) => { const t = 1 / (1 + 0.3275911 * Math.abs(x)); const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x); return x >= 0 ? y : -y; };
const Phi = (x) => 0.5 * (1 + erf(x / Math.SQRT2));
const cut = (t) => -0.5 + 4 * t;
const STALL_SHARE = 1 / 20;   // unanswered checks that leave a car blocking a lane (fogline/engine.py)
function practiceNight(dprime, t, team, cap) {
  const H = 800, L = 9600, rec = 1 - Phi(cut(t) - dprime), fpr = 1 - Phi(cut(t));
  const tp = H * rec, fp = L * fpr, flags = tp + fp;
  return { recall: rec, precision: tp / Math.max(flags, 1e-9), tp, fp, fn: H - tp, flags, capacity: team * cap, stalls: Math.max(0, flags - team * cap) * STALL_SHARE };
}

// Let Node load this file for unit tests (browsers ignore this).
if (typeof module !== "undefined") module.exports = { erf, Phi, cut, practiceNight, STALL_SHARE };
