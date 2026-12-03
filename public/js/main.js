/**
 * Start the game. Loaded last, so every screen function from the other scripts exists.
 * If the scenario can't load (server down), say so on the page instead of a blank screen.
 */
"use strict";

boot().catch((e) => { $("#main").innerHTML = `<div class="page"><div class="card err">Could not load: ${esc(e.message)}</div></div>`; });
