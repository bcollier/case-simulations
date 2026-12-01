# Hidden Wallets

> **Decisions (Dec 1, 2026):** name **Hidden Wallets**. Serves **45-851 Data Mining and 90-803 ML Foundations** (primary) and **45-887 ML for Business Applications** (secondary). **Design only for now**; build after The Fog Line ships. **Lesson on methods:** after a clean merge, k-means also finds Gig Drivers, Campus Starters and Caregivers, so the debrief teaches that *the merge and the features matter more than the algorithm*; HDBSCAN is still needed for Snowbirds and Bonus Hunters.

**Clustering V2, built on the Kestrel Bank case.** A student joins a fictional Pittsburgh card issuer, learns segmentation from its Head of Marketing, merges three messy client files, finds the segments the usual approach misses, and spends a marketing budget on them over three campaign rounds.

**Solo, take-home, in a laptop web browser.** Same steps and look as The Fog Line. The analysis happens offline in a notebook.

![Cold open](docs/img/01-cold-open.png)

> Screens are mockups with sample data and a fictional student. Diagram sources: `docs/diagrams/*.mmd` · screen sources: `docs/mockups/` · full written spec: [SPEC.md](SPEC.md)

---

## Same product as The Fog Line

| | **The Fog Line** | **Hidden Wallets** |
|---|---|---|
| Cold open | Robotaxi near-miss in fog | Best-ever campaign response (31%) that lost money |
| Orientation | 4 of 8 expert calls | Renata Coyle (required) + 3 of 4 experts |
| Data room | Rate evidence: trust · discount · reject | 3 client files, issues log: fix · keep · drop |
| Offline work | none | Notebook, 6–10 h |
| Rounds | 6 quarters, 8 levers | 3 campaign rounds: upload segments, split $400K |
| Hidden truth | Airbag-only telemetry | No holdout: response, not lift |
| Rivals | 3 robotaxi bots | Tier Bot · Heuristic Bot · Spray Bot |
| Ending | AI board, 2 answers, final screen → Canvas | Same, plus segment match score and discovery badges |

---

## Learning objectives

![Six learning objectives](docs/img/learning-objectives.png)

![Learning objectives mapped to decisions](docs/img/lo-matrix.png)

---

## 1. Assignment at a glance

![At a glance](docs/diagrams/at-a-glance.png)

**How it runs in the course**

![Assignment timeline](docs/diagrams/assignment-timeline.png)

| Rival analyst bot | Segments by | Spends on |
|---|---|---|
| Tier Bot | Spend + count, k-means k=3 | Bonus to Premium, retention to Low |
| Heuristic Bot | "High-income mothers" and other demographic rules | Family and upgrade offers (hits the fair-lending hold) |
| Spray Bot | Nothing | The same offer to everyone |

---

## 2. Student journey (screens)

![Student journey: orientation, data room, pitch, consequences](docs/img/journey-student.png)

![AI board debrief and final screen](docs/img/journey-solo-end.png)

---

## 3. User flow

![User flow](docs/diagrams/user-flow.png)

---

## 4. Data flow

![Data flow](docs/diagrams/data-flow.png)

---

## 5. The core: one round in, one round out

![Round step](docs/diagrams/round-step.png)

---

## 6. Decisions → consequences

![Decisions and consequences](docs/diagrams/decisions-consequences.png)

---

## 7. Event cards by round

![Event cards](docs/diagrams/event-timeline.png)

---

## 8. Segment layers: boring vs. hidden

![Segment layers](docs/diagrams/segment-layers.png)

---

## 9. Instructor view (for the next-class debrief)

![How the class segmented Kestrel](docs/img/11-class-summary.png)

---

## 10. Instructor only: the answer key

Never shown to students or sent to the browser. `segments/instructor/` is git-excluded through `.git/info/exclude`, which is local to this clone: add it to `.gitignore` before anyone else clones the repo.

![Four layers hiding in one portfolio](docs/img/answer-key-layers.png)

| Segment | Layer | Share | Tell-tale signal | Wins with | Offer | Year-1 net |
|---|---|---|---|---|---|---|
| Road Warriors | L1 | 7% | Airline + lodging + travel ≥ 30%, foreign spend | k-means (median monthly shares) | Summit Voyager | ~$370 |
| Solo Business Owners | L1 | 5% | business_services ≥ 20%, weekday daytime, entity flag | k-means | Kestrel Business card | ~$580 |
| Gig Drivers | L1 | 5% | Fuel ≥ 25%, many small tickets, weekly deposits | GMM or k-means | Fuel & Flex | ~$300 |
| Campus Starters | L1 | 6% | Age 18–24, education spikes Aug/Jan, mostly missing in C | GMM or k-means | Campus-to-Career | ~$100 now |
| Snowbirds | L1 | 2% | FL/AZ spend Dec–Mar only, Social Security deposits | HDBSCAN | Summit Voyager (winter) | ~$140 |
| Household Anchors | L1 | 18% | Grocery + wholesale + fuel ≥ 40%, dependents | k-means | Family Table | ~$300 |
| City Socials | L1 | 10% | Dining + entertainment + rideshare ≥ 45% | k-means | Dine & Go | ~$230 |
| New Parent | L2 | 3.5% | baby_kids ×8, household +1 | GMM on deltas | Family Table | +$3K spend/yr |
| New Homeowner | L2 | 4% | home ×6–10 for 3 months, mortgage N→Y | HDBSCAN on deltas | Nest 0% APR | +$15K spend |
| Fading Wallet | L2 | 6% | Grocery, fuel, bills decay to ×0.2 from Jul–Oct | Trend features | Stay With Us | saves ~$400 |
| Sandwich Caregivers | L2 | 4% | Health ×2.5, steady spend in a nearby 2nd state | Ward sub-branch (k-means close behind) | Care Circle | +$4K/yr |
| **Bonus Hunters** | L3 | 1.5% | ~70% round-amount purchases, tenure ≤ 14 mo, early spend | HDBSCAN | Exclude from bonuses | **−$650** |

Year-1 net is the mean true profit per customer from the generator (variant A, `instructor/answer_key.csv`); details in [generator/VALIDATION.md](generator/VALIDATION.md). HDBSCAN finds Snowbirds and Bonus Hunters without being told which features matter (k-means on the full feature set misses both). After a clean merge, k-means also finds Gig Drivers, Campus Starters and most Caregivers, so the debrief must not claim that only GMM or Ward finds them.

Every student gets one of 6 seeded variants (A–F): same layers, shares ±10%, different IDs and noise. Code, not the AI, tags each student cluster: Boring · Interesting · Insightful · Artifact · Mixed (rules in [SPEC.md §8](SPEC.md)).

---

## 11. Open decisions for Ben

| Question | Default |
|---|---|
| Title | Hidden Wallets |
| Data Visualization variant | Pre-merged file (A+B aggregated), no cleaning |
| Rounds required for the grade? | Required for the 1-point completion; notebook + memo carry the 30 points |
| Variants per section | 6 seeds |
| Learning objectives | The 6 above; PLATFORM.md manifest copies them |

**Privacy:** student names never go to Claude; the board sees only the run and the code-computed tags. **Cut first if short on time:** event cards 2–3, the Heuristic Bot, discovery badges, instructor summary.
