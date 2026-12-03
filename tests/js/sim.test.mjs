// Unit tests for public/js/sim.js (the practice round's detector math).
// Run: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { erf, Phi, cut, practiceNight } = require("../../public/js/sim.js");

test("erf and Phi match known values", () => {
  assert.ok(Math.abs(erf(0)) < 1e-7);
  assert.ok(Math.abs(erf(1) - 0.8427) < 1e-3);
  assert.ok(Math.abs(erf(-1) + 0.8427) < 1e-3);
  assert.ok(Math.abs(Phi(0) - 0.5) < 1e-7);
  assert.ok(Math.abs(Phi(1.645) - 0.95) < 1e-3);
});

test("threshold 0..1 maps to the engine's score cutoff -0.5..3.5", () => {
  assert.equal(cut(0), -0.5);
  assert.equal(cut(1), 3.5);
});

test("lowering the threshold raises recall and lowers precision", () => {
  const strict = practiceNight(2.0, 0.6, 4, 25), loose = practiceNight(2.0, 0.2, 4, 25);
  assert.ok(loose.recall > strict.recall);
  assert.ok(loose.precision < strict.precision);
});

test("counts add up: flags = caught + false alarms; caught + missed = 40 hazards", () => {
  const n = practiceNight(2.0, 0.3, 4, 25);
  assert.ok(Math.abs(n.flags - (n.tp + n.fp)) < 1e-9);
  assert.ok(Math.abs(n.tp + n.fn - 40) < 1e-9);
});

test("stalls are flags beyond what the team can check, never negative", () => {
  const busy = practiceNight(2.0, 0.2, 4, 25);
  assert.equal(busy.capacity, 100);
  assert.ok(Math.abs(busy.stalls - (busy.flags - 100)) < 1e-9);
  assert.equal(practiceNight(2.0, 0.9, 10, 25).stalls, 0);
});

test("a better sensor (higher d') gives fewer false alarms at the same recall", () => {
  const find95 = (d) => { let t = 1; while (practiceNight(d, t, 4, 25).recall < 0.95) t -= 0.001; return practiceNight(d, t, 4, 25); };
  const cameras = find95(2.0), better = find95(2.7);
  assert.ok(better.fp < cameras.fp / 1.8, `${better.fp} vs ${cameras.fp}`);
});

test("matches the engine's numbers: cameras at 95% flag about 211 a night", () => {
  let t = 1; while (practiceNight(2.0, t, 4, 25).recall < 0.95) t -= 0.0005;
  assert.ok(Math.abs(practiceNight(2.0, t, 4, 25).flags - 211) < 4);
});
