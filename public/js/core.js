/**
 * Core: shared state, small helpers, the API client, avatars, the header, and routing.
 *
 * The Fog Line front end is plain JavaScript with no build step. Each file is a classic
 * script loaded in order by index.html; top-level names are shared between files.
 */
"use strict";

const TITLE = "The Fog Line: An AI Strategy Simulation";

/* ---------------------------------------------------------------- shared state */

let S = null;                    // the scenario from /api/scenario (characters, quarters, levers...)
let V = null;                    // the student's run as the server shows it (/api/runs/{id})
let drawerState = null;          // the side panel: {kind: "people" | "character" | "mentor", id}
let voiceMode = loadSetting("fog_mode") || "text";   // "text" | "listen" | "talk"

/* ---------------------------------------------------------------- small helpers */

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

/** Escape text for safe use inside HTML. */
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** $1,234,567 → "$1.23M"; $90,000 → "$90K"; 0 → "$0"; negatives get a real minus sign. */
function money(n) {
  const abs = Math.abs(n);
  if (abs < 500) return "$0";
  const amount = abs >= 1e6 ? (abs / 1e6).toFixed(2) + "M" : Math.round(abs / 1000) + "K";
  return (n < 0 ? "−" : "") + "$" + amount;
}

/** 0.953 → "95%"; null → "?" (a number the student hasn't found yet). */
const pct = (x) => (x == null ? "?" : Math.round(x * 100) + "%");
const recallPercent = (x) => x == null ? "?" : (x * 100).toFixed(1) + "%";

/** localStorage that never throws (private windows and blocked storage just lose the setting). */
function saveSetting(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* not essential */ } }
function loadSetting(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }

/** The id of this browser's game, so the title screen can offer "Continue". */

/** True when the student chose "Sound off" (on the setup card or the intro's mute button). */
const soundIsOff = () => loadSetting("fog_intro_muted") === "1";

/** A short message at the bottom of the screen. */
function toast(message) {
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = message;
  document.body.append(el);
  setTimeout(() => el.remove(), 3200);
}

/* ---------------------------------------------------------------- API */

/** GET (no body) or POST JSON. Throws an Error with the server's message on failure. */
async function api(path, body, opts = {}) {
  const init = body === undefined ? opts
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), ...opts };
  const r = await fetch(path, init);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

/** API call scoped to the current run: runApi("/quarter", decision). */
const runApi = (path, body) => api(`/api/runs/${V.id}${path}`, body);

/* ---------------------------------------------------------------- people */

/** A character from the scenario by id ("marco", "dana", ...). */
const char = (id) => S.characters.find((c) => c.id === id);

/** "Marco Ruiz" → "Marco": characters are addressed by first name everywhere. */
const firstName = (name) => name.split(" ")[0];

/** "Marco Ruiz" → "MR", shown under the portrait while it loads (or if it fails). */
const initials = (name) => name.split(" ").map((w) => w[0]).join("").slice(0, 2);

/** A round portrait. Initials sit underneath, so a missing photo still looks right. */
function avatar(id, size = 48) {
  if (id === "mentor") return `<span class="av s${size} sam">S<img src="/img/avatar-sam.jpg" alt=""></span>`;
  const c = char(id);
  return `<span class="av s${size} ${id}">${esc(initials(c.name))}<img src="/img/${c.avatar}" alt=""></span>`;
}

// A portrait that fails to load is removed, revealing the initials (CSP blocks inline onerror handlers).
document.addEventListener("error", (e) => {
  if (e.target.tagName === "IMG" && e.target.closest(".av")) e.target.remove();
}, true);

/* ---------------------------------------------------------------- header */

/** Steps on the progress road, keyed by phase (quarters are q1..q4). */
const ROAD = [["story", "Intro"], ["pre", "Warm-up"], ["briefing", "Practice"], ["investigate", "Investigate"],
              ["q1", "Q1"], ["q2", "Q2"], ["q3", "Q3"], ["q4", "Q4"], ["debrief", "Audit"], ["post", "Check"], ["final", "Done"]];

/** Draw the header for the current step: progress road, company gauges, People and mentor buttons. */
function header(now) {
  $("#bar").hidden = false;
  $(".brand span").innerHTML = `The Fog Line<small>An AI Strategy Simulation</small>`;
  const idx = ROAD.findIndex(([key]) => key === now);
  $("#road").innerHTML = ROAD.map(([, label], i) =>
    `<li class="${i < idx ? "done" : i === idx ? "now" : ""}" title="${label}">${label}</li>`).join("");
  $("#gauges").innerHTML = showsCompanyStats() ? gaugesHtml(V.state) : "";
  $("#peopleBtn").hidden = !(V && ["investigate", "quarter"].includes(V.phase));
  mentorButton(V && V.phase !== "story");
}

/** The company gauges appear once the student is running the company (from the investigation on). */
const showsCompanyStats = () => V && ["investigate", "quarter", "debrief", "post", "final"].includes(V.phase);

/** The four gauges in the header: cash, city trust, rider rating and team size. */
function gaugesHtml(st) {
  return [["icon-cash.svg", "Cash", money(st.cash)], ["icon-permit.svg", "City trust", Math.round(st.city_trust)],
          ["icon-riders.svg", "Riders", st.rider_rating.toFixed(1) + "★"], ["icon-team.svg", "Team", st.team]]
    .map(([icon, label, value]) => `<div class="gauge"><img src="/img/${icon}" alt=""><span>${label}<b class="num">${value}</b></span></div>`)
    .join("");
}

/* ---------------------------------------------------------------- boot and routing */

/** Load the scenario and restore a valid browser session or single-use resume link. */
async function boot() {
  S = await api("/api/scenario");
  try { localStorage.removeItem("fogline_run2"); } catch (e) { /* storage can be disabled */ }
  const fragment = new URLSearchParams(location.hash.slice(1));
  const resume = fragment.get("resume");
  const invite = fragment.get("code") || new URLSearchParams(location.search).get("code");
  welcomeCode = invite || "";
  if (location.hash || location.search) history.replaceState(null, "", location.pathname);
  try {
    if (resume) {
      const [id, token] = resume.split(".");
      if (!/^[a-f0-9]{32}$/.test(id || "") || !token) throw new Error("This resume link is incomplete.");
      V = await api(`/api/runs/${id}/resume`, { token });
    } else if (!invite) {
      V = await api("/api/runs/current");
    }
  } catch (e) {
    V = null;
    if (resume) toast(e.message);
  }
  $("#peopleBtn").onclick = () => openDrawer({ kind: "people" });
  $("#saveBtn").onclick = openSaveBox;
  // Opening a credential link at the same path can change only the fragment.
  window.addEventListener("hashchange", () => {
    const link = new URLSearchParams(location.hash.slice(1));
    if (link.has("resume") || link.has("code")) location.reload();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#savebox").hidden) closeSaveBox(); });
  $("#scrim").onclick = closeDrawer;
  route();
}

/** Show the screen for the run's current phase. */
function route() {
  window.scrollTo(0, 0);
  clearCoach();
  if (!V) return welcome();
  // One screen per phase; the warm-up and the final check share a screen.
  const screens = {
    story, pre: () => check("pre"), briefing: practice, investigate, quarter: decision,
    debrief: debriefView, post: () => check("post"), final: finalView,
  };
  screens[V.phase]();
}
