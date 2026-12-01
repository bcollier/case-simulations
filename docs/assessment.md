# The Fog Line: Assessment Plan

How we know students learned, not just played. Three measures per student, all logged by the app:

| Measure | When | Time | Scored by | Counts toward |
|---|---|---|---|---|
| **Pre-check** (Q1–Q5) | Before the cold open | 4 min | Auto | Baseline only |
| **In-game measures** (5) | During play | 0 (embedded) | Auto | Learning evidence; final screen |
| **Debrief rubric** | After Q4 | 6 min | Claude + instructor spot check (1 in 10) | Learning evidence; final screen |
| **Post-check** (Q1–Q6) | After the debrief | 6 min | Auto + rubric for Q6 | Learning gain |

The Canvas grade stays at **1 participation point for completion**. The measures above are for learning evidence and for testing the game, not for the grade.

**Learning gain** per objective = post − pre on that objective's items. For the volunteer test, report the mean normalized gain (post − pre) / (max − pre) per objective. An objective with no gain means the game, not the student, needs fixing.

---

## Pre/post check (3 near-transfer items about autonomous vehicles, 2 far-transfer items from other business functions)

The pre-check and post-check use parallel forms. Form A is shown; Form B changes the numbers and the scenario (e.g. a bus-lane camera instead of a school-zone detector, loan default instead of card fraud).

| # | Objective | Transfer | Item (Form A) | Answer key |
|---|---|---|---|---|
| Q1 | 1 | Near | In one week a robotaxi's school-zone detector triggered 100 hard brakes: 40 were for real children, 60 were for shadows, bags or signs. It also failed to brake for 10 children (a safety driver took over). What are its precision and recall? | Precision 40/100 = 0.40; recall 40/50 = 0.80 |
| Q2 | 1 | Far | Missing a fraudulent charge costs a bank 50× more than wrongly blocking a card. Compared with the default 0.5 threshold, should the bank raise or lower the fraud model's threshold, and what happens to precision? | Lower it; recall rises, precision falls |
| Q3 | 2 | Near | A car's "camera degraded" warning. Sort into data / prediction / judgment / action: (a) "visibility score 0.31: cameras probably impaired by glare"; (b) "we warn the driver whenever the score is below 0.40"; (c) "add a heated, glare-shielded camera housing"; (d) "the car slows down and chimes" | a prediction, b judgment, c data, d action |
| Q4 | 3 | Near | A sidewalk delivery robot must catch at least 95% of pedestrians at night. At that recall its precision is 0.20, so robots stop constantly for nothing. Retune the threshold or buy a better perception model: which helps, and why? | A better model (raise the curve); retuning only trades recall for precision along the same curve |
| Q5 | 4 | Far | A chatbot vendor reports "complaints fell 80%" after a redesign that also moved the feedback button into a hidden menu. What is wrong with the metric, and what would you measure instead? | The numerator changed (fewer people can complain), so before and after come from different populations; measure a fixed sample, e.g. escalations to humans per 1,000 chats or a random-sample survey |
| Q6 | 5 | Near | *(Post only)* A city asks whether to let delivery robots on sidewalks at night. In 3–4 sentences, recommend yes, no or yes-with-conditions, citing evidence, naming who bears each kind of error, and stating what result would change your mind. | Scored with the rubric below |

**Why the mix:** near-transfer items check that students can use the idea in a new autonomous-vehicle situation; far-transfer items check that it travels to other business functions (70-445 asks for AI "across major business functions").

---|---|---|---|
| Q1 | 1 | A card-fraud model flags 100 transactions: 40 are fraud, 60 are not. It misses 10 other frauds. What are its precision and recall? | Precision 40/100 = 0.40; recall 40/50 = 0.80 |
| Q2 | 1 | Missing a fraud costs the bank 50× more than wrongly blocking a card. Compared with the default 0.5 threshold, should the bank raise or lower the threshold, and what happens to precision? | Lower it; recall rises, precision falls |
| Q3 | 2 | A hospital triage AI. Sort into data / prediction / judgment / action: (a) "82% chance this patient deteriorates tonight"; (b) "we transfer anyone above 70%"; (c) "add continuous heart-rate monitoring"; (d) "move the patient to the ICU" | a prediction, b judgment, c data, d action |
| Q4 | 3 | Your model needs recall of at least 0.95. At that recall its precision is 0.20, and the team is overwhelmed by false alarms. Retuning the threshold or a better model: which helps, and why? | A better model (raise the curve); retuning only trades recall for precision along the same curve |
| Q5 | 4 | A chatbot vendor reports "complaints fell 80%" after a redesign that also moved the feedback button into a hidden menu. What is wrong with the metric, and what would you measure instead? | The numerator changed (fewer people can complain), so before and after come from different populations; measure a fixed sample, e.g. escalations to humans per 1,000 chats or a random-sample survey |
| Q6 | 5 | *(Post only)* A city asks whether to let delivery robots on sidewalks at night. In 3–4 sentences, recommend yes, no or yes-with-conditions, citing evidence, naming who bears each kind of error, and stating what result would change your mind. | Scored with the rubric below |

---

## In-game measures (embedded, auto-scored)

| # | Objective | Measure | Scoring rule | Shown on final screen as |
|---|---|---|---|---|
| G1 | 1 | **Threshold consistency** | Before Q1 the student states "1 missed pedestrian = __ phantom brakes." Each quarter, compare the fog threshold's implied ratio with the stated ratio. Within a factor of 2, or a change explained in that quarter's log = consistent. | Shown (3–4 of 4 quarters), Partly (2), Not yet (0–1) |
| G2 | 1 | **Condition awareness** | The fog threshold differs from the clear threshold by a meaningful margin in at least 3 of 4 quarters (the curves differ, so one threshold for both is a red flag) | Same scale |
| G3 | 2 | **Stage tags** | % of "we expect…" logs tagged with the stage their decision actually changed (e.g. a threshold change tagged Judgment) | ≥ 75% Shown, 50–74% Partly |
| G4 | 3 | **Investment fit** | Credit for raising the fog curve in a quarter after fog misses or phantom brakes dominated, and for not paying when retuning would have reached the same point | ≥ 3 of 4 quarters Shown |
| G5 | 4 | **Evidence ratings** | 6 cards rated trust / discount / reject against the key (e.g. Tesla's 1 crash per 7.44M miles = discount: airbag-only numerator; Waymo's 92% fewer pedestrian injuries = discount: geofenced conditions) | ≥ 5 correct Shown, 3–4 Partly |

---

## Debrief rubric (applied to each written answer and to post-check Q6)

| Criterion | 2: Strong | 1: Developing | 0: Missing |
|---|---|---|---|
| **Evidence** | Cites specific numbers from their own run or the case, and says how trustworthy they are | Cites evidence without judging its quality | No evidence, or opinion only |
| **Trade-off** | Names both error types, who bears each (rider, pedestrian, city, company), and the cost ratio they chose | Names the trade-off in general terms | One-sided |
| **Change my mind** | States a specific result or threshold that would reverse the decision | Vague ("if things change") | None |

Score 0–6 per answer. Claude scores with this rubric and quotes the sentence behind each score. The instructor checks 1 in 10 answers, and every answer scored 0–1.

---

## Alignment audit: every mechanic serves an objective

| Game element | Objective(s) | Assessed by |
|---|---|---|
| Stated cost ratio (before Q1) | 1 | G1 |
| Clear and fog thresholds | 1, 2 | G1, G2, G3 |
| Confusion matrix + implied ratio | 1 | (formative) |
| Investment choice | 3 | G4 |
| Telemetry choice + reveal | 4 | G5, debrief |
| Evidence cards | 4 | G5 |
| "We expect…" stage tags | 2, 5 | G3, debrief |
| Event cards (lidar price, unexplainable model, insurer) | 3, 4, 5 | G4, debrief |
| AI debrief | 5 (+1–4) | Rubric |
| Reference companies (bots) | context only | — (cut first if short on time) |
| Cold-open video | motivation only | — |
| Fleet size, fare, mapping | **removed**: no objective needed them | — |
