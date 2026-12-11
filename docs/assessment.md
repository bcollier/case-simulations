# The Fog Line: Assessment Plan

How we know students learned, not just played. Three measures per student, all logged by the app:

| Measure | When | Time | Scored by | Counts toward |
|---|---|---|---|---|
| **Pre-check** (Q1–Q5, Q7) | After the animated intro, before the practice night | 5 min | Auto | Baseline only |
| **In-game measures** (G1–G4) | During play | 0 (embedded) | Auto | Learning evidence; final screen |
| **Debrief rubric** | After Q4 | 8 min | Claude + instructor spot check (1 in 10) | Learning evidence; final screen |
| **Post-check** (Q1–Q7) | After the debrief | 7 min | Auto + rubric for Q6 | Learning gain |

The Canvas grade stays at **1 participation point for completion**. The measures above are for learning evidence and for testing the game, not for the grade.

**Learning gain** per objective = post − pre on that objective's items. For the volunteer test, report the mean normalized gain (post − pre) / (max − pre) per objective. An objective with no gain means the game, not the student, needs fixing.

---

## Pre/post check (3 near-transfer items about autonomous vehicles, 2 far-transfer items from other business functions)

The pre-check and post-check use parallel forms, **counterbalanced**: each new run is assigned A then B or B then A at random (stored on the run as `forms`), so a difference in form difficulty can't pass for learning. Runs started before December 2026 used A then B. Form A is shown; Form B changes the numbers and the scenario (e.g. a bus-lane camera instead of a school-zone detector). Q2 in both forms is now a capacity-versus-recall item, matching the redesigned game: Form A is a fraud review team that can check 200 of 500 daily flags; Form B is a sepsis alert that must catch 90% while nurses can check 40 of 90 alerts (answer: raising the threshold lowers recall, possibly below 90%).

| # | Objective | Transfer | Item (Form A) | Answer key |
|---|---|---|---|---|
| Q1 | 1 | Near | In one week a robotaxi's school-zone detector triggered 100 hard brakes: 40 were for real children, 60 were for shadows, bags or signs. It also failed to brake for 10 children (a safety driver took over). What are its precision and recall? | Precision 40/100 = 0.40; recall 40/50 = 0.80 |
| Q2 | 1 | Far | A bank's fraud team can review 200 flagged charges a day. Its model flags 500 a day at the current threshold. Leaving the model as it is, what is the most direct fix? | Raise the threshold; recall falls (the same capacity-versus-recall trade-off as the game) |
| Q3 | 2 | Near | A car's "camera degraded" warning. Sort into data / prediction / judgment / action: (a) "visibility score 0.31: cameras probably impaired by glare"; (b) "we warn the driver whenever the score is below 0.40"; (c) "add a heated, glare-shielded camera housing"; (d) "the car slows down and chimes" | a prediction, b judgment, c data, d action |
| Q4 | 3 | Near | A sidewalk delivery robot must catch at least 95% of pedestrians at night. At that recall its precision is 0.20, so robots stop constantly for nothing. Retune the threshold or buy a better perception model: which helps, and why? | A better model (raise the curve); retuning only trades recall for precision along the same curve |
| Q5 | 4 | Far | A chatbot vendor reports "complaints fell 80%" after a redesign that also moved the feedback button into a hidden menu. What is wrong with the metric, and what would you measure instead? | The numerator changed (fewer people can complain), so before and after come from different populations; measure a fixed sample, e.g. escalations to humans per 1,000 chats or a random-sample survey |
| Q7 | 1 | Far | Two fraud models each catch 95% of confirmed fraud. Model X sends 500 cases a day to review; Model Y sends 200 and costs $900 more a day. The team can handle 200 a day, and each avoidable review costs $4. Which would you deploy, and what is the modeled saving? | Model Y: 300 avoidable reviews × $4 = $1,200, minus $900 = **$300 a day**, and it fits capacity (Model X overflows the team). Form B: content moderation, 1,000 vs. 400 posts, $1,200 more, $3 a review → $600 a day |
| Q6 | 5 | Near | *(Post only, whichever form comes second)* A city asks whether to let delivery robots on sidewalks at night. In 3–4 sentences, recommend yes, no or yes-with-conditions, citing evidence, naming who bears each kind of error, and stating what result would change your mind. | Unscored reflection. The game measures objective 5 in the board debrief. |

**Why the mix:** near-transfer items check that students can use the idea in a new autonomous-vehicle situation; far-transfer items check that it travels to other business functions (70-445 asks for AI "across major business functions").

---

## In-game measures (embedded, auto-scored)

From `fogline/scoring.py`. Statuses: Shown, Partly, Not yet.

| # | Objective | Measure | Scoring rule | Shown on final screen as |
|---|---|---|---|---|
| G1 | 1 | **Threshold** | In quarters run on fog nights, the true catch rate met 95% (as displayed, to 0.1%) without flagging far more than needed (recall below 98.5%), **and** stalls stayed within the permit's 10 a night | Shown (≥ 75% of those quarters), Partly (≥ 50%), Not yet |
| G2 | 2 | **Stages** | Each quarter the student names their main move and the Prediction Machines stage it changes. Correct: threshold or fog service = Judgment, team = Action, upgrade = Prediction or Data, measurement = Outcome or Data | Same scale, over 4 quarters |
| G3 | 3 | **Move the curve** | Tested only in quarters run on fog nights where the team the student walked in with could not clear the checks at the permit threshold. A hit means both rules were still met that quarter (by staffing up, or by an upgrade already in effect). Paused quarters are not tested, and buying an upgrade earns nothing until a later quarter runs on it and meets the permit (reported as `upgraded`) | Same scale; **No evidence** if never tested |
| G4 | 4 | **Evaluation** | Initial briefing-folder ratings match the key on at least 3 of 4 cards, **and** replay review used in at least 2 quarters with fog service | Shown (both), Partly (one), Not yet |
| LO5 | 5 | **Debrief rubric** | Average rubric score across the student's debrief answers | Shown (≥ 4 of 6), Partly (≥ 2), Not yet |

---

## Debrief rubric

| Criterion | 2: Strong | 1: Developing | 0: Missing |
|---|---|---|---|
| **Evidence** | Cites specific numbers from their own run or the case, and says how trustworthy they are | Cites evidence without judging its quality | No evidence, or opinion only |
| **Trade-off** | Names both error types (unflagged hazards, false alarms that become stalls), who bears each (rider, pedestrian, city, operators, company), and the threshold or lever they chose and why | Names the trade-off in general terms | One-sided |
| **Change my mind** | States a specific result or threshold that would reverse the decision | Vague ("if things change") | None |

**Common questions.** Every student gets the same two questions, word for word, so answers can be compared across a class: (1) after the board's summary, a **same-recall comparison**: pick one plan other than yours from the table beside the audit and give the difference in checks per fog night, quarterly dollars and permit risk, which you'd run, and what would change your mind; (5) last, a **monitoring design**: what gets sampled, the denominator, who labels misses, the number that triggers action, plus a trace of one Q4 sighting through data, prediction, judgment, action and outcome. Between them the board asks one question picked for the run, and it pushes back once on the first two. The board sees the same quarter-by-quarter capacity, load and cost figures and the same comparison table as the student.

Score 0–6 per answer. Claude scores with this rubric and quotes the sentence behind each score. The instructor checks 1 in 10 answers, and every answer scored 0–1.

---

## Alignment audit: every mechanic serves an objective

| Game element | Objective(s) | Assessed by |
|---|---|---|
| Practice night (threshold, team, better sensor) | 1, 3 | Formative |
| Flag threshold + recall/precision forecast | 1 | G1 |
| Confusion matrix each quarter | 1 | Formative |
| Main move + stage tag + note to the board | 2, 5 | G2, debrief |
| Remote-assist team, upgrades, pausing fog nights | 3 | G3, debrief |
| Measurement choice (incident reports vs. replay review) + city audit reveal | 4 | G4, debrief |
| Briefing folder (5 claims, one at a time, with feedback) | 4 | G4 |
| Character interviews and leads | 1, 3, 4 | Notebook count on the final screen and in the CSV (formative) |
| Ask my mentor | all | Formative only |
| Board debrief | 5 (+1–4) | Rubric |
| Animated intro | motivation only | — |
