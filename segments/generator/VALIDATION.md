# Hidden Wallets data: validation (variant A, seed 20260)

The generated data does what the spec needs. The naive approach finds the boring tiers. Merging the files and building monthly features recovers every hidden segment above its target. No ID, row order or single raw column gives a hidden segment away. 3 of the 5 "method wins" tests fail: k-means also finds Gig Drivers, Campus Starters and Caregivers (see Deviations).

![Naive tiers](figures/fig1_naive_tiers.png)

![Difficulty ladder](figures/fig2_ladder.png)

![Segment recall](figures/fig3_segment_recall.png)

![Method wins](figures/fig4_method_wins.png)

![Leakage](figures/fig5_leakage.png)

## Final metrics

| Level | Measured | SPEC target | |
|---|---|---|---|
| Naive: tier shares (Low / Everyday / Premium) | 40% / 48% / 11% | 35±5 / 55±5 / 9±2 | close |
| Naive: k by silhouette | 3 (0.46) | 3 | ✅ |
| Naive: attrition Low vs Premium | 19% vs 8% | ≥20% vs ≤8% | close |
| Naive: Premium is made of | RW 45%, SB 25%, Bonus 11%, New Homeowner 2%, other 18% | 35 / 25 / 12 / 12 / 16 | close (NH low) |
| Naive: ARI vs L0 / vs L1 | 0.04 / 0.17 | ≤0.10 / ≤0.05 | L1 ❌ |
| Naive: any L1–L3 recall ≥ 0.3 | none | none | ✅ |
| Naive unscaled vs scaled ARI | 0.58 | ≤0.5 | ❌ |
| Naive+ (k=5): ARI vs L0 | 0.53 | 0.35–0.55 | ✅ |
| Naive+: recall Transactor / Heavy / Distressed | 0.63 / 0.86 / 0.91 | ≥0.7 / ≥0.7 / ≥0.5 | Transactor ❌ |
| Intermediate (k-means 8, annual shares): ARI vs L1 | 0.62 (0.61 after naming) | 0.45–0.60 | close |
| Intermediate: SB / HH / City | 1.00 / 0.97 / 0.97 | ≥0.7 | ✅ |
| Intermediate: Road Warriors | 0.00 | ≥0.7 | ❌ |
| Intermediate: Snowbird, Bonus, all L2 | 0.00 | ≤0.35 / ≤0.3 | ✅ |
| **Advanced: ARI / AMI vs L1** | **0.90 / 0.89** | ≥0.70 | ✅ |
| Advanced: Snowbirds / Bonus Hunters | 0.96 / 0.99 | ≥0.75 | ✅ |
| Advanced: Gig / Campus | 0.95 / 0.99 | ≥0.7 | ✅ |
| Advanced: New Homeowner / New Parent | 0.70 / 0.86 | ≥0.6 | ✅ |
| Advanced: Caregivers / Fading Wallet | 0.64 / 0.93 | ≥0.5 | ✅ |
| Advanced: RW / SB / HH / City | 0.93 / 0.99 / 0.95 / 0.87 | — | ✅ |
| HDBSCAN beats k-means (k=8, all features) by ≥0.4: Snow, Bonus | 0.96 vs 0.00, 0.99 vs 0.00 | ≥0.4 gap | ✅ (see note) |
| GMM beats k-means by ≥0.15 F1: Gig, Campus | 0.97 vs 0.97, 0.82 vs 0.92 | ≥0.15 | ❌ |
| Ward isolates Caregivers (F1 ≥0.5) and k-means ≤8 does not (<0.3) | 0.78 vs 0.62 | 0.5 / <0.3 | ❌ (k-means too good) |
| Merge matters: best L1 recall from Source A only | 0.27 | <0.5 | ✅ |
| Trap cost T8 (inner join): advanced L1 ARI drop | 0.16 (Bonus recall −0.99, New Parent −0.31) | ≥0.1 | ✅ |
| Trap cost T4 (August in dollars): advanced L1 ARI drop | 0.03 | ≥0.1 | ❌ |
| Leakage: IDs and row order vs L1 (ARI) | ≤0.0002 | ~0 | ✅ |
| Leakage: best single raw column, hidden segments (Snow, Bonus, L2) | max F1 0.74 (Bonus, `round_amt_txn_ct` sum) | <0.75 | ✅ |

Recall = recall of the best cluster with precision ≥ 0.5 (SPEC §5). Full numbers: `validation_results.json`.

## What the advanced reference pipeline does

1. Clean merge: T1–T9, T14, T16, T17. Aggregate accounts to people, fill missing months with 0.
2. A rule for inactive people: under $800 spend and at most 6 active months.
3. HDBSCAN on steady-winter out-of-state share, summer out-of-state share, round-amount share, average ticket and early concentration. It keeps only the small clusters with a striking profile, which are Snowbirds and Bonus Hunters.
4. GMM (full covariance, k by BIC = 12) on whitened PCA(12) of the **median monthly** share of wallet, plus log spend and count, weekday share, foreign share, education peak and age.
5. Each GMM component is named from its profile. The name is the spending family with the largest standardized difference, and anything under 0.6 SD becomes "Generalist". Components with the same name are merged, as a student does when writing segment cards. This step uses no answer key.
6. Life events use one small model each: GMM on trend features (Fading), GMM on baby and health deltas (New Parent), HDBSCAN on home spend plus mortgage and move deltas (New Homeowner). Ward runs inside the "Family" segment (Caregivers).

## Deviations from the spec

| Spec item | What happened | Why |
|---|---|---|
| Segment spend and transaction means | Generalists $9.5K/235 txns, RW $40K, SB $34K, HH $14K/380, City $11K/330, Gig 520 txns (spec 650), Bonus about $34K/240 txns in 2026 (spec $22K/150) | These were needed to get near 35/55/9 tiers and to put Bonus Hunters inside Premium. With the spec's own numbers, Gig Drivers fill Premium and Bonus Hunters (150 txns) fall into Everyday |
| Naive ARI vs L1 ≤ 0.05 | 0.17 | L1 includes Dormant (11%), which the Low tier captures by design |
| GMM-wins and Ward-vs-k-means tests | Fail | Once you merge the files, Gig, Campus and Caregiver signals are strong enough that k-means also finds them. I chose realistic, findable segments over a contrived elongation. The debrief should not claim that only GMM or Ward finds them |
| Density test | Passes only against k-means on the full advanced feature set. k-means on the same 5 density features also finds both groups | Report "HDBSCAN finds them without being told which features matter", not "k-means can't" |
| T4 trap cost | 0.03, not ≥0.1 | Shares and median features don't depend on scale. Skipping T4 mostly breaks dollar totals and trends |
| Intermediate Road Warriors ≥ 0.7 | 0.00 | With annual shares, k-means merges Road Warriors with high-travel generalists and Snowbirds. Median monthly shares (advanced) separate them |
| New Homeowner home spend $8–20K | $2–6K extra over 4 months, plus home projects by existing owners (5%) as a confounder | At $8–20K the 12-month shares alone found them (intermediate recall 0.88) |
| Bonus wallet | grocery 36%, health 20%, retail 18%, wholesale 8%, digital 6% (spec 45 / 20 / 15 / 3 / 2) and a varied mix per person | Stops a single grocery-dollars column from finding them |
| Solo Business with 2 accounts | 25% of SB (150 of the 240 two-account people) | The spec's 40% would make every two-account person an SB |
| Caregivers inside Household Anchors | 75% (spec 70%) | Ward needs most of them in one branch |
| Single-column check for L1 lifestyles | SB 0.95 (`business_services` $), RW 0.86, Campus 0.80. Reported, not gated | A lifestyle is defined by its wallet. This holds only after merging Source B (Source A alone ≤ 0.27) |
| FICO bands (Experian 14.7/14.9/20.1/27.5/22.8) | 3/14/32/36/15 | Cardholders, not the whole population. Poor scores are only for Distressed customers |
| Median age ~46 | 44 | — |
| Year-1 profit per segment | RW ~$400, SB ~$570, Gig ~$310, HH ~$300, City ~$235, Gen ~$180, Campus ~$100, Snow ~$140, Dormant −$39, **Bonus −$650** | Computed by the formula in §4.2 (interest = APR × balance × months revolved / 12). The spec's figures were illustrative |
| Category-month sparsity | Most groups have some spend most months, and airline is nonzero in about 2/3 of account-months | A lumpier version (no purchase in most months) broke the median-share features. Left as a known simplification |

## Reproduce

The repository data is a practice dataset. The public seed reproduces its
answer key. For graded work, generate a separate release with a private seed:

```bash
python segments/generator/generate.py --new-graded-release /path/outside/the/repository
python segments/generator/validate.py --release /path/outside/the/repository
```

Distribute the release's `data/` directory. Keep its `instructor/` directory
and validation results private. Each new graded release picks a different
seed and refuses to overwrite an existing release directory.

```
cd segments   # from the repo root
/opt/anaconda3/bin/python generator/generate.py                 # about 10 s: data/, instructor/answer_key.csv
/opt/anaconda3/bin/python generator/validate.py                 # about 1-5 min: figures/, validation_results.json
/opt/anaconda3/bin/python generator/validate.py --no-figs       # metrics only
```

Variants: `generate.py --seed 20261 --variant B` writes `instructor/answer_key_B.csv`. Note that it also overwrites `data/`. `validate.py` reads `answer_key.csv` (variant A).
