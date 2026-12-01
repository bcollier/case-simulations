# Game Design: The Fog Line

> **Update (Nov 30, 2026):** the live-class version described here is shelved (not feasible in the next five months). The plan is a **solo** version first, then a **small-group** version for 2–3 players deciding together over Zoom. See [GAME_DESIGN.md](../GAME_DESIGN.md). Kept for reference.

A class simulation built on my Tesla vs Waymo case. Students are a strategy team at a Pittsburgh robotaxi startup. They have to choose how its cars will see: Tesla's camera-only bet, Waymo's sensor-fusion bet, or a hybrid. Then they run the company for six quarters, deciding each quarter, seeing the consequences, and defending their choices to an AI board.

**The flow:** orientation, data collection, strategy, then decide and defend.

---

## Why a business version instead of the regulator version

Recent versions of the case (Su26, F26) put students at NHTSA choosing between a performance-based and a technology-based standard. V1 asked a business question instead: should a startup copy Tesla's vision-only path or Waymo's fusion path? The game uses V1's question because:

- Business students own a P&L decision more readily than a rulemaking.
- The Tesla vs Waymo differences (cost per car, data scale, weather failure, auditability) become trade-offs the team lives with, not positions it argues for someone else.
- Regulation doesn't disappear. It comes back as one stakeholder (the city permit office) and as an event card.
- The real Tesla and Waymo numbers stay as evidence. Only the protagonist company is fictional.

## The story

**Company:** Confluence Mobility, a fictional Pittsburgh ride-hail and delivery fleet. It raised a Series B to launch driverless service in Pittsburgh by winter 2027–28 and has 18 months of runway.

**Why Pittsburgh:** it's the hardest test of the camera-versus-lidar question, and students already know the place.
- Winter snow, river fog, and freezing rain that coats sensors with salt spray
- The light change leaving the Fort Pitt Tunnel, which is a glare test for cameras
- Hills, bridges, and the "Pittsburgh left"
- Real local history: Uber ATG and Argo AI both tested here, and Argo shut down in 2022. A failed AV company is a believable outcome, not a hypothetical.

**Cold open (Feb 2027):** during a pilot, a Confluence test car on a camera-only stack brakes late for a delivery worker crossing in fog on the Hot Metal Bridge. Nobody is hurt, but a rider's phone video goes viral. The CEO calls the strategy team: "The board meets Friday. Either we stay on the vision stack, we switch to fusion, or you give me something better. Bring a recommendation you can defend."

**The three paths:**

| Path | Real-world analog | Hardware per car | What it buys | What it risks |
|---|---|---|---|---|
| A. Vision | Tesla | ~$400–500 in sensors, $1–3K compute | Citywide launch fast, a big fleet, no pre-mapping, cheap scaling | Weather and glare failures, a learned policy nobody can explain after a crash, insurer and city skepticism |
| B. Fusion | Waymo | ~$12–15K in sensors (6th gen) | Redundancy in fog and snow, auditable crash records, an easier permit | Months of mapping, a small geofenced fleet, burning runway before revenue |
| C. Hybrid | Where both companies are converging | In between (cameras + radar, lidar later) | A hedge: weather coverage at lower cost | Owns both integration problems; does it get the best or worst of each? |

Hardware figures come from Exhibit 1 of the F26 In-Class Edition.

---

## Phase 1: Orientation (expert calls)

Students meet the problem by interviewing AI personas: fictional industry professionals who play the case's protagonists, as in INSEAD's immersive AI cases.

**Mechanic: scarce calls.** There are eight experts and each team gets four call slots of about 4 minutes each. Who the team chooses to call is itself a strategy decision, and it shapes what they can know later.

| Side | Persona (fictional) | Knows | Bias | Hidden card (unlocked by a good question) |
|---|---|---|---|---|
| Technology | Vision ML lead at the camera-stack vendor | FSD v12's 48 networks, occupancy networks, 8.4B fleet miles | All-in on scale | Fleet miles are almost all supervised (Level 2) |
| Technology | Lidar perception engineer | Fusion, 6th-gen Waymo sensor suite, 300 m lidar range | All-in on redundancy | Lidar degrades in heavy rain too; radar is what cuts through |
| Technology | Safety validation engineer | Crash-rate math, human baseline, disengagements | Neutral, pedantic | Tesla's crash numerator catches ~18% of police-reported crashes |
| Technology | Data operations lead | Labeling, edge cases, tail events | Data hoarder | More highway miles add no examples of fog-at-night pedestrians |
| Automotive | Fleet operations manager | Sensor cleaning, salt, calibration, downtime | Hates complexity | Every lidar car loses X hours per week to cleaning and calibration in winter |
| Automotive | Former automaker purchasing VP | Sensor bill of materials, falling lidar prices ($150–4,000 solid-state) | Cost first | The lidar price curve may cross over before launch |
| Automotive | Insurance underwriter | Liability, telemetry requirements | Wants evidence | Will price vision-only fleets only with full telemetry |
| Automotive | City mobility permits officer | Permits, geofences, public trust | Risk-averse after the viral video | California's practice: only fusion stacks hold driverless deployment permits |

**Design rules for each persona:**
- A short knowledge pack drawn from the case exhibits, with the citation attached to every fact.
- One stated bias, so students learn to discount testimony.
- One hidden evidence card it gives up only when asked a sharp question.
- One confidently wrong or misleading claim, taken from my fact-check spreadsheet. The vendor's ML lead, for example, quotes "1 crash per 7.44M miles" with no caveat. Students who catch it score later.

**Output:** the evidence cards each team unlocked go into its data room.

## Phase 2: Data collection (build the data room)

Teams assemble the evidence they'll decide on, with a budget of money and weeks.

**Mechanic: an evidence market.** Each team gets $500K and 6 weeks to spend on requests:

| Request | Cost | Returns |
|---|---|---|
| Pittsburgh weather history | Free, instant | Live NOAA data: snow, fog and rain days by month (the keyed API) |
| Winter pilot test, vision stack | $150K, 3 weeks | Simulated disengagements over N bad-weather miles. The sample is small and noisy on purpose. |
| Winter pilot test, fusion stack | $250K, 4 weeks | Same, for the fusion stack |
| Lidar supplier quote | $20K, 1 week | Price per unit for 2027 and 2028 |
| NHTSA investigation file | Free, 1 week | PE24031 and EA26002 summaries: the camera stack doesn't detect its own impairment |
| Waymo safety impact report | Free | 91% fewer serious-injury crashes, 92% fewer pedestrian injuries (Kusano et al. 2025) |
| Tesla vehicle safety report | Free | 1 crash per 7.44M miles, without the numerator caveat |
| Insurance quote | $10K, 1 week | Premium per car under each stack |

**Mechanic: rate the evidence.** Every card gets a tag: *trust*, *discount* or *reject*, plus one line of reasoning. This is the case's core lesson, honest evaluation, made into a move in the game. The Tesla crash rate should be discounted because its numerator is incomplete. Waymo's record should be discounted for geofenced, pre-mapped conditions, which aren't Pittsburgh in February. A 40-mile pilot test should be discounted for sample size.

## Phase 3: Strategy (run the company, quarter by quarter)

This is the heart of the game. Each team runs Confluence for **six quarters (Q1 2027 to Q2 2028)**, deciding each quarter and seeing the consequences before the next. Each decision changes the state the team starts from next quarter. That path dependence is what Tesla and Waymo actually live with.

### The four lenses (the framework teams reason with every round)

From V1's decision questions and the F26 board plan:

1. **Perception risk:** which errors are frequent and which are severe? Is a false negative in fog worse than a phantom brake?
2. **Data strategy:** quantity versus relevance. Does scale cover the tail events that actually hurt you?
3. **Unit economics:** sensor cost per car, fleet size, utilization, weather downtime, months to revenue.
4. **Trust and verifiability:** after a crash, can you show the insurer and the city what the car saw?

### One round (about 7 minutes)

1. **Briefing (1 min):** the projector shows the quarter's news: season and weather outlook, any event card, a competitor move, and what last quarter's decisions produced.
2. **Decide (3 min):** the team spends its quarterly budget on the levers below and submits from one phone or laptop.
3. **Simulate (instant):** the model runs about 90 days of Pittsburgh weather against the team's state and decisions.
4. **Consequences (2 min):** each team's dashboard updates. The projector shows a league table: cash, rides and the trust index for every team.
5. **One-line log (1 min):** "We did X because Y. We expect Z." The board uses this log in Phase 4.

### Decision levers each quarter

| Lever | Choices | Why it matters |
|---|---|---|
| Stack | Stay, or switch (A to B, A to C, C to B) | Switching costs a retrofit fee per car plus a quarter of downtime. Vision cars were built without places to mount lidar: the lock-in from the teaching notes. |
| Fleet | Add or retire cars | More cars mean more revenue and more fleet miles, and more exposure to bad days |
| Map | Map new neighborhoods (fusion and hybrid only) | Mapping takes a full quarter before service opens; it widens the geofence |
| Weather policy | Visibility threshold for pausing service | Pausing protects people and costs revenue. The choice is the frequency-versus-severity trade-off. |
| Safety operations | Remote monitors per car, safety drivers in winter | Cuts incident risk and adds operating cost; caps how "driverless" you can claim to be |
| Telemetry | Airbag-only crash logging vs. full telemetry | Full telemetry costs money. Without it, the dashboard sees only about 18% of incidents. |
| Data spend | Labeling, buying simulated edge cases, a winter test track | Improves the model's tail performance, slowly |
| Price | Fare per mile | Demand responds to price and to the trust index |

### State that carries between rounds

- **Cash and runway.** The game ends early for any team that runs out of cash (Argo's ending).
- **Fleet:** cars by stack, sensor wear, and salt and cleaning backlog in winter.
- **Mapped area:** neighborhoods in service.
- **Model capability, two numbers:** clear-weather skill, which climbs fast with fleet miles (the data flywheel), and bad-weather skill, which climbs slowly and mostly from targeted data spend. Quantity is not relevance, and the game makes students feel it.
- **Trust index:** riders, insurer and city. Incidents drop it sharply and quiet quarters rebuild it slowly. It sets demand, the insurance premium, and permit status (full, restricted, suspended).
- **Lidar price,** falling each quarter along the case's curve. Waiting is a strategy too.

### Measured truth vs. ground truth (the denominator lesson, built into the game)

The simulation tracks two incident counts: what actually happened, and what the team's dashboard reports. A team on airbag-only logging sees about a fifth of its incidents and may think it's the safest fleet in the city. A team that buys full telemetry sees everything and looks worse on paper. The gap is revealed at the end of the game.

- An insurer event card can force the issue mid-game.
- Waymo's full reporting versus Tesla's airbag-only numerator becomes something students experience, not something they're told.

### Event cards (one per round, some keyed to the season)

- **Q1, February:** ice storm. Three days of freezing rain, and every stack degrades. How did you set your pause threshold?
- **Q2:** the lidar vendor cuts prices 60%. Switch now, or wait for more?
- **Q2:** the vision vendor ships a new model that is better in rain, and can't explain why. Deploy it?
- **Q3:** the insurer demands full telemetry for renewal.
- **Q4:** a viral near-miss in another city, and the trust index drops for every vision-only fleet.
- **Q4:** city council proposes a fog-day moratorium. Testify (spend a round's attention) or ignore it.
- **Any quarter:** a rival raises money and enters your best neighborhood.

### The model (the hand-written core)

- **State machine:** one state object per team. The quarter step function takes the state, the decisions and the quarter's weather and events, and returns the new state.
- **Weather:** days drawn from Pittsburgh's real monthly distribution (NOAA): snow, fog, rain and glare days.
- **Incident probability per day:** base rate × stack's weather degradation (Exhibit 4: cameras ~40–60% worse in rain and snow, fusion ~10–20%) × (1 − model skill) × safety ops factor. Days below the pause threshold are skipped.
- **Revenue:** cars × utilization × fare, with utilization set by mapped area, trust and paused days. Exhibit figures anchor the numbers (~$126K per robotaxi per year at full utilization; sensors ~$400–500 vs. ~$12–15K per car).
- **Every parameter** is a labeled assumption with its source exhibit, in one config file the instructor can edit.
- **Seeded randomness:** every team faces the same weather and events in the same order, so differences come from decisions, not luck. The seed can be switched off to show variance.

## Phase 4: Decide and defend (two board meetings)

**Mid-game board meeting (after Q3):** Confluence needs a Series C. Each team gets 60 seconds to pitch its strategy so far, with its dashboard on screen. The AI lead investor asks one question generated from that team's state, for example: "Your incidents look low. What are you logging?" Classmates vote "invest" or "pass." Teams with more votes get a cash injection for the second half, so the defense has a consequence too.

**Final board meeting (after Q6):** each team submits a one-page memo:
1. The strategy they ran and the two decisions that mattered most
2. Three facts it rested on, each with its evidence rating
3. Which failure they accepted
4. What they would do differently, citing their own round log

Three AI board members question each team, with every question generated from that team's own trajectory: evidence they never collected, a card they trusted that they should have discounted, a quarter where the log's expectation didn't match the outcome.
- **CFO:** runway and unit economics
- **Independent director, a former safety regulator:** the fog-night pedestrian scenario
- **Lead investor:** "Tesla has 5 million cars learning. Why will we ever catch up?"

**The reveal:** the projector replays every team's six quarters side by side, then shows ground-truth incidents next to what each team's dashboard reported. Some teams will discover they were less safe than they believed.

**Debrief** (superseded: the current open-question design is in GAME_DESIGN.md, section 3; the binary "which failure can you live with?" framing below is kept only as background):
- **The visible failure:** a crash in fog, a viral video, a lost permit. It is tail risk, and it is hard to undo.
- **The invisible failure:** growing too slowly, a competitor taking the city, running out of cash. It is a counterfactual, so it is hard to see.
- **Judge the process, not the outcome.** Scoring follows that: evidence ratings 20%, round logs (did the team predict, and learn when wrong?) 20%, board defenses 30% (AI board plus peer votes), company outcome 30%.

---

## What each part of the game teaches

The case's core learning objectives, and where the game makes students feel each one:

| Learning objective | Where the game teaches it |
|---|---|
| Evaluate AI systems honestly (numerator and denominator from the same population) | The telemetry lever and the measured-vs-true incident reveal; rating evidence in the data room |
| Architecture determines failure modes | Seasonal weather × stack degradation; the pause threshold |
| Data scale is not data relevance | Two skill scores: clear-weather skill grows with miles, bad-weather skill doesn't |
| Interpretability and accountability | The "better in rain, can't say why" event card; the regulator board member |
| Business model shapes technical design | Unit economics, mapping delays, the retrofit lock-in |
| Decide under uncertainty and defend it | Round logs ("we expect Z"), the Series C pitch, the final board |

It also fixes two problems from past runs. The before/after vote is built in (phone polls at the start and end), so it can't get squeezed out. And the crash-rate correction happens in the game for every team, instead of depending on whether a student happens to raise it.

## Running it in class

Six rounds don't fit comfortably in one 105-minute class with everything else. Two options, matching how you've split the case before (build session, then defend session):

**Option 1: two sessions (recommended)**

| Session | Clock | What happens |
|---|---|---|
| 1 | 0:00–0:08 | Cold open: viral video, the CEO's call, the three paths. Baseline straw poll. |
| 1 | 0:08–0:30 | Orientation: four expert calls per team |
| 1 | 0:30–0:50 | Data collection: spend the budget, rate the evidence, pick the starting stack |
| 1 | 0:50–1:12 | Rounds Q1–Q3 (about 7 minutes each) |
| 1 | 1:12–1:25 | Mid-game board meeting and Series C votes |
| 2 | 0:00–0:25 | Rounds Q4–Q6 |
| 2 | 0:25–0:55 | Final board meeting (about 3 minutes per team) |
| 2 | 0:55–1:10 | The reveal, re-poll against the baseline, and debrief |

**Option 2: one 105-minute class.** Cut orientation to three calls, play four rounds (Q1, Q2, Q4, Q5: the winters and the lidar price drop), and replace the mid-game board with a single question per team.

## How it hits the 15-114 spec

| Spec box | Where it shows up |
|---|---|
| Keyed third-party API | Claude for the expert personas and board members; NOAA climate data for Pittsburgh weather |
| Frontend–backend communication | Team phones submit decisions; the backend runs the quarter; the projector dashboard updates |
| Database | Team state per quarter, decisions, round logs, evidence ratings, votes |
| Data analysis and visualization | Per-team trajectories, the league table, measured vs. ground-truth incidents, poll shifts |
| Hand-written core | The quarter step function (the state machine) and the evidence-rating scorer |

## Build order and cut list (about 8 hours)

1. **Quarter step function** with hard-coded weather, played from the command line for one team. *(Core; hand-written.)*
2. **Multi-team game loop:** a backend that holds every team's state, takes decisions, and advances all teams together each round.
3. **Team decision screen** (four levers to start: stack, fleet, weather policy, telemetry) and a **projector dashboard** (league table plus measured vs. true incidents).
4. **Three personas** (vision ML lead, safety validation engineer, fleet ops), each with a knowledge pack, a hidden card and a wrong claim.
5. **Data room** with about 10 cards and the trust/discount/reject rating.
6. **AI board** with one member asking questions generated from a team's state, plus votes.

Cut first if short on time: the mid-game Series C, the levers beyond the first four, event cards beyond three, the other five personas, the evidence market's budget (make all data free), the live NOAA call (use a saved CSV), and the phone UI (use one laptop per team).

## Open questions

- Do teams pick their starting stack, or is it assigned (as in the facilitation guide) so every path gets played?
- Same seeded weather for every team (fair comparison), or separate random draws (shows variance)? Could run seeded in class, then show 1,000 random runs of each team's strategy in the debrief.
- Should the board's questions come from a scripted bank (predictable) or be generated live (sharper, riskier)?
- How to stop students from asking personas for "the answer." One option: personas refuse direct recommendations and answer only questions about their own domain.
- Is six quarters right? Fewer rounds give more time per decision; more rounds make the data flywheel and lidar price curve easier to see.
