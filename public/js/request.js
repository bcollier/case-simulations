/**
 * The "Request an invitation" page: sends the form to /api/invites and thanks the visitor.
 * The hidden "website" field is a honeypot: people never see it; bots that fill it are ignored.
 */
"use strict";

document.getElementById("req").onsubmit = async (event) => {
  event.preventDefault();
  const value = (id) => document.getElementById(id).value;
  const body = { email: value("email"), name: value("name"), role: value("role"), org: value("org"), note: value("note"), website: value("website") };
  const errorBox = document.getElementById("err");
  errorBox.textContent = "";
  try {
    const response = await fetch("/api/invites", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    // The server explains what's wrong in "detail" (for example, an invalid email).
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail || "Something went wrong. Try again.");
    document.getElementById("req").hidden = true;
    document.getElementById("thanks").hidden = false;
  } catch (error) {
    errorBox.textContent = error.message;
  }
};
