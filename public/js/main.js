/**
 * Start the game.
 */
"use strict";

boot().catch((e) => { $("#main").innerHTML = `<div class="page"><div class="card err">Could not load: ${esc(e.message)}</div></div>`; });
