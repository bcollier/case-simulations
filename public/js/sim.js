/**
 * Detector math for the practice round: the same equal-variance binormal model as fogline/engine.py,
 * so the practice charts match the real game. Pure functions; unit-tested in tests/js/sim.test.mjs.
 */
"use strict";

/** The error function, by the Abramowitz and Stegun approximation 7.1.26 (error under 1.5e-7). */
function erf(x) {
  const t = 1 / (1 + 0.3275911 * Math.abs(x));
  const poly = ((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592;
  const y = 1 - poly * t * Math.exp(-x * x);
  return x >= 0 ? y : -y;   // erf is odd: erf(-x) = -erf(x)
}

/** The standard normal CDF. */
const Phi = (x) => 0.5 * (1 + erf(x / Math.SQRT2));

/** The slider's threshold (0..1) as a score cutoff on the engine's scale (-0.5..3.5). */
const cut = (t) => -0.5 + 4 * t;

const STALL_SHARE = 1 / 20;   // unanswered checks that leave a car blocking a lane (fogline/engine.py)

/**
 * One practice fog night: 800 real people and 9,600 look-alikes are scored by a detector with
 * separation `dprime`; everything above the threshold `t` is flagged for a human check.
 * `team` operators can each clear `cap` checks; the checks left over cause stalls.
 */
function practiceNight(dprime, t, team, cap) {
  const hazards = 800, lookalikes = 9600;
  const recall = 1 - Phi(cut(t) - dprime), falseAlarmRate = 1 - Phi(cut(t));
  const tp = hazards * recall, fp = lookalikes * falseAlarmRate, flags = tp + fp;
  return { recall, precision: tp / Math.max(flags, 1e-9), tp, fp, fn: hazards - tp, flags, capacity: team * cap,
           stalls: Math.max(0, flags - team * cap) * STALL_SHARE };
}

// Let Node load this file for unit tests (browsers ignore this).
if (typeof module !== "undefined") module.exports = { erf, Phi, cut, practiceNight, STALL_SHARE };
