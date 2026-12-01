# Platform: one system, many case assignments

**One shared shell hosts every assignment.** The Fog Line ([GAME_DESIGN.md](GAME_DESIGN.md)) is first. Hidden Wallets, the clustering V2 assignment ([segments/SPEC.md](segments/SPEC.md)), is second. Students get the same six phases each time, and each new assignment adds one manifest file and one plug-in.

![One shell, two assignments](platform/img/shell.png)

> Screens are mockups with sample data. Sources: `platform/mockups/*.html` · diagrams: `platform/diagrams/*.mmd`

---

## 1. What students and instructors see

| Student home | Instructor console |
|---|---|
| ![Student home](platform/img/student-home.png) | ![Instructor console](platform/img/instructor-console.png) |

---

## 2. Components

![Component diagram](platform/diagrams/components.png)

Grey boxes are core services, written once. Amber boxes are the rounds engine and the per-assignment plug-ins. The red store holds answer keys, which only the server reads.

---

## 3. A run, phase by phase

![Run states](platform/diagrams/run-states.png)

---

## 4. The rounds engine and its plug-ins

![Rounds engine](platform/diagrams/round-engine.png)

| | `step(state, decision, event, seed)` | `score(run)` |
|---|---|---|
| **The Fog Line** | One quarter: 8 levers, NOAA weather, incidents (true and logged) | Cash, rank, incidents seen vs true |
| **Hidden Wallets** | One campaign: `segments.csv` + $400K split over offers and channels → response, lift (if holdout ≥ 5%), complaints | ARI, segment recall, cluster tags (Boring / Interesting / Insightful / Artifact / Mixed), money left on the table |

Both return `measured` (shown now) and `truth` (stored and hidden until the reveal).

---

## 5. Assignment manifest

![Manifest to services](platform/diagrams/manifest-plug.png)

```yaml
# assignments/hidden-wallets/manifest.yaml  (example)
slug: hidden-wallets
title: Hidden Wallets
courses: [45-851, 90-803, 45-885]
time_estimate: {platform_min: 45, offline_hours: [6, 10]}
learning_objectives:              # "By the end of this exercise, students will be able to:" (segments/DESIGN.md)
  - {id: LO1, text: "Specify the business goal and profit drivers a segmentation must serve, and justify which variables stay out of the model", practiced: [expert_calls, offers], assessed: [fair_lending_card, attrition_kept_out, memo]}
  - {id: LO2, text: "Merge three sources with different grains, keys, units and schemas into one customer-level table, and document each fix", practiced: [issues_log, merge], assessed: [traps_caught, badges, notebook]}
  - {id: LO3, text: "Construct behavior features and justify each by the segment it could reveal", practiced: [features, segment_cards], assessed: [segment_card_metrics, rubric]}
  - {id: LO4, text: "Compare k-means with at least one other clustering method and explain which cluster shapes each finds or misses", practiced: [method, ai_board], assessed: [hdbscan_segments_found, rubric]}
  - {id: LO5, text: "Evaluate each cluster on stability, silhouette and business use, and distinguish spend tiers from new behavioral segments", practiced: [segment_cards, holdout, ai_board], assessed: [cluster_tags, debrief_q1]}
  - {id: LO6, text: "Make and defend a targeting plan: match segments to offers and channels, predict response, and test it with a holdout", practiced: [offers, holdout, round_log, ai_board], assessed: [net_vs_bots, expect_log, debrief_q2, memo]}
cold_open: content/cold_open.md
personas:
  required: [renata_coyle]                       # Head of Marketing, always first
  pick: {count: 3, from: [marcus_oyelaran, ines_halvorsen, dev_raman, tess_albrecht]}
  packs: personas/                               # knowledge, bias, hidden card, wrong claim
data_room:
  per_variant: true                              # seeds A–F
  items: [kestrel_accounts_2026.csv, parallax/, kestrel_c360_snapshots.csv, codebook.pdf]
  actions: [issue_log]                           # fix / keep / drop + one line
  offline: {upload: segments.csv, columns: [acct_id, seg_id]}
rounds:
  labels: [Q1 2027, Q2 2027, Q3 2027]
  plugin: hidden_wallets.simulator:step          # Fog Line: fogline.quarter:step
  scorer: hidden_wallets.scorer:score
  decision_schema: schemas/allocation.json       # $400K, 12 offers × 4 channels, holdout
  bots: [tier_bot, heuristic_bot, spray_bot]
  event_cards: events.yaml
debrief:
  board: [renata_coyle, marcus_oyelaran, cfo]
  facts_from: scorer                             # the AI phrases questions, code decides tags
  written_answers: 2
  fallback: question_bank.yaml                   # used if the AI budget runs out
completion: {canvas_points: 1, show: [net_vs_bots, segment_match_score, badges]}
llm_budget: {tokens_in: 250000, tokens_out: 15000}
```

---

## 6. Data model

![Data model](platform/diagrams/data-model.png)

---

## 7. Privacy and cost

| | Rule |
|---|---|
| **Identity** | Canvas name and email stay in the auth table. Everything else uses a random student id. Claude never receives a name, email or Andrew ID |
| **Chat text** | Before a message goes to Claude, the server replaces any roster name or email in it |
| **Answer keys** | Server only (`segments/instructor/`, git-excluded). Never sent to the browser, and never in a prompt before the run ends. The debrief prompt gets scorer tags and facts, not the key |
| **Uploads** | `segments.csv` accepts only `acct_id, seg_id`. Other columns are rejected |
| **Retention** | Chat logs deleted after the term. Aggregates kept for the class summary |
| **Model + price** | `claude-opus-5-5`: $4 / $20 per M tokens in / out; cached input $0.20 (Nov 2026 list prices). Choosing a cheaper model for personas is a decision for Ben |
| **Per-run budget** | 250K in / 15K out tokens per run, tracked in `LLM_USAGE`. Expected ≈ $0.45 per run, capped near $0.65. At the cap, calls end in character and the debrief uses the scripted question bank |
| **Caching** | Each persona's knowledge pack and the board's rubric form a fixed, cached prompt prefix. Only the run facts and the student's question change |
| **Class summary** | One batched call after the deadline (half price). With 100 students the class costs ≈ $45 |

---

## 8. Build order

![Build order](platform/img/build-order.png)

**Cut first if short on time:** Canvas LTI (use a Canvas link + screenshot), small-group mode, AI takeaway themes in the class summary, the Data Visualization pre-merged variant.
