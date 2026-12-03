/**
 * The "Request an invitation" page: sends the form to /api/invites and thanks the visitor.
 * The hidden "website" field is a honeypot: people never see it; bots that fill it are ignored.
 */
"use strict";

document.getElementById("req").onsubmit = async (e) => {
  e.preventDefault();
  const value = (id) => document.getElementById(id).value;
  const body = { email: value("email"), name: value("name"), role: value("role"), org: value("org"), note: value("note"), website: value("website") };
  const err = document.getElementById("err");
  err.textContent = "";
  try {
    const r = await fetch("/api/invites", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Something went wrong. Try again.");
    document.getElementById("req").hidden = true;
    document.getElementById("thanks").hidden = false;
  } catch (ex) {
    err.textContent = ex.message;
  }
};
