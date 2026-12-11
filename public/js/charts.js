/**
 * Charts drawn as inline SVG: the two score distributions with the threshold line, and the precision-recall curve.
 */
"use strict";

/**
 * Two stacked curves on one threshold axis: real people and cyclists (top) and look-alikes
 * (bottom). Shapes right of the red threshold line are flagged; counts appear under each label.
 * The quarter screen reuses this chart and swaps in the real counts (see renderForecast).
 */
function distSvg(dprime, t) {
  const W = 620, rowH = 112, pad = 34;
  const xs = [...Array(121).keys()].map((i) => i / 120);   // sample points across the threshold axis
  const X = (x) => pad + x * (W - pad - 10);
  const bell = (z) => Math.exp(-z * z / 2);                 // only the shape matters, so no normalizing

  /** One curve on its own baseline: faint left of the threshold (not flagged), solid right of it (flagged). */
  const row = (y0, f, color, label, count) => {
    const baseline = y0 + rowH;
    const pts = xs.map((x) => [X(x), baseline - f(x) * (rowH - 40)]);
    const area = (keep) => {
      const p = pts.filter((_, i) => keep(xs[i]));
      return p.length ? `M${p[0][0]},${baseline} ` + p.map((q) => `L${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" ") + ` L${p.at(-1)[0]},${baseline} Z` : "";
    };
    return `<path d="${area((x) => x <= t)}" fill="${color}" opacity=".16"/><path d="${area((x) => x >= t)}" fill="${color}" opacity=".75"/>
      <path d="${"M" + pts.map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(" L")}" fill="none" stroke="${color}" stroke-width="2.5"/>
      <line x1="${pad}" x2="${W - 10}" y1="${baseline}" y2="${baseline}" stroke="#d0d0d0"/>
      <text x="${pad}" y="${y0 + 14}" font-size="13" font-weight="700" fill="#000000">${label}</text>
      <text x="${pad}" y="${y0 + 30}" font-size="12.5" fill="#00686a" font-weight="700">${count}</text>`;
  };

  const night = practiceNight(dprime, t, 1, 1);
  return `<svg viewBox="0 0 ${W} ${rowH * 2 + 54}" role="img" aria-label="Score distributions with your threshold">
    ${row(4, (x) => bell(cut(x) - dprime), "#008f91", "Real people the car isn't sure about (800 tonight)", `flagged for a check: ${Math.round(night.tp).toLocaleString()} of 800`)}
    ${row(rowH + 18, (x) => bell(cut(x)), "#9a9b9e", "Look-alikes in the fog: steam, signs, shadows (9,600 tonight)", `sent for a check: ${Math.round(night.fp).toLocaleString()} of 9,600`)}
    <line x1="${X(t)}" x2="${X(t)}" y1="0" y2="${rowH * 2 + 24}" stroke="#c41230" stroke-width="3"/>
    <rect x="${X(t) - 46}" y="${rowH * 2 + 26}" width="92" height="24" rx="12" fill="#000000"/>
    <text x="${X(t)}" y="${rowH * 2 + 43}" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">threshold ${t.toFixed(2)}</text>
    <text x="${pad}" y="${rowH * 2 + 43}" font-size="12" fill="#6d6e71">← more cautious</text>
    <text x="${W - 10}" y="${rowH * 2 + 43}" font-size="12" fill="#6d6e71" text-anchor="end">less cautious →</text>
</svg>`;
}

/**
 * Precision-recall curve with the permit zone (recall ≥ 95%) shaded and the current setting marked.
 * Once Dana has said how other sensors change false alarms, their curves appear dashed for comparison.
 */
function curveSvg(curves, pv) {
  const W = 520, H = 230;
  const x = (recall) => 40 + (recall - 0.5) / 0.5 * (W - 60);   // the axis starts at 50% recall
  const y = (precision) => 14 + (1 - precision) * (H - 44);
  const path = (pts) => pts.filter((q) => q.recall >= 0.5).map((q, i) => `${i ? "L" : "M"}${x(q.recall).toFixed(1)},${y(q.precision).toFixed(1)}`).join(" ");
  const stackNames = { vision: "cameras", hybrid: "+ radar", fusion: "+ lidar" };
  const gridLines = [0, 0.5, 1].map((p) => `<text x="8" y="${y(p) + 4}" font-size="11" fill="#6d6e71">${p}</text><line x1="40" x2="${W - 20}" y1="${y(p)}" y2="${y(p)}" stroke="#f3f3f3"/>`).join("");
  // Each comparison curve is labeled near 60% recall, just above the line.
  const compareCurves = (curves.compare || []).map((c) => `<path d="${path(c.points)}" fill="none" stroke="#9a9b9e" stroke-width="2" stroke-dasharray="6 5"/><text x="${x(0.6)}" y="${y(c.points.find((q) => q.recall < 0.62)?.precision ?? 0.9) - 6}" font-size="11" fill="#6d6e71">${stackNames[c.stack]}</text>`).join("");
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Precision-recall curve">
    <rect x="${x(0.95)}" y="14" width="${x(1) - x(0.95)}" height="${H - 44}" fill="#d6efef"/>
    <text x="${x(0.95) - 4}" y="28" font-size="11" text-anchor="end" fill="#00686a">permit zone →</text>
    ${gridLines}
    ${compareCurves}
    <path d="${path(curves.current.points)}" fill="none" stroke="#000000" stroke-width="3.5"/>
    ${pv ? `<circle cx="${x(Math.max(0.5, pv.recall))}" cy="${y(pv.precision)}" r="8" fill="#c41230" stroke="#000000" stroke-width="2"/>` : ""}
    <text x="40" y="${H - 8}" font-size="11" fill="#6d6e71">recall 50%</text><text x="${W - 20}" y="${H - 8}" font-size="11" fill="#6d6e71" text-anchor="end">100%</text>
    <text x="${W / 2}" y="${H - 8}" font-size="11" fill="#6d6e71" text-anchor="middle">↑ precision · → recall</text>
    ${curves.compare ? "" : `<text x="${W - 24}" y="${H - 52}" font-size="11" fill="#6b4a00" text-anchor="end">Ask Dana how radar or lidar would shift this curve</text>`}
  </svg>`;
}
