# The Fog Line: An AI Strategy Simulation

**A single-player simulation built on my Tesla vs. Waymo case.** A student runs a fictional Pittsburgh robotaxi startup for four quarters. Each quarter they set how cautious the car's pedestrian detector is, decide whether to pay for better sensors or data, and choose what to measure, then live with the consequences.

| Scope | |
|---|---|
| Players | One student on a laptop web browser, 25–30 minutes of play + 10 minutes of pre/post check |
| Build | 48 hours, then testing by friends, TAs and student volunteers |
| Submit | Screenshot of the final screen → Canvas, 1 point |
| Later (v2) | Multiplayer: small groups over Zoom ([parked design](docs/design-notes.md)) |

## v1.0 redesign (Dec 2)

**Why:** my first playtest found the old game confusing. It asked students to price a missed pedestrian against phantom brakes, with no data to reason from. The new core trade-off has a rule, a constraint and numbers:

| | Old | New |
|---|---|---|
| Safety | Student picks a cost ratio (1 miss = N phantom brakes) | **City permit:** a human double-checks at least 95% of *uncertain sightings* of people on fog nights (a recall floor). A sighting that skips the check isn't a crash; about 1 in 250 becomes a reported close call |
| False alarms | "Phantom brakes" annoy riders | Every check goes to a **remote-assist operator** and slows a trip. Checks beyond the team's capacity leave cars waiting; some block a lane (**stalls**, permit: at most 10 a night) |
| Information | Six claims to rate, all at once | Numbers are **held by characters**; ask the right person and they unlock on the decision screen |

**Realistic scale** (fleet of 140 cars, per fog night): about 800 uncertain sightings of real people and about 9,600 look-alikes (steam, signs, shadows). An operator clears about 600 checks a night (one a minute over a 10-hour shift) and a seat costs about $40K a quarter. Cameras alone need about 4,200 checks a night to double-check 95% of sightings of people (7 operators); radar about 2,200; lidar about 1,100. Each check costs about $3 in slower trips; a close call costs about $60K to investigate; pausing a fog night loses about $200 in fares per car. Radar is the best value, lidar the safest but slowest to pay back, and pausing every fog night keeps the most cash but only earns a clear-weather permit.

**The levers each quarter** (each tied to a Prediction Machines stage): flag threshold (Judgment), remote-assist team (Action), fog-night service (Judgment), upgrade: radar, lidar or labeled fog footage (Prediction), and how you measure misses: incident reports or replay review (Outcome).

**Flow:**

Sign-in with a name or a class code → sound and type-or-talk setup → Ingrid's narrated intro (six scenes, auto-advancing, photographic) → warm-up check → **guided practice night** with pop-out coach marks → **investigation**: leads from Ingrid, interviews, a one-card-at-a-time briefing folder with expert feedback, an opening plan → **Q1–Q4** decisions → results each quarter → **city audit reveal** (what you saw vs. the true check rate) → board debrief → post-check → final screen with completion code.

**Characters** (played by Claude; each has facts they share freely and secrets they share only when asked):

| Character | Role | Background | Knows (secrets) |
|---|---|---|---|
| Ingrid Larsen | Board chair, your boss | Norwegian, ex-shipping CFO | What pausing fog nights costs; how the board judges the year |
| Marco Ruiz | Remote-assist operations lead | Mexican, from Monterrey | Checks one operator can clear; operator cost; what a stall does |
| Dana Osei | Head of perception | Ghanaian-British, London | False alarms at 95% for cameras, radar and lidar; when labeled fog data helps; statistic traps |
| Priya Raman | City permit officer | Indian-American | How the audit counts misses; how much incident reports undercount; what pausing in Q4 means |
| Yuki Tanaka | Sensor sales engineer (Hikari) | Japanese, Tokyo | Radar price; lidar price drop in Q2; lidar retrofit downtime; earns commission on lidar |

**Ways to talk:** type; type and listen (ElevenLabs voice per character); or talk, with a live transcript (ElevenLabs speech-to-text). Avatars are generated with OpenAI's image API.

**Ask my mentor:** Sam, an AI coach on every screen. Sam knows the rules and where the student is, explains concepts with their numbers, and says who to ask, but never gives away a character's facts or makes the decision.

**Instructor dashboard** (`/instructor.html`, admin key): runs by Andrew ID, phase and permit outcome, plus every Anthropic and ElevenLabs call with tokens, time and estimated cost, and a CSV download.

> The screen mockups and diagrams further down predate this redesign and will be refreshed.

---

![Cold open](docs/img/01-cold-open.png)

> Screens are mockups with sample data and a fictional student. Diagram sources: `docs/diagrams/*.mmd` · screen sources: `docs/mockups/` · curve figure: `docs/figures/pr_curves.py`

---

## Learning objectives

![Learning objectives](docs/img/learning-objectives.png)

By the end of this exercise, students will be able to:

1. **Translate AI metrics into business impact:** compare two deployment plans that meet the same required recall (the city's 95% floor), translate their false alarms and missed detections into review workload, staffing cost, service disruption and permit risk, recommend one, and say what would change the recommendation.
2. **Strategic framework:** apply the Prediction Machines framework (data, prediction, judgment, action, outcome) to separate what the model predicts from the judgment the company must own.
3. **Move the curve or move along it:** decide when to pay to improve the model (sensors, rare-case data) rather than retune the threshold, using cost, accuracy, explainability and scalability trade-offs between camera-only and sensor fusion.
4. **Honest evaluation and monitoring:** evaluate a reported safety metric by checking what its numerator and denominator count, and design monitoring that would catch performance drift when conditions change.
5. **Recommend and defend:** make and defend an AI deployment recommendation to non-technical executives, citing evidence, naming who bears the cost of each error type, and the result that would change the decision.

![Course fit](docs/img/course-fit.png)

---

## How we assess learning

![Objectives, assessment and methods](docs/img/alignment.png)

![Assessment flow](docs/diagrams/assessment-flow.png)

| Measure | What it tells us |
|---|---|
| Pre/post check (5 transfer items + 1 written) | Did the concept transfer outside cars? Learning gain per objective |
| In-game measures G1–G5 | Did the student use the concept while deciding? (auto-scored from logs) |
| Debrief rubric (evidence · trade-off · change my mind) | Can they defend a recommendation? (Claude-scored, instructor spot check) |

Full items, answer keys, scoring rules, rubric and the alignment audit: **[docs/assessment.md](docs/assessment.md)**. The Canvas grade stays 1 point for completion; these measures are learning evidence and test data.

---

## 1. Why this isn't random clicking

| Ingredient | From class | In the game |
|---|---|---|
| **Strategic framework** | Prediction Machines: data → prediction → judgment → action → outcome (70-445, Session 21) | Every decision is labeled with its stage; each "we expect…" log names the stage it targets |
| **Core concept** | Classifier threshold and the confusion matrix (90-803 Session 08; 45-851 classification; 45-887 imbalanced classes) | The car's pedestrian detector is a classifier; students set its threshold and read its confusion matrix every quarter |
| **Metric trade-off** | Precision vs. recall | Phantom brakes (false positives: frequent, annoying, cost riders) vs. missed pedestrians (false negatives: rare, severe) |
| **Honest evaluation** | Numerator and denominator from the same population (the case's crash-rate exhibit) | Airbag-only logging shows about 1 in 5 misses; the reveal shows the rest |

![The framework mapped to the game](docs/diagrams/framework.png)

![Precision-recall curves: threshold vs. investment](docs/img/pr-curves.png)

---

## 2. The game at a glance

![Solo at a glance](docs/diagrams/solo-at-a-glance.png)

![Event cards by quarter](docs/diagrams/event-timeline.png)

---|---|---|
| Gridiron Rides | Vision | High threshold to avoid phantom brakes, airbag-only logging |
| Steelhead AV | Fusion | Balanced threshold, full telemetry, expensive |
| Incline Mobility | Hybrid | Buys fog data, adds lidar after the price drop |

---

## 3. Screens

![Student journey](docs/img/journey-student.png)

![AI board debrief and final screen](docs/img/journey-solo-end.png)

---

## 4. Decisions → consequences

![Decisions and consequences](docs/diagrams/decisions-consequences.png)

---

## 5. Debrief: questions that start a conversation

![Debrief flow](docs/diagrams/debrief-flow.png)

![Debrief question types](docs/img/debrief-questions.png)

Plus a **judgment** question for every student: "Your fog threshold treated 1 missed pedestrian as worth N phantom brakes. Explain that number to a city council member, then to a rider who was thrown forward by a phantom brake."

---

## 6. Instructor view

![Where the class set its fog threshold](docs/img/11-class-summary.png)

---

## 7. Under the hood

![User flow](docs/diagrams/solo-user-flow.png)

![Data flow](docs/diagrams/data-flow.png)

![Step function](docs/diagrams/step-function.png)

![Game states](docs/diagrams/solo-game-states.png)

![Data model](docs/diagrams/data-model.png)

---

## 8. Borrowed from published simulations

| Source | What we borrow |
|---|---|
| [Harvard Business Impact simulations](https://hbsp.harvard.edu/simulations/) | Quick-play single-player format (e.g. *Cyber Attack!*, 30 min); "the educational power is in the debrief" |
| [iDecision Games](https://idecisiongames.com/promo-education) | Results on the instructor dashboard within seconds; students benchmark against peers; debrief by plotting class results on a frontier; any device, browser only |

---

## 9. 48-hour build plan

![48-hour build plan](docs/diagrams/build-48h.png)

| Must have (testers need it) | Cut or stub if short on time |
|---|---|
| Detector curves + quarter step function | Live NOAA weather (use a fixed season table) |
| Pre/post check + in-game measures G1–G5 | Instructor learning-gain chart (export a CSV) |
| Decision and results screens with the confusion matrix | AI expert calls (use 2 scripted briefing cards) |
| Airbag-only vs. full telemetry and the reveal | Class frontier on the results screen (show after 5+ testers) |
| AI debrief (2 questions) + final screen + completion code | Instructor view (export a CSV instead) |

**Test plan:** 3 internal runs, then volunteers (friends, TAs, students). Success = positive pre/post gain on every objective, median play time under 30 minutes, and every in-game measure firing at least once. Each tester also answers 3 questions at the end: which decision felt most real, where they were confused, and whether the reveal surprised them.

| 15-114 spec box | Where |
|---|---|
| Keyed API | Claude (debrief, expert calls) |
| Frontend ↔ backend | Browser ↔ game server |
| Database | Runs, decisions, logs, debrief answers |
| Data viz | Confusion matrix, precision-recall curves, class frontier |
| Hand-written core | **v1.1:** a feature Ben writes by hand after v1.0 works. v1.0 (including the detector model and quarter step function) is AI-built so progress never waits. |

**Privacy:** student names never go to Claude; the debrief sees only the run.
