# Hidden Wallets: dataset and assignment spec (Clustering V2)

**One line:** a solo, take-home clustering assignment in the same system as The Fog Line. The student joins a fictional Pittsburgh card issuer, learns segmentation from its Head of Marketing, merges three messy data files, finds the segments the usual approach misses, and spends a marketing budget on them over three campaign rounds. A simulator scores each round against the true hidden segments, so better clustering produces better results.

| | |
|---|---|
| Working title | **Hidden Wallets** (alternative: *Many Sauces*, after the spaghetti-sauce story) |
| Courses | 45-851 Data Mining, 90-803 ML Foundations, 45-885 Data Visualization (a lighter variant) |
| Mode | Solo only. Analysis happens offline in a notebook; the platform hosts calls, data room, rounds and the debrief |
| Data | About 12,000 synthetic customers (12,240 accounts), 3 sources, 12 months (Jan–Dec 2026) |
| Grading | Final screen with completion code → Canvas, 1 point (same as The Fog Line). The notebook and memo are graded on the adopted 30-point rubric (§9) |
| Status | Spec only. Generator, platform screens and diagrams are built elsewhere |

---

## 1. Same skeleton as The Fog Line

| Fog Line phase | Hidden Wallets phase | Time |
|---|---|---|
| Cold open: fog near-miss on the Hot Metal Bridge | Cold open, Jan 2027: last quarter's "Premium Power Spenders" campaign got a 31% response rate **and lost money**. The board wants to know why before the Q1 budget is set | 2 min |
| Expert calls: 8 personas, 4 slots | Expert calls: Head of Marketing (required) + 3 of 4 other personas | 15 min |
| Data room: evidence market, trust/discount/reject | Data room: 3 files + codebook. **Data-issues log**: each issue found is tagged *fix / keep / drop* with one line of reasoning | 10 min + offline |
| (offline: none) | Offline notebook: clean, merge, engineer features, cluster | 6–10 h |
| 6 quarters, levers, consequences | 3 campaign rounds (Q1–Q3 2027): upload segments → allocate budget and offers → results | 3 × 8 min |
| Telemetry: measured vs true incidents | Holdout groups: measured vs true lift. Student clusters vs true segments | built in |
| 3 rival bots | 3 rival analyst bots (§6.5) on the league table | — |
| Reveal | Reveal: mosaic of the student's segments × true segments, with money left on the table | 3 min |
| AI board debrief, 2 written answers | AI board: Head of Marketing, Chief Risk Officer, CFO. 2 written answers | 8 min |
| Final screen + completion code | Same, plus "discovery badges" | — |
| Instructor class summary | Same, plus ARI and segment discovery rates across the class (§8) | — |

---

## 2. Client and personas

**Client: Kestrel Bank**, a fictional regional bank headquartered in Pittsburgh's Strip District, with 12,000 cardholders in a pilot portfolio (PA/OH/WV). Card tiers: **Spark** (starter), **Core**, **Summit**, **Apex**. (All names are invented; no real banks, card brands or people.)

**Mechanic:** scarce calls, as in The Fog Line. The Head of Marketing call is required and comes first. The student then picks 3 of the 4 other experts. Each persona has a knowledge pack, one bias, one hidden card (unlocked by a sharp question) and one confidently wrong claim.

| Persona (fictional) | Role / voice | Knows | Bias | Hidden card (sharp question unlocks) | Confidently wrong claim |
|---|---|---|---|---|---|
| **Renata Coyle**, Head of Marketing (required) | Warm, story-driven, impatient with jargon. "Making the clusters is one line of code. Deciding what goes in is the job." | The segmentation lesson (§2.1); the basic card segments; card revenue model; the old heuristic "high-income mothers" | Loves demographics and named personas | "We bought the Parallax merchant feed last spring. Nobody has opened it." (Ask: *what data haven't we used?*) | "Our best customers are our biggest spenders." (Bonus Hunters prove this wrong) |
| **Marcus Oyelaran**, Chief Risk Officer | Dry, precise, worried about losses and regulators | FICO, revolvers vs transactors, charge-offs, ECOA fair-lending limits | Sees revolvers only as risk | "Heavy revolvers who pay above the minimum are our most profitable customers." | "Thin-file young customers aren't worth the risk." (Campus Starters carry high lifetime value) |
| **Ines Halvorsen**, data partnerships engineer at **Parallax Merchant Insights** (merchant feed vendor) | Fast, technical, defensive about her feed | Feed schema, MCC groups, batch files, ID format | "The feed is clean" | "The August batch was re-sent in dollars, not cents, and we renamed a column in July." (Ask: *did anything change between batches?*) | "Match rate is 100%." (It is about 93%; missing accounts had no spend) |
| **Dev Raman**, Customer 360 lead (CRM + bureau append from **Wrenfield Data Partners**) | Patient, survey-minded, loves life events | Snapshots, deposits, bureau flags, household size, mortgage dates | Trusts survey and vendor data over behavior | "Unknown education and missing bureau rows are mostly young customers. The missing values are the signal." (Ask: *who is missing?*) | "Gig workers are too small to matter." (5%, and profitable) |
| **Tess Albrecht**, VP Rewards & Partnerships | Salesy, travel-obsessed | Interchange by merchant type, rewards cost, sign-up bonuses, co-brand partners | Everything should be a travel card | "Some accounts hit the sign-up bonus with round-dollar grocery and drugstore purchases, then go quiet." (Ask: *who claims the bonus?*) | "Travelers are our most profitable segment." (High interchange, but high rewards cost) |

### 2.1 What Renata teaches (knowledge pack, from Ben's slides and class summaries)

| Topic | Content |
|---|---|
| Why segment | "There is no perfect spaghetti sauce, only perfect spaghetti sauces" (Moskowitz; Prego extra-chunky ~$600M). Averaging two groups gives lukewarm tea that nobody wants |
| Four bases | Geographic, demographic, psychographic, behavioral. Behavioral data (card swipes) has grown fastest and is used to infer psychographics |
| Basic card segments every issuer knows | Transactors (~30%), light revolvers, heavy revolvers (~40% of accounts, ~78% of balances), dormant cards, cash-advance/distressed (Fed Y-14M split) |
| How Kestrel earns money | Interchange 1.5–3.5% of each purchase; a flat ~$0.25 per transaction; interest at 16–20% APR on revolving balances. Minus rewards, losses and service cost |
| The ask | 4–8 segments marketing can act on: retarget current customers, design products ("Super Platinum", "College Starter"), stop relying on "high-income mothers" |
| The hint | "Our old analysts sorted people by how much they spend. Everyone does that. I want the segments hiding underneath. Try what you learned in class, or other scikit-learn clustering methods." |
| Guardrails | Leave outcomes (attrition) out of the model and use them to validate. Don't target on protected classes (ECOA). Come in with hypotheses so you don't explore forever |

---

## 3. The three data sources

Delivered in the data room with a student codebook (column meanings only; traps are not listed).

### 3.1 Source A: Kestrel account file (`kestrel_accounts_2026.csv`)

**Grain:** one row per **account** (12,240 rows; 240 customers hold 2 accounts). Close to BankChurners so the naive path still works.

| Column | Type / unit | Notes |
|---|---|---|
| `acct_id` | str `KB-00123456` | 8 digits, prefix `KB-` |
| `cust_id` | int, 7 digits | Person key; join to Source C |
| `customer_age` | int, 18–85 | Includes ages 18–25 (BankChurners had none under 26) |
| `gender` | F/M/X | Independent of income (no BankChurners confound). Protected class |
| `education_raw` | str | ~14 raw spellings of 6 levels (trap T11). Sensibly related to age and income |
| `income_band` | str | `<$40K` … `$120K+`, `Unknown`, plus legacy codes `1`–`5` (trap T10) |
| `dependents` | int 0–5 | As of account open; stale for new parents |
| `card_tier` | Spark/Core/Summit/Apex | ~55/32/10/3%, not 93% one tier |
| `months_on_book` | int | Spike at 36 (trap T12) |
| `relationship_count` | int 1–6 | Kestrel products held |
| `credit_limit` | USD | Not clipped |
| `avg_revolving_bal` | USD, 12-mo mean | |
| `avg_open_to_buy` | USD | Redundant: limit − balance (trap T13) |
| `avg_utilization` | 0–1 | Source C uses 0–100 (trap T14) |
| `months_revolved_12m` | int 0–12 | Enables the Fed transactor/light/heavy split |
| `total_trans_amt_12m`, `total_trans_ct_12m` | USD, count | The pair every past group started with |
| `amt_chng_q4_q1`, `ct_chng_q4_q1` | ratio | Q4 2026 / Q1 2026 |
| `months_inactive_12m`, `contacts_12m` | int | |
| `cash_advance_amt_12m` | USD | |
| `min_pay_only_months_12m`, `late_payments_12m` | int | |
| `autopay` | Y/N | |
| `fico_score` | int 300–850, **999 = no score** (trap T16) | Age-sensible (Experian by generation) |
| `fico_band` | str | Duplicate of score (redundant) |
| `home_state` | 2-letter | |
| `attrited_flag` | 0/1, as of 31 Dec 2026 | Outcome. Leakage if clustered on (trap T15) |

### 3.2 Source B: Parallax merchant feed (`parallax/parallax_2026-01.csv` … `_2026-12.csv`)

**Grain:** 12 monthly batch files, one row per **account × month** (~137K rows in total). Only accounts with spend that month appear.

| Column | Type / unit | Notes |
|---|---|---|
| `acct_ref` | str | `acct_id` without `KB-` (trap T2) |
| `stmt_month` | str | `2026-03` in most batches (trap T5) |
| `spend_cents_<group>` × 18 | int, **cents** | Groups below. Cents (trap T3) |
| `txn_ct` | int | All groups |
| `foreign_spend_cents` | int | Cross-border |
| `out_of_state_spend_cents` | int | Outside `home_state` |
| `top_merchant_state` | 2-letter | State with most spend that month |
| `round_amt_txn_ct` | int | Purchases that are exact multiples of $50 |
| `recurring_txn_ct` | int | Same merchant, amount within ±5% of the prior month |
| `weekday_daytime_share` | 0–1 | Share of spend Mon–Fri, 9–5 |

**18 MCC groups:** airline · lodging · travel_other (car rental, agencies) · dining · entertainment · grocery · wholesale_club · fuel · auto_service · rideshare_transit · home (improvement, furniture, appliances, contractors) · bills (utilities, telecom, insurance) · digital · education · baby_kids · health (pharmacy, doctors, home health) · business_services (office, B2B software, advertising, shipping) · retail_other. The generator should check MCC ranges against the Visa Merchant Data Standards Manual before it maps codes to groups.

### 3.3 Source C: Customer 360 extract (`kestrel_c360_snapshots.csv`)

**Grain:** one row per **person × snapshot**. Two snapshots: Jan 2026 and Dec 2026. CRM fields come from Kestrel; bureau and lifestage fields are a Wrenfield append. Match rate is about 81%, and missingness is not random: about 70% of Campus Starters are unmatched.

| Column | Type / unit | Notes |
|---|---|---|
| `person_key` | str `C4800123` | `"C"` + `cust_id` |
| `snapshot_date` | date | ISO in Jan, `12/01/2026` in Dec (trap T9) |
| `home_zip3`, `address_change_date` | str, date | Movers |
| `household_size_est` | int | Change between snapshots = new parent (vendor catches ~75%) |
| `homeowner`, `mortgage_open`, `mortgage_open_date` | Y/N/U, Y/N, date | N→Y = new homeowner |
| `auto_loan_open`, `student_loan_open` | Y/N | |
| `tradelines_open`, `oldest_tradeline_months`, `inquiries_6m` | int | Thin file = few tradelines, short history |
| `revolving_util_all_issuers` | **0–100** | Units differ from Source A (trap T14) |
| `est_income_k` | USD thousands | Cleaner than the issuer band; 4% of rows are monthly (trap T17) |
| `business_entity_flag` | Y/N/blank | LLC or DBA registration matched by name and address |
| `checking_with_kestrel` | Y/N | ~55% Y. The deposit fields below exist only for Y (Dec snapshot only) |
| `deposit_cadence` | weekly / biweekly / semimonthly / monthly / irregular / none | Gig = weekly or irregular |
| `deposit_amount_cv` | ratio | Income volatility |
| `gov_benefit_deposit` | Y/N | Social Security: retirees and snowbirds |

### 3.4 Planted integration problems (each one is a "good catch" in the debrief)

| # | File | Problem | Rows | Detect | Fix | Hinted by |
|---|---|---|---|---|---|---|
| T1 | A→C | Account vs person grain: 240 people have 2 accounts | 480 | `cust_id` duplicates | Aggregate accounts to the person before joining | Dev |
| T2 | B | `acct_ref` has no prefix; **Mar and Apr batches dropped leading zeros** (Excel export) | ~2,000 | Join count falls in 2 months | Zero-pad to 8 digits | Ines |
| T3 | B | Spend in cents | all | Magnitudes | ÷100 | codebook |
| T4 | B | **Aug batch re-sent in dollars** | ~11K | 100× drop in Aug | ×100 for Aug | Ines (hidden card) |
| T5 | B | Oct batch uses `Oct-26` month format | ~11K | Parse failures | Normalize dates | — |
| T6 | B | Jun batch partly re-sent: exact duplicate rows | ~1,700 (1.5%) | `duplicated()` | Drop duplicates | Ines |
| T7 | B | **Schema drift:** `spend_cents_rideshare_transit` renamed `spend_cents_ground_transport` from Jul | 6 batches | Half-NaN columns after concat | Coalesce | Ines (hidden card) |
| T8 | B | Missing account-months mean no spend; 7% of accounts never appear | ~850 accounts | Anti-join | Fill 0 and keep (inner join loses Dormant and Fading) | Ines (wrong claim) |
| T9 | C | Two date formats across snapshots | Dec rows | Parse | Normalize | — |
| T10 | A | `income_band` legacy codes `1`–`5` for pre-2019 accounts | ~8% | Value counts | Map with codebook table | Renata (via codebook) |
| T11 | A | Education spellings (`Bachelor's`, `BA/BS`, `college grad `, …) | ~20% | Value counts | Map to 6 levels | — |
| T12 | A | `months_on_book` = 36 filled in for migrated accounts | ~5% | Histogram spike | Flag; don't cluster on raw tenure | Marcus |
| T13 | A | `avg_open_to_buy` ≈ limit − balance (r ≈ 0.99); `fico_band` duplicates score | all | Correlation | Drop one of each | — |
| T14 | A/C | Utilization 0–1 vs 0–100 | all | Ranges | Rescale | — |
| T15 | A | `attrited_flag` is an outcome | all | Codebook | Validate only, never cluster | Renata |
| T16 | A | `fico_score` = 999 means no score | ~4% (mostly young) | Max value | Missing + indicator | Dev |
| T17 | C | `est_income_k` monthly for 4% of rows | ~800 | Values 2–15 | ×12 | — |
| T18 | C | Not-at-random missingness (19% unmatched) | ~2,300 people | Who is missing | Missing indicator as a feature | Dev (hidden card) |

### 3.5 BankChurners problems → V2 decisions (Ben's to-do)

| BankChurners problem | V2 |
|---|---|
| Income miscoded by gender | Fixed. Gender independent of income |
| Education random (same income and age at every level) | Fixed. Education follows age and income. Spelling variants remain as a cleanable trap (T11) |
| No customers under 26 | Ages 18–85; Campus Starters at 18–24 |
| 93% Blue tier | Tiers 55/32/10/3% |
| Limit and balance clipped | Not clipped |
| Tenure spike at 36 | Kept, smaller (T12) |
| Open-to-buy redundant | Kept (T13) |
| No FICO | `fico_score`, sensible by age and payment type (Experian: Gen Z ~680, Boomers ~745) |
| Unscaled k-means ≈ scaled k-means | Fixed: spend in cents makes unscaled k-means visibly wrong (§5) |
| Brief promised students and travelers who weren't in the data | They are in the data now, but only after merging |

---

## 4. Segment architecture (layers)

Every customer gets **one L0 label**, **one L1 label**, **0–2 L2 event flags** and an optional **L3 flag**. Memberships overlap across layers on purpose.

### 4.1 Layer 0: payment behavior (Source A alone; the "boring" layer)

Exclusive. Calibrated to the Fed Y-14M split.

| L0 type | Share | FICO (median) | Util | `months_revolved` | Attrition | Other signals |
|---|---|---|---|---|---|---|
| Transactor | 30% | 790 | ~5% | 0 | 6% | Autopay, high limit |
| Light revolver | 24% | 760 | ~20% | 1–5 | 7% | |
| Heavy revolver | 30% | 700 | ~58% | 7–12 | 9% | Holds ~75% of balances |
| Dormant | 11% | 740 | ~0–3% | 0 | 30% | `months_inactive` ≥ 6, often one subscription on file |
| Distressed | 5% | 620 | ~85% | 12 | 15% | Cash advances, minimum-only payments, lates |

**What the naive pipeline must still reproduce** (so the past-student archetypes appear):

| Naive output (scaled `total_trans_amt` + `total_trans_ct`, k-means k=3) | Target size | Target profile | Past-student label |
|---|---|---|---|
| Low activity | 35% ± 5 | ~$2K, ~40 txns, attrition ≥ 20% | "Low-Engagement / Drifting Away" |
| Everyday | 55% ± 5 | ~$9K, ~200 txns | "Everyday / Core" |
| Premium | 9% ± 2 | ~$30K, ~400 txns, attrition ≤ 8% | "Premium Power Spenders" |
| + utilization, limit (k=4–5) | | Revolver vs transactor split; high-limit, low-use group | "Heavy Revolvers", "High-Limit Under-Users" |

**The twist inside the naive Premium tier** (target composition): Road Warriors ~35%, Solo Business ~25%, Bonus Hunters ~12%, New Homeowners in their spending spike ~12%, other ~16%. Premium looks like one segment but contains four different businesses, and one of them loses money.

### 4.2 Layer 1: lifestyle wallet (needs Source B, aggregated)

Exclusive (primary lifestyle). Found from share-of-wallet, not dollar totals.

| L1 segment | Share | Age | Typical L0 | Annual spend / txns | Signals that reveal it | Best method | Action unlocked | Year-1 net per customer* |
|---|---|---|---|---|---|---|---|---|
| **Road Warriors** (frequent travelers) | 7% | 30–60 | 70% transactor | $36K / 320 | Airline + lodging + travel ≥ 30% of spend; foreign spend; weekday travel bursts | k-means on shares | Summit Voyager upgrade, foreign-fee waiver | ~$415: high interchange (~2.3%) minus 1.5% rewards |
| **Solo Business Owners** (business on a personal card) | 5% | 30–60 | light/heavy revolver | $30K / 450 | business_services ≥ 20%; wholesale; high `weekday_daytime_share`; `business_entity_flag`; 40% hold 2 accounts | k-means; the C flag confirms | Business card cross-sell | ~$910: interchange + revolving interest |
| **Gig Drivers** | 5% | 21–45 | 60% heavy revolver | $15K / 650 | Fuel ≥ 25%, auto_service, phone bills; many small tickets; weekly or irregular deposits; high deposit CV | **GMM (full covariance)**: elongated along fuel share × txn count | Fuel & Flex (fuel 4%, pick-your-due-date) | ~$735: flat $0.25 × 650 txns + interest |
| **Campus Starters** (students and young adults) | 6% | 18–24 | light/heavy revolver | $4.5K / 280 | Dining (fast food), digital, education spikes in Aug and Jan; Spark tier; limit $500–2K; FICO 640–700 or 999; mostly unmatched in C | **GMM**: elongated along age × FICO × limit | Campus-to-Career upgrade path | ~$177 now, high lifetime value |
| **Snowbirds** | 2% | 62–80 | 80% transactor | $20K / 260 | `top_merchant_state` FL/AZ in Dec–Mar; out-of-state share ~70% in winter, ~5% in summer; health; Social Security deposits | **HDBSCAN/DBSCAN**: a small, dense blob in seasonal features | Winter travel notice and travel perks | ~$257 |
| **Household Anchors** (families) | 18% | 30–55 | mixed | $16K / 420 | Grocery + wholesale + fuel ≥ 40%; bills; kids; dependents ≥ 1 | k-means; **Ward** shows the sub-branch (L2 Caregivers) | Family Table rewards (grocery 3%) | ~$561 |
| **City Socials** | 10% | 23–38 | light revolver | $13K / 380 | Dining + entertainment + rideshare ≥ 45%; urban ZIP3 | k-means | Dine & Go | ~$477 |
| Generalists | 34.5% | any | any | $8K / 200 | No dominant category | — | Baseline offers | ~$314 |
| (Dormant carry no L1) | 11% | | Dormant | $300 / 12 | | | Reactivation or close | ~−$32 |
| (Bonus Hunters, L3, carry no L1) | 1.5% | 25–45 | Transactor | $22K / 150 | See §4.4 | | | ~−$610 |

\*Illustrative. Net = Σ spend × interchange + $0.25 × txns + APR × avg revolving − rewards − expected loss − $40 service, at the segment's typical L0 mix. The generator computes each customer's true profit.

**Mean share of wallet (%) by L1** (Dirichlet means for the generator; each column sums to 100):

| Group | Gen | RW | SB | Gig | Campus | Snow | HH | City | Bonus (L3) |
|---|---|---|---|---|---|---|---|---|---|
| airline | 2 | 16 | 4 | 0 | 2 | 6 | 2 | 4 | 0 |
| lodging | 2 | 14 | 3 | 0 | 1 | 8 | 2 | 3 | 0 |
| travel_other | 1 | 6 | 2 | 0 | 1 | 4 | 1 | 1 | 0 |
| dining | 12 | 15 | 9 | 8 | 22 | 13 | 8 | 28 | 5 |
| entertainment | 5 | 4 | 2 | 2 | 8 | 6 | 4 | 14 | 2 |
| grocery | 18 | 8 | 8 | 14 | 10 | 16 | 24 | 9 | 45 |
| wholesale_club | 5 | 2 | 8 | 3 | 0 | 3 | 10 | 0 | 3 |
| fuel | 8 | 4 | 6 | 30 | 4 | 6 | 10 | 2 | 3 |
| auto_service | 3 | 1 | 3 | 12 | 1 | 2 | 3 | 1 | 0 |
| rideshare_transit | 2 | 6 | 2 | 1 | 7 | 1 | 1 | 10 | 0 |
| home | 4 | 2 | 3 | 1 | 1 | 3 | 5 | 2 | 0 |
| bills | 10 | 6 | 9 | 12 | 6 | 12 | 12 | 7 | 5 |
| digital | 3 | 2 | 3 | 3 | 10 | 2 | 3 | 5 | 2 |
| education | 1 | 0 | 0 | 0 | 12 | 0 | 2 | 1 | 0 |
| baby_kids | 1 | 0 | 0 | 1 | 0 | 0 | 3 | 0 | 0 |
| health | 5 | 2 | 3 | 3 | 3 | 10 | 5 | 3 | 20 |
| business_services | 1 | 2 | 25 | 1 | 0 | 0 | 0 | 0 | 0 |
| retail_other | 17 | 10 | 10 | 9 | 12 | 8 | 5 | 10 | 15 |

**Seasonality multipliers** (all segments): Dec ×1.40, Aug ×1.07, Feb ×0.78, Mar ×0.83 (TransUnion). Segment overrides: Campus education spikes in Aug and Jan; Snowbird out-of-state spend in Dec–Mar; City Social travel peaks in summer.

### 4.3 Layer 2: life events in the window (needs monthly B + C snapshot deltas)

Overlay flags with an onset month `t0`. These segments are invisible in 12-month totals; they appear only in before/after features.

| L2 event | Share | Overlaps | Monthly signature around `t0` | C signal | Best method | Action | Revenue logic |
|---|---|---|---|---|---|---|---|
| **New Parent** | 3.5% | 15% are Road Warriors (travel falls ×0.3 after birth); 40% Household Anchors | baby_kids ×8 from t0−2; health ×2; grocery ×1.3; wholesale ×1.5; dining ×0.6 | `household_size_est` +1 (in ~75% of cases) | Delta features → GMM soft membership | Family Table + baby registry bonus | +$3K/yr grocery and baby spend at 1.5%; future revolving |
| **New Homeowner** | 4% | City Socials, Household Anchors | home ×6–10 for t0..t0+3 ($8–20K in total); new recurring utility bills | `mortgage_open` N→Y, `address_change_date` | "Max 3-month home share" feature; HDBSCAN on deltas | **Nest**: 0% APR for 12 months on home purchases | +$15K at ~2% interchange; ~$4K revolves after the promo at 18% |
| **Fading Wallet** (pre-churn) | 6% | Any L1 | From t0 (Jul–Oct), habitual categories (grocery, fuel, bills) decay to ×0.2 within 3 months; discretionary spend stays | — | Trend features (last 4 months vs first 8); validate with `attrited_flag` (55% vs 8%) | **Stay With Us** retention offer | Saves ~$400/yr each. The V2 version of the past "flight-risk band" |
| **Sandwich Caregivers** | 4% | 70% inside Household Anchors | From t0: health ×2.5 including home health; steady grocery and pharmacy spend in a second nearby state (OH/WV/NY), 15–30% out-of-state every month | Age 45–62; dependents ≥ 1 | **Ward hierarchical**: a sub-branch of Household Anchors that k-means (k ≤ 8) does not separate | **Care Circle**: authorized-user card with controls, plus a fraud notice for the second address | +$4K/yr. Prevents false-decline complaints |

Note that Caregivers (steady, nearby out-of-state spend every month) and Snowbirds (seasonal, FL/AZ, winter only) both have out-of-state spend. Telling them apart is a deliberate test of monthly vs annual features.

### 4.4 Layer 3: the surprise. "The money-losing VIPs" (Bonus Hunters)

| | |
|---|---|
| Definition | Accounts opened in 2025–26 to collect the sign-up bonus through manufactured spend (gift cards and money orders at grocery and drugstores), then left quiet |
| Share | 1.5% (~180) |
| Why it is a surprise | Every naive pipeline puts them in **Premium Power Spenders**. Their year-1 net is about **−$650** in the generated data ($500 bonus + 2% rewards against 1.5% interchange). The cold-open campaign got 31% response because they answer every bonus offer |
| Signals | `round_amt_txn_ct` / `txn_ct` ≈ 0.7; avg ticket ~$150 at grocery and health (~150 purchases a year); tenure ≤ 14 months; transactor; spend concentrated in the first 3–4 months after open, then falls (they also look like Fading Wallets) |
| Best method | **HDBSCAN/DBSCAN** on (round-amount share, avg ticket, tenure, early-spend concentration). A tiny, very dense group |
| Action | Exclude from bonus and upgrade offers; tighten bonus terms. The win is money not spent |
| Revenue logic | Interchange 1.5% × $22K = $330; $0.25 × 150 ≈ $38; rewards and bonus −$940; service −$40 |
| Business relevance | A real issuer problem (bonus abuse), and the clearest lesson that "highest spend" is not "most valuable" |

---

## 5. Difficulty ladder (generator acceptance targets)

These are calibration targets. The generator agent tunes noise until the reference pipelines (`instructor/reference_pipelines.ipynb`) land inside the bands. **Segment recall** = recall of the best-matching cluster that has precision ≥ 0.5 (so one giant cluster earns nothing). ARI is computed on all customers.

| Level | What the student does | Should recover | ARI vs L0 | ARI vs L1 | Recall targets |
|---|---|---|---|---|---|
| **Naive** | Source A only; scaled Amt + Ct; k-means k=3 | Low / Everyday / Premium tiers with the attrition gradient | ≤ 0.10 | ≤ 0.05 | No L1–L3 segment ≥ 0.3 |
| **Naive, unscaled** | Same, with cents left unscaled | Splits on spend only | — | — | ARI vs the scaled run ≤ 0.5 (scaling must visibly matter) |
| **Naive+** | Source A; + utilization, limit, `months_revolved`, cash advance; k=4–5; hierarchical or DBSCAN | L0 payment types, high-limit under-users | 0.35–0.55 | ≤ 0.10 | Transactor and heavy revolver ≥ 0.7; Distressed ≥ 0.5 |
| **Intermediate** | Merge A+B correctly; 12-month share of wallet (log-ratio or drop one share); log1p amounts; k-means k=6–8 | Big L1 lifestyles | — | 0.45–0.60 | RW, SB, HH, City ≥ 0.7; Snowbird and Bonus ≤ 0.35 (absorbed); L2 ≤ 0.3 |
| **Advanced** | A+B+C; monthly features (winter out-of-state share, Dec uplift, trend, round-amount share, recurring); snapshot deltas; missingness indicators; GMM chosen by BIC and/or HDBSCAN; Ward sub-splits | L1 + L2 + L3 | — | ≥ 0.70 | Snowbird, Bonus ≥ 0.75; Gig, Campus ≥ 0.7; New Homeowner, New Parent ≥ 0.6; Caregiver ≥ 0.5; Fading ≥ 0.5 |

**Method-win tests** (each must hold on the advanced feature set, or the generator is re-tuned):

| Test | Requirement |
|---|---|
| Density wins on small dense groups | HDBSCAN recall − k-means(k=8) recall ≥ 0.4 for Snowbirds and for Bonus Hunters |
| GMM wins on elongated groups | GMM(full) F1 − k-means F1 ≥ 0.15 for Gig Drivers and Campus Starters |
| Hierarchical shows nesting | Ward at the second level isolates Caregivers within Household Anchors with F1 ≥ 0.5; k-means k ≤ 8 has F1 < 0.3 |
| Merge matters | No L1 segment reaches recall 0.5 from Source A features alone |
| Trap cost | Skipping T4 (Aug in dollars) or T8 (inner join) lowers the advanced L1 ARI by ≥ 0.1 |

**Calibration anchors:** FICO band shares 14.7/14.9/20.1/27.5/22.8% (Experian 2025); utilization bimodal (transactors near 0–10%, heavy revolvers ~58%); overall attrition ~13% (BankChurners: 16%); age median ~46.

---

## 6. Campaign rounds and the simulator

### 6.1 One round (about 8 minutes on the platform)

1. **Briefing:** the quarter, an event card, last round's results.
2. **Pitch:** upload `segments.csv` (`acct_id, seg_id`) and a segment card for each segment (name, 3 defining metrics, one-line rationale). 4–8 segments, at least 2% of customers each.
3. **Allocate:** $400K per round across segment × offer × channel, with a holdout share per cell.
4. **Simulate** (instant, seeded).
5. **Consequences:** dashboard + league table.
6. **One-line log:** "We targeted X with Y because Z. We expect W." The board uses it later.

The student may re-upload improved segments between rounds. Better segmentation in round 3 shows up as a better result than round 1.

### 6.2 Offer catalog

| Offer | Built for | Cost per responder | Risks if mis-targeted |
|---|---|---|---|
| Summit Voyager upgrade | Road Warriors (Snowbirds partly) | $120 + 1.5% rewards | Annual fee complaints from non-travelers |
| Fuel & Flex | Gig Drivers | $40 | Low uptake elsewhere |
| Kestrel Business card | Solo Business | $150 | Declined applications → complaints |
| Campus-to-Career | Campus Starters | $30 | Complaints from adults over 30 ("patronizing") |
| Nest 0% APR (12 months) | New Homeowners | Forgone interest | Response decays ×0.6 per round after `t0` |
| Family Table | Household Anchors, New Parents, Caregivers | $50 | |
| Care Circle | Caregivers | $25 | |
| Dine & Go | City Socials | $40 | |
| Stay With Us retention | Fading Wallets | $80 | Wasted on customers who weren't leaving |
| Credit line increase | Transactors, light revolvers | — | Charge-offs if given to Distressed |
| Balance transfer 0% | Heavy revolvers (who pay above the minimum) | Forgone interest | Rate chasers leave after the promo |
| **Spend $3K, get $300** bonus | Nobody, really | $300 | Bonus Hunters respond at ~90%: high measured response, negative profit |

**Channels:** app $0.02, email $0.05, mail $0.80, phone $6 per contact.

### 6.3 Simulator contract

**Inputs**

| Input | Shape |
|---|---|
| `truth` | Server-side answer key (§7): L0, L1, L2 flags + onsets, L3, baseline profit, P(attrite) |
| `assignment` | `acct_id → seg_id` from the student |
| `allocations` | List of `{seg_id, offer, channel, budget, holdout_share}` |
| `state` | Per customer: contacts so far, opt-out, attrited, offers held; portfolio: cumulative P&L, complaints index |
| `round`, `event_card`, `seed` | |

**Per-customer model** (contacted customers in a cell, up to its budget):

| Quantity | Formula |
|---|---|
| Response probability | `p = base[o] × affinity[L1, o] × Π event_boost[L2, o, months_since_t0] × l3_mult[o] × fatigue^(contacts) × channel_mult`, capped at 0.95 |
| Natural adoption (would have happened anyway) | `p0 = natural[o, L1]`, also applied to the holdout |
| Incremental value | `Δprofit[o, truth]` over 12 months from the revenue model, minus incentive cost (Bonus Hunters: negative) |
| Complaint | `c = c_base[o] × mismatch[o, truth]` (e.g. Campus-to-Career to a 60-year-old; a credit line increase to Distressed adds charge-offs; Voyager to Caregivers without Care Circle triggers false fraud declines) |
| Churn | Fading Wallets not saved churn at 60% per round; a retention offer saves 35% of responders |
| Event decay | Life-event affinity × 0.6 for each round after `t0` (stylized from 30–40% weekly decay in trigger marketing) |

**Outputs**

| To the student now (measured) | Hidden until the reveal (truth) |
|---|---|
| Per student segment: contacted, holdout n, responses, gross response rate, **measured lift only if holdout ≥ 5%**, revenue, cost, net, complaints, opt-outs | Per true segment × student segment: contacted, net profit, complaints |
| Portfolio: net incremental profit, ROI, complaints per 10K, attrition | Money left on the table: profit from the best allocation given perfect segments, minus the student's |
| League table vs the 3 bots | Lift the student credited to each offer that was really natural adoption (no holdout) |

This is The Fog Line's telemetry lesson in marketing form: without a holdout the dashboard counts people who would have responded anyway, so a campaign looks better than it is.

### 6.4 Event cards

| Round | Card | Tests |
|---|---|---|
| Q1 2027 | "Bonus season": Tess wants a bonus blast to all Premium customers | Whether the student found Bonus Hunters |
| Q2 2027 | Fair-lending review: any segment defined mainly by gender or age gets a compliance hold (budget frozen for that cell) | ECOA; demographic over-reading |
| Q2 2027 | Airline partner dispute: travel offer response ×0.7 | Diversifying beyond Road Warriors |
| Q3 2027 | A rival launches a gig-worker card: Gig churn ×2 unless reached | Whether the student found Gig Drivers |
| Any | Late-2026 movers: Nest response decays if delayed | Timing of life-event offers |

### 6.5 Rival analyst bots (league table)

| Bot | Segmentation | Allocation |
|---|---|---|
| Tier Bot | Amt + Ct, k=3 | Bonus to Premium, retention to Low |
| Heuristic Bot | "High-income mothers" and other demographic rules | Family and upgrade offers by demographics (hits the fair-lending hold) |
| Spray Bot | None | The same offer to everyone |

---

## 7. Answer key (instructor only: `segments/instructor/`)

Never served to the browser. The repo has no `.gitignore`; `instructor/` should be git-excluded the way `course-materials/` is.

| File | Content |
|---|---|
| `answer_key_<variant>.csv` | One row per person: `cust_id, acct_ids, l0, l1, ev_new_parent, ev_new_parent_t0, ev_new_homeowner, ev_new_homeowner_t0, ev_fading, ev_fading_t0, ev_caregiver, ev_caregiver_t0, l3_bonus_hunter, true_profit_12m, p_attrite, naive_tier, traps_touching` |
| `segment_catalog.yaml` | Each segment: id, name, layer, definition, share, signals, best methods, offer affinities, revenue logic (§4) |
| `traps.yaml` | T1–T18: file, rows affected, detection, fix, persona hint |
| `generator_config.yaml` | Seed, shares, wallet means, seasonality, event modifiers, revenue parameters (interchange by group 1.5–3.5%, $0.25/txn, APR 16–20%, loss rates by L0) |
| `simulator_params.yaml` | `base`, `affinity`, `event_boost`, `natural`, `mismatch`, costs, decay |
| `reference_results.json` | ARI, AMI and per-segment recall for the 5 ladder pipelines, per variant |
| `reference_pipelines.ipynb` | The 5 ladder pipelines, end to end |
| `score_submission.py` | `score(labels_csv, variant) → {ari_l0, ari_l1, ami_l1, per_segment: {seg: {best_cluster, precision, recall, f1}}, contingency, discoveries[], artifacts[]}` |

**Variants:** 6 seeds (A–F) with the same architecture, shares ±10%, and different IDs and noise. Each student gets one variant, so labels can't be copied between students and the class debrief still compares like with like.

---

## 8. AI board debrief: judging "boring" vs "interesting"

Computed by `score_submission.py` and the server, not by the LLM. The LLM only phrases questions from these facts. It sees the run only (no student names) and never reveals the key before the final submission.

**Per student cluster, a tag:**

| Tag | Rule | Example |
|---|---|---|
| **Boring** | Best match (F1 ≥ 0.5) is a naive tier or an L0 type, AND its top 3 distinguishing features (standardized mean difference vs the whole portfolio) are all Source A volume or credit columns | "Premium Power Spenders", "Heavy Revolvers" |
| **Interesting** | Matches an L1 segment with F1 ≥ 0.5, using merged features | "Fuel-first drivers" = Gig Drivers |
| **Insightful** | Matches an L2/L3 segment or a Ward sub-branch with F1 ≥ 0.4, AND the action named fits (affinity ≥ 1.5) | "Bonus Hunters", "Winter Floridians", "Caregivers" |
| **Artifact** | A top distinguishing feature is a trap (`months_on_book` = 36, legacy income code, Aug dollars, `attrited_flag`, duplicate rows) | "Long-tenure loyalists" (actually the 36 spike) |
| **Mixed** | No match ≥ 0.5; precision spread over ≥ 3 true segments | The naive Premium tier |

**Other credit the board looks for:** names that map to a metric; traps logged in the data-issues log (T1–T18); protected attributes kept out of segment definitions; holdouts used; the round log predicting what happened.

**Board members and question seeds:**

| Member | Lens | Example question built from the run |
|---|---|---|
| Renata Coyle (Head of Marketing) | Did the segments lead to actions? | "Your 'Premium' segment is 3 businesses and a mix. 11% are Bonus Hunters who cost us about $650 each. What in your profile could have told you?" |
| Marcus Oyelaran (CRO) | Risk, fair lending, leakage | "Cluster 3's top feature is `months_on_book`. What happened at 36 months?" |
| CFO (unnamed persona) | Holdouts, money left on the table | "Round 2 shows a 22% response with no holdout. How much of that would have happened anyway?" |

**Two written answers** (as in The Fog Line): (1) which segment you missed or merged that cost the most, and what feature or method would have found it; (2) one piece of data Kestrel should start collecting, and why.

**Final screen:** completion code, net profit vs bots, ARI shown as "segment match score", and discovery badges (e.g. *Found the Snowbirds*, *Caught the August dollars*, *Kept attrition out*). Screenshot → Canvas, 1 point.

**Instructor class summary:** distribution of L1 ARI by method used; % of the class finding each segment; % catching each trap; the most common "boring" names; best vs worst allocation; profit lost to the bonus blast.

---

## 9. Fit to the adopted 30-point rubric

| Rubric criterion (5 pts each) | Where V2 creates evidence |
|---|---|
| Feature selection and framing | Merge + share-of-wallet + monthly features; the equal-weighting lesson (cents vs counts) |
| K-means and choosing k | Same as before; elbow and silhouette disagree because the segments sit at different scales |
| Alternative method | HDBSCAN (Snowbirds, Bonus Hunters), Ward (Caregivers), GMM (Gig, Campus) each has a segment it wins on |
| Interpretation | Profile on all columns, including the ones not clustered on; attrition used only to validate |
| Recommendations tied to the business model | Offer allocations scored by the revenue model (interchange, $0.25/txn, APR) |
| Deliverables | Notebook + memo + data-issues log + final-screen code |

---

## 10. Open decisions for Ben

| Question | Default in this spec |
|---|---|
| Title | Hidden Wallets |
| Data Visualization variant | Pre-merged file (A+B aggregated) to skip the cleaning work |
| Rounds needed for the grade, or optional | Required for the 1-point completion; graded work stays the notebook and memo |
| Variants per section | 6 seeds |
