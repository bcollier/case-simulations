// Unit tests for public/analytics.js (chart math helpers).
// Run: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { ticks, step, barH, colV, pct, pts, shortSection, lin } = require("../../public/analytics.js");

test("ticks land on clean numbers that cover the range", () => {
  assert.deepEqual(ticks(0, 1, 5), [0, 0.2, 0.4, 0.6, 0.8, 1]);
  assert.deepEqual(ticks(0, 60, 4), [0, 20, 40, 60]);
  assert.equal(step(100, 5), 20);
});

test("bars have rounded data ends and nothing for zero", () => {
  assert.match(barH(10, 0, 60, 14), /^M10,0H56Q60,0 60,4/);
  assert.equal(barH(10, 0, 10, 14), "");
  assert.equal(colV(0, 100, 20, 100), "");
});

test("formats and scales", () => {
  assert.equal(pct(0.404), "40%");
  assert.equal(pts(0.213), "+21 pts");
  assert.equal(pts(-0.05), "−5 pts");
  assert.equal(shortSection("45-884 A · Spring 2026"), "45-884 A · S26");
  assert.equal(lin(0, 10, 0, 100)(5), 50);
});
