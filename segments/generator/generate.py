#!/usr/bin/env python
"""
Hidden Wallets (Clustering V2): synthetic data generator.
=========================================================

Builds the three messy client files for the Kestrel Bank segmentation
assignment and the hidden answer key. Everything is fictional: Kestrel Bank,
Parallax Merchant Insights and Wrenfield Data Partners are invented names.

Run (deterministic for a given seed):

    /opt/anaconda3/bin/python segments/generator/generate.py             # variant A, seed 20260
    /opt/anaconda3/bin/python segments/generator/generate.py --seed 20261 --variant B --output /path/to/practice-b

Outputs (paths relative to segments/):

    data/kestrel_accounts_2026.csv          Source A, one row per account (12,240 rows)
    data/parallax/parallax_2026-MM.csv      Source B, 12 monthly batches, account x month
    data/kestrel_c360_snapshots.csv         Source C, person x snapshot (Jan, Dec)
    data/DATA_DICTIONARY.md                 student codebook (no traps, no segments)
    instructor/answer_key.csv               hidden truth, one row per person
                                            (answer_key_<variant>.csv for variants B-F)

Design (see segments/SPEC.md):
  * Layer 0  payment type (transactor / light / heavy revolver / dormant / distressed)
  * Layer 1  lifestyle wallet, drawn from Dirichlet share-of-wallet means (SPEC 4.2)
  * Layer 2  life events with an onset month t0 (new parent, new homeowner,
             fading wallet, sandwich caregiver)
  * Layer 3  bonus hunters (manufactured spend, then quiet)
  * Planted integration problems T1-T18 (SPEC 3.4).

Spend is simulated per person x month x merchant group, split across a
person's accounts, then written out. Source A totals are computed from the
same monthly spend, so the files agree with each other once cleaned.
"""
import argparse
import os
import secrets
from pathlib import Path

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.dirname(HERE)

MONTHS = [f"2026-{m:02d}" for m in range(1, 13)]
M = 12
CATS = ["airline", "lodging", "travel_other", "dining", "entertainment", "grocery",
        "wholesale_club", "fuel", "auto_service", "rideshare_transit", "home", "bills",
        "digital", "education", "baby_kids", "health", "business_services", "retail_other"]
C = len(CATS)
CI = {c: i for i, c in enumerate(CATS)}

# ---- Layer 1 share-of-wallet means (% ; SPEC 4.2 table) -------------------------
WALLET = {
    "GEN":    [2, 2, 1, 12, 5, 18, 5, 8, 3, 2, 4, 10, 3, 1, 1, 5, 1, 17],
    "RW":     [16, 14, 6, 15, 4, 8, 2, 4, 1, 6, 2, 6, 2, 0, 0, 2, 2, 10],
    "SB":     [4, 3, 2, 9, 2, 8, 8, 6, 3, 2, 3, 9, 3, 0, 0, 3, 25, 10],
    "GIG":    [0, 0, 0, 8, 2, 14, 3, 30, 12, 1, 1, 12, 3, 0, 1, 3, 1, 9],
    "CAMPUS": [2, 1, 1, 22, 8, 10, 0, 4, 1, 7, 1, 6, 10, 12, 0, 3, 0, 12],
    "SNOW":   [6, 8, 4, 13, 6, 16, 3, 6, 2, 1, 3, 12, 2, 0, 0, 10, 0, 8],
    "HH":     [2, 2, 1, 8, 4, 24, 10, 10, 3, 1, 5, 12, 3, 2, 3, 5, 0, 5],
    "CITY":   [4, 3, 1, 28, 14, 9, 0, 2, 1, 10, 2, 7, 5, 1, 0, 3, 0, 10],
    "BONUS":  [0, 0, 0, 4, 1, 36, 8, 3, 0, 0, 0, 4, 6, 0, 0, 20, 0, 18],
}
for k, v in WALLET.items():
    assert sum(v) == 100, k
L1_NAMES = {"GEN": "Generalists", "RW": "Road Warriors", "SB": "Solo Business Owners",
            "GIG": "Gig Drivers", "CAMPUS": "Campus Starters", "SNOW": "Snowbirds",
            "HH": "Household Anchors", "CITY": "City Socials", "DORMANT": "Dormant",
            "BONUS": "Bonus Hunters"}
# population shares (SPEC 4.2); GEN takes the remainder
L1_SHARE = {"RW": .07, "SB": .05, "GIG": .05, "CAMPUS": .06, "SNOW": .02, "HH": .18,
            "CITY": .10, "DORMANT": .11, "BONUS": .015}
# annual spend ($) and transactions (SPEC 4.2)
# (calibrated so the naive k=3 tiers land near 35/55/9; see VALIDATION.md for deviations)
SPEND = {"GEN": 9500, "RW": 40000, "SB": 34000, "GIG": 15000, "CAMPUS": 4500, "SNOW": 20000,
         "HH": 14000, "CITY": 11000, "DORMANT": 300, "BONUS": 34000}
TXNS = {"GEN": 235, "RW": 330, "SB": 420, "GIG": 520, "CAMPUS": 280, "SNOW": 260,
        "HH": 380, "CITY": 330, "DORMANT": 12, "BONUS": 240}
# Dirichlet concentration: lower = more varied wallets
ALPHA0 = {"GEN": 40, "RW": 50, "SB": 45, "GIG": 55, "CAMPUS": 50, "SNOW": 60, "HH": 60,
          "CITY": 50, "DORMANT": 30, "BONUS": 12}
# L0 mix within each L1 (T, L, H, Dist); GEN gets the remainder so totals hit SPEC 4.1
L0_TYPES = ["TRANSACTOR", "LIGHT_REVOLVER", "HEAVY_REVOLVER", "DORMANT", "DISTRESSED"]
L0_TARGET = {"TRANSACTOR": .30, "LIGHT_REVOLVER": .24, "HEAVY_REVOLVER": .30, "DORMANT": .11,
             "DISTRESSED": .05}
L0_MIX = {"RW": [.70, .20, .10, 0], "SB": [.15, .40, .40, .05], "GIG": [.10, .20, .60, .10],
          "CAMPUS": [.15, .40, .40, .05], "SNOW": [.80, .15, .05, 0], "HH": [.30, .25, .38, .07],
          "CITY": [.25, .45, .27, .03]}

# seasonality (TransUnion multipliers, SPEC 4.2), normalized to mean 1
SEASON = np.array([1.0, .78, .83, .97, 1.0, 1.0, 1.0, 1.07, .97, 1.0, 1.05, 1.40])
SEASON = SEASON / SEASON.mean()
EDU_SEASON = np.array([3, .5, .3, .3, .3, .1, .3, 4, 1.5, .3, .3, .3])
EDU_SEASON = EDU_SEASON / EDU_SEASON.mean()

# interchange by merchant group (1.5-3.5%)
INTERCHANGE = np.array([.024, .026, .024, .022, .022, .015, .015, .016, .020, .023, .020,
                        .016, .020, .018, .020, .018, .026, .020])
LOSS_RATE = {"TRANSACTOR": .005, "LIGHT_REVOLVER": .02, "HEAVY_REVOLVER": .05,
             "DORMANT": .01, "DISTRESSED": .15}
WINTER = [0, 1, 2, 11]  # Jan-Mar + Dec
HABITUAL = [CI[c] for c in ("grocery", "wholesale_club", "fuel", "bills")]
TRAVEL = [CI[c] for c in ("airline", "lodging", "travel_other")]

EDU_LEVELS = ["Less than High School", "High School", "Some College", "Associate",
              "Bachelor's", "Graduate"]
EDU_VARIANTS = {  # 14 raw spellings of 6 levels (trap T11)
    "Less than High School": ["<HS"], "High School": ["HS", "high school "],
    "Some College": ["College (no degree)"], "Associate": ["AA/AS"],
    "Bachelor's": ["BA/BS", "college grad "], "Graduate": ["Masters/PhD"]}
INCOME_BANDS = ["<$40K", "$40K-$60K", "$60K-$80K", "$80K-$120K", "$120K+"]
STATE_ZIP3 = {"PA": ["150", "151", "152", "153", "154", "156", "160", "165", "170", "171",
                     "180", "184", "190", "191", "193", "196"],
              "OH": ["430", "432", "437", "440", "441", "443", "445", "450", "452", "458"],
              "WV": ["247", "250", "253", "255", "260", "263", "265", "268"]}
URBAN_ZIP3 = {"PA": ["152", "191"], "OH": ["441", "432"], "WV": ["253"]}
NEIGHBOR = {"PA": ["OH", "WV", "NY", "MD"], "OH": ["PA", "WV", "MI", "KY"],
            "WV": ["PA", "OH", "VA", "MD"]}
TRIP_SUMMER = ["NY", "SC", "NC", "VA", "NJ", "FL", "IL", "CA", "MA", "MD", "DC", "TN"]
TRIP_WINTER = ["FL", "FL", "FL", "AZ", "NY", "CA", "NC", "SC", "TX", "GA", "CO", "NV"]
BIZ_TRAVEL = ["NY", "IL", "CA", "TX", "GA", "MA", "DC", "NC", "FL", "WA", "CO", "MN"]


def clipn(rng, mu, sd, lo, hi, n):
    return np.clip(rng.normal(mu, sd, n), lo, hi)


def generate(seed=20260, variant="A", n_people=12000, n_dual=240, quiet=False, output=SEG):
    rng = np.random.default_rng(seed)
    # Pandas shuffle uses the older 32-bit RandomState interface.
    def shuffle_seed(offset=0):
        return (seed + offset) % 2**32

    P = n_people

    # ------------------------------------------------------------------ layers
    counts = {k: int(round(v * P)) for k, v in L1_SHARE.items()}
    counts["GEN"] = P - sum(counts.values())
    l1 = np.concatenate([[k] * n for k, n in counts.items()])
    rng.shuffle(l1)

    l0 = np.empty(P, dtype=object)
    l0[l1 == "DORMANT"] = "DORMANT"
    l0[l1 == "BONUS"] = "TRANSACTOR"
    # GEN remainder mix so the portfolio hits SPEC 4.1 shares
    rem = np.array([L0_TARGET[t] for t in ("TRANSACTOR", "LIGHT_REVOLVER", "HEAVY_REVOLVER",
                                           "DISTRESSED")]) * P
    rem[0] -= counts["BONUS"]
    for k, mix in L0_MIX.items():
        rem -= np.array(mix) * counts[k]
    gen_mix = np.clip(rem, 0, None) / np.clip(rem, 0, None).sum()
    act = ["TRANSACTOR", "LIGHT_REVOLVER", "HEAVY_REVOLVER", "DISTRESSED"]
    for k in list(L0_MIX) + ["GEN"]:
        idx = np.where(l1 == k)[0]
        mix = np.array(L0_MIX[k]) if k in L0_MIX else gen_mix
        mix = mix / mix.sum()
        l0[idx] = rng.choice(act, size=len(idx), p=mix)

    # ------------------------------------------------------------------ demographics
    age = np.zeros(P)
    for k, (mu, sd, lo, hi) in {"RW": (44, 8, 30, 60), "SB": (46, 8, 30, 62),
                                "GIG": (31, 6, 21, 45), "SNOW": (70, 4.5, 62, 80),
                                "HH": (43, 6, 30, 55), "CITY": (31, 4, 23, 38),
                                "BONUS": (34, 5, 25, 45), "DORMANT": (62, 14, 22, 85)}.items():
        idx = l1 == k
        age[idx] = clipn(rng, mu, sd, lo, hi, idx.sum())
    camp = l1 == "CAMPUS"
    camp_c = rng.uniform(0, 1, P)  # latent "years into adulthood" for Campus Starters
    age[camp] = np.clip(18 + 6 * camp_c[camp] + rng.normal(0, .6, camp.sum()), 18, 24.9)
    gen = l1 == "GEN"
    young = rng.random(P) < 0.13
    age[gen & young] = rng.uniform(18, 25, (gen & young).sum())
    gy = gen & ~young
    age[gy] = np.clip(rng.normal(60, 14, gy.sum()), 25, 85)
    age = np.floor(age).astype(int)

    gender = rng.choice(["F", "M", "X"], P, p=[.49, .49, .02])  # independent of income
    home_state = rng.choice(["PA", "OH", "WV"], P, p=[.70, .18, .12])
    border = rng.random(P) < 0.05  # live near a state line: steady small out-of-state spend

    inc_med = {"GEN": 62, "RW": 135, "SB": 95, "GIG": 42, "CAMPUS": 14, "SNOW": 72, "HH": 92,
               "CITY": 78, "DORMANT": 58, "BONUS": 105}
    income = np.array([inc_med[k] for k in l1]) * np.exp(rng.normal(0, .35, P))
    income[(age < 25) & ~camp] *= 0.55
    income[(age >= 67) & (l1 != "SNOW")] *= 0.8
    income = np.round(income, 1)

    # ------------------------------------------------------------------ L2 / L3 events
    ev = {k: np.zeros(P, bool) for k in ("new_parent", "new_homeowner", "fading", "caregiver")}
    t0 = {k: np.full(P, -99) for k in ev}
    active = ~np.isin(l1, ["DORMANT", "BONUS"])

    def pick(n, weights):
        w = weights * active * (sum(ev[k] for k in ev) < 2)
        w = w / w.sum()
        return rng.choice(P, n, replace=False, p=w)

    # New parent 3.5%: 15% RW, 40% HH, rest others; age 25-42
    ok = (age >= 25) & (age <= 42)
    wnp = np.zeros(P)
    for k, share in {"RW": .15, "HH": .40, "CITY": .15, "GEN": .20, "GIG": .05, "SB": .05}.items():
        m = ok & (l1 == k)
        wnp[m] = share / max(m.sum(), 1)
    sel = pick(int(.035 * P), wnp)
    ev["new_parent"][sel] = True
    t0["new_parent"][sel] = rng.integers(1, 12, len(sel))
    # New homeowner 4%: City and HH mostly; age 27-50
    ok = (age >= 27) & (age <= 50)
    wnh = np.zeros(P)
    for k, share in {"CITY": .35, "HH": .30, "GEN": .20, "RW": .07, "SB": .05, "GIG": .03}.items():
        m = ok & (l1 == k)
        wnh[m] = share / max(m.sum(), 1)
    sel = pick(int(.04 * P), wnh)
    ev["new_homeowner"][sel] = True
    t0["new_homeowner"][sel] = rng.integers(2, 11, len(sel))
    # Caregiver 4%: 70% inside Household Anchors, age 45-62
    ok = (age >= 45) & (age <= 62)
    hh_old = (l1 == "HH") & (age >= 44)
    age_fix = rng.choice(np.where((l1 == "HH") & ~hh_old & active)[0],
                         max(0, int(.04 * P * .75) - hh_old.sum()), replace=False) \
        if int(.04 * P * .75) > hh_old.sum() else np.array([], int)
    age[age_fix] = rng.integers(45, 56, len(age_fix))
    ok = (age >= 45) & (age <= 62)
    wcg = np.zeros(P)
    m = ok & (l1 == "HH")
    wcg[m] = .75 / m.sum()
    m = ok & np.isin(l1, ["GEN", "SB", "RW"])
    wcg[m] = .25 / m.sum()
    sel = pick(int(.04 * P), wcg)
    ev["caregiver"][sel] = True
    t0["caregiver"][sel] = rng.integers(-12, 7, len(sel))
    # Fading wallet 6%: any lifestyle; t0 Jul-Oct
    wf = np.ones(P)
    sel = pick(int(.06 * P), wf)
    ev["fading"][sel] = True
    t0["fading"][sel] = rng.integers(6, 10, len(sel))
    bonus = l1 == "BONUS"

    # ------------------------------------------------------------------ tenure / open month
    # open_idx: month index of account opening (negative = before 2026)
    mob = np.round(13 + rng.gamma(2.0, 30, P)).astype(int)  # months on book at Dec 2026
    mob = np.minimum(mob, np.maximum(13, (age - 18) * 12 + 13))
    newacct = (rng.random(P) < 0.10) & ~bonus & (l1 != "CAMPUS")
    mob[newacct] = rng.integers(1, 24, newacct.sum())
    newc = camp & (rng.random(P) < 0.25)
    mob[newc] = rng.integers(3, 16, newc.sum())
    mob[camp & ~newc] = np.minimum(mob[camp & ~newc], (age[camp & ~newc] - 17) * 12)
    mob[camp] = np.maximum(mob[camp], 3)
    b_open = rng.integers(-1, 9, P)  # bonus hunters open Dec 2025 .. Sep 2026
    mob[bonus] = 12 - b_open[bonus]
    open_idx = 12 - mob  # e.g. mob 12 -> opened Jan 2026 (index 0)

    # ------------------------------------------------------------------ spend model
    wallet = np.zeros((P, C))
    gig_k = np.ones(P)
    gig = l1 == "GIG"
    gig_k[gig] = rng.uniform(0.55, 1.55, gig.sum())
    gen_mean = np.array(WALLET["GEN"], float)
    for k in WALLET:
        idx = np.where(l1 == k)[0]
        mean = np.array(WALLET[k], float)
        if k == "GIG":
            means = gen_mean + (mean - gen_mean) * gig_k[idx, None]
            means = np.clip(means, 0.2, None)
            means = means / means.sum(1, keepdims=True)
            alpha = means * ALPHA0[k]
            wallet[idx] = np.array([rng.dirichlet(a) for a in alpha])
            continue
        mean = np.clip(mean, 0.2, None)
        mean = mean / mean.sum()
        wallet[idx] = rng.dirichlet(mean * ALPHA0[k], len(idx))
    # solo business owners differ a lot in how much of the card is "business"
    sbi = np.where(l1 == "SB")[0]
    wallet[sbi, CI["business_services"]] *= rng.uniform(0.3, 1.7, len(sbi))
    wallet[sbi] /= wallet[sbi].sum(1, keepdims=True)
    dm = l1 == "DORMANT"
    gm = np.clip(gen_mean, .2, None)
    wallet[dm] = rng.dirichlet(gm / gm.sum() * ALPHA0["DORMANT"], dm.sum())

    spend_mu = np.array([SPEND[k] for k in l1], float)
    txn_mu = np.array([TXNS[k] for k in l1], float)
    z1 = rng.normal(0, 1, P)
    z2 = 0.6 * z1 + 0.8 * rng.normal(0, 1, P)
    sig = np.select([l1 == "GEN", l1 == "CAMPUS", np.isin(l1, ["RW", "SB"]), l1 == "HH"],
                    [0.6, 0.5, 0.3, 0.25], 0.3)
    z2 = np.where(l1 == "GEN", 0.85 * z1 + 0.53 * z2 / 0.8 * 0.8, z2)
    annual = spend_mu * np.exp(sig * z1 - sig ** 2 / 2)
    annual_tx = txn_mu * np.exp(sig * 0.9 * z2 - (sig * 0.9) ** 2 / 2)
    annual[gig] = 15000 * np.sqrt(gig_k[gig]) * np.exp(0.25 * z1[gig])
    annual_tx[gig] = TXNS["GIG"] * gig_k[gig] * np.exp(0.15 * z2[gig])
    annual[camp] = 4500 * (0.6 + 0.8 * camp_c[camp]) * np.exp(0.3 * z1[camp])
    annual_tx[camp] = 280 * (0.75 + 0.5 * camp_c[camp]) * np.exp(0.25 * z2[camp])
    annual[l0 == "DISTRESSED"] *= 0.8

    base = annual[:, None] / 12 * SEASON[None, :] * np.exp(rng.normal(0, .18, (P, M)))
    catnoise = np.exp(rng.normal(0, .28, (P, M, C)) - .28 ** 2 / 2)
    mult = np.ones((P, M, C))
    # segment seasonality
    mult[camp, :, CI["education"]] *= EDU_SEASON[None, :]
    mult[:, 11, CI["retail_other"]] *= 1.8  # holiday shopping
    city = l1 == "CITY"
    for c in TRAVEL:
        mult[city, 5:8, c] *= 1.6
    # vacation trips (everyone but snowbirds / dormant / bonus): 0-3 trip months
    oos = np.zeros((P, M))
    dest = np.empty((P, M), dtype=object)
    for s in ("PA", "OH", "WV"):
        dest[home_state == s] = s
    base_oos = rng.beta(2, 40, P)
    base_oos[border] = rng.beta(6, 30, border.sum())
    oos[:] = np.clip(base_oos[:, None] + rng.normal(0, .015, (P, M)), 0, 1)
    foreign = np.clip(rng.beta(1, 150, (P, M)), 0, 1)
    ntrip = rng.poisson(0.6, P)
    trip_extra = np.zeros((P, M, C))
    TRIP_MIX = np.zeros(C)
    TRIP_MIX[[CI["airline"], CI["lodging"], CI["travel_other"], CI["dining"],
              CI["entertainment"]]] = [.30, .38, .10, .15, .07]
    ntrip[np.isin(l1, ["SNOW", "DORMANT", "BONUS", "RW"])] = 0
    for p in np.where(ntrip > 0)[0]:
        months = rng.choice(M, min(ntrip[p], 3), replace=False)
        for mo in months:
            winter = mo in WINTER
            d = rng.choice(TRIP_WINTER if winter else TRIP_SUMMER)
            oos[p, mo] = rng.uniform(.3, .75)
            if oos[p, mo] > .5:
                dest[p, mo] = d
            # a vacation adds its own spend on top of the usual month
            trip_extra[p, mo] = rng.uniform(400, 2000) * rng.dirichlet(TRIP_MIX * 40 + 1e-3)
            if rng.random() < .08:
                foreign[p, mo] = rng.uniform(.2, .5)
    # road warriors: business travel most months
    rw = np.where(l1 == "RW")[0]
    for p in rw:
        tm = rng.random(M) < 0.65
        for mo in range(M):
            if tm[mo]:
                oos[p, mo] = rng.uniform(.3, .7)
                if oos[p, mo] > .5:
                    dest[p, mo] = rng.choice(BIZ_TRAVEL)
                if rng.random() < .25:
                    foreign[p, mo] = rng.uniform(.15, .5)
            else:
                mult[p, mo, TRAVEL] *= 0.35
    # snowbirds: winter in FL/AZ
    sn = np.where(l1 == "SNOW")[0]
    sn_state = rng.choice(["FL", "AZ"], len(sn), p=[.75, .25])
    for j, p in enumerate(sn):
        for mo in range(M):
            if mo in WINTER:
                oos[p, mo] = rng.uniform(.55, .88)
                dest[p, mo] = sn_state[j]
            elif mo in (3, 10):
                oos[p, mo] = rng.uniform(.15, .45)
            else:
                oos[p, mo] = rng.beta(2, 35)
        mult[p, :, CI["health"]] *= 1.2

    # --- L2 events
    second_state = np.array([rng.choice(NEIGHBOR[s]) for s in home_state])
    baby_add = np.zeros((P, M))
    care_add = np.zeros((P, M))
    biz_add = np.zeros((P, M))
    # freelancers / side hustles: some business spend without being a business owner
    side = np.isin(l1, ["GEN", "CITY", "RW"]) & (rng.random(P) < .06)
    biz_add[side] = rng.uniform(20, 120, side.sum())[:, None] * np.exp(rng.normal(0, .3, (side.sum(), M)))
    for p in np.where(ev["new_parent"])[0]:
        t = t0["new_parent"][p]
        a = max(0, t - 2)
        mult[p, a:, CI["baby_kids"]] *= 8
        baby_add[p, a:] = rng.uniform(30, 120)  # diapers, gear, childcare deposits
        mult[p, t:, CI["health"]] *= 2
        mult[p, a:, CI["grocery"]] *= 1.3
        mult[p, a:, CI["wholesale_club"]] *= 1.5
        mult[p, t:, CI["dining"]] *= 0.6
        if l1[p] == "RW":
            mult[p, t:, TRAVEL] *= 0.3
            oos[p, t:] *= 0.4
    home_extra = np.zeros((P, M))
    for p in np.where(ev["new_homeowner"])[0]:
        t = t0["new_homeowner"][p]
        total = rng.uniform(2000, 6000)
        w = rng.dirichlet([3, 2.5, 1.5, 1])
        for j in range(4):
            if t + j < M:
                home_extra[p, t + j] = total * w[j]
        mult[p, t + 1:, CI["bills"]] *= 1.6
    # home projects by existing owners look like a move in the spend data
    reno = active & ~ev["new_homeowner"] & (rng.random(P) < .05)
    for p in np.where(reno)[0]:
        t = int(rng.integers(0, 11))
        n = int(rng.integers(1, 4))
        tot_r = rng.uniform(1500, 6000)
        w = rng.dirichlet(np.ones(n))
        for j in range(n):
            if t + j < M:
                home_extra[p, t + j] += tot_r * w[j]
    for p in np.where(ev["caregiver"])[0]:
        t = max(0, t0["caregiver"][p])
        mult[p, t:, CI["health"]] *= 2.5
        care_add[p, t:] = rng.uniform(40, 140)  # pharmacy and home-health bills for a parent
        mult[p, t:, CI["grocery"]] *= 1.15
        oos[p, t:] = rng.uniform(.15, .30, M - t)
    fad_mult = np.ones((P, M))
    for p in np.where(ev["fading"])[0]:
        t = t0["fading"][p]
        for mo in range(t, M):
            f = 1 - 0.8 * min(1.0, (mo - t + 1) / 3)
            mult[p, mo, HABITUAL] *= f
            fad_mult[p, mo] = f

    S = base[:, :, None] * wallet[:, None, :] * catnoise * mult  # $ person x month x cat
    S[:, :, CI["home"]] += home_extra
    S[:, :, CI["baby_kids"]] += baby_add
    S[:, :, CI["health"]] += care_add
    S[:, :, CI["business_services"]] += biz_add
    S += trip_extra * active[:, None, None] * (S.sum(2, keepdims=True) > 0)

    # bonus hunters: manufactured spend for ~4 months after open, then quiet
    bh = np.where(bonus)[0]
    for p in bh:
        o = b_open[p]
        heavy_total = rng.uniform(28000, 40000)
        for mo in range(M):
            if mo < o:
                S[p, mo] = 0
            elif mo <= o + 3:
                share = heavy_total / 4 * np.exp(rng.normal(0, .15))
                S[p, mo] = share * wallet[p] * catnoise[p, mo]
            else:
                S[p, mo] = rng.uniform(40, 160) * wallet[p] * catnoise[p, mo]

    # dormant: 60% no spend at all; the rest a few small months
    dmi = np.where(dm)[0]
    for p in dmi:
        if rng.random() < 0.6:
            S[p] = 0
        else:
            keep = rng.choice(M, rng.integers(1, 6), replace=False)
            z = np.zeros(M, bool)
            z[keep] = True
            S[p, ~z] = 0
            S[p, z] *= 12 / z.sum() * 0.5
    # accounts not yet open
    for p in np.where(open_idx > 0)[0]:
        S[p, :open_idx[p]] = 0
    # small category-months drop to zero (no purchase in that group that month)
    S[S < rng.exponential(8, S.shape)] = 0

    # transactions
    tot = S.sum(2)
    base_tot = (base * (tot > 0)).clip(1e-9)
    ratio = np.where(tot > 0, tot / np.where(base_tot > 0, base_tot, 1), 0)
    lam = annual_tx[:, None] / 12 * SEASON[None, :] ** 0.7 * np.clip(ratio, 0, 3) ** 0.6
    lam[ev["new_homeowner"][:, None] & (home_extra > 0)] += 3
    for p in bh:
        o = b_open[p]
        for mo in range(M):
            if mo < o:
                lam[p, mo] = 0
            elif mo <= o + 3:
                lam[p, mo] = S[p, mo].sum() / rng.uniform(120, 160)
            else:
                lam[p, mo] = rng.uniform(1, 3)
    for p in dmi:
        lam[p] = np.where(tot[p] > 0, rng.uniform(1, 4), 0)
    T = rng.poisson(np.clip(lam, 0, None))
    T = np.where(tot > 0, np.maximum(T, 1), 0)

    # round-amount purchases (exact multiples of $50)
    p_round = rng.beta(1.5, 40, P)
    sbm = l1 == "SB"
    p_round[sbm] = rng.beta(3, 18, sbm.sum())
    pr = np.repeat(p_round[:, None], M, 1)
    pr[:, 11] *= 1.8  # December gift cards
    pr = np.where(home_extra > 0, pr + .2, pr)
    for p in bh:
        hr = rng.uniform(.45, .85)
        o = b_open[p]
        for mo in range(M):
            pr[p, mo] = hr if o <= mo <= o + 3 else .15
    R = rng.binomial(T, np.clip(pr, 0, .95))
    # recurring payments
    rec_l = {"GEN": 4, "RW": 5, "SB": 7, "GIG": 5, "CAMPUS": 3, "SNOW": 5, "HH": 6,
             "CITY": 4, "DORMANT": 0.3, "BONUS": 0.5}
    rl = np.array([rec_l[k] for k in l1])[:, None] * np.ones((P, M))
    for p in np.where(ev["new_homeowner"])[0]:
        rl[p, t0["new_homeowner"][p] + 1:] += 2
    rl = rl * np.where(ev["fading"][:, None], fad_mult, 1)
    REC = np.minimum(rng.poisson(rl), T)
    wds_mu = {"GEN": .45, "RW": .55, "SB": .68, "GIG": .38, "CAMPUS": .30, "SNOW": .58,
              "HH": .42, "CITY": .33, "DORMANT": .45, "BONUS": .55}
    wds_p = np.array([wds_mu[k] for k in l1]) + np.where(age >= 65, .08, 0) + rng.normal(0, .06, P)
    WDS = np.clip(wds_p[:, None] + rng.normal(0, .05, (P, M)), .02, .98)

    # ------------------------------------------------------------------ accounts
    dual_w = np.zeros(P)
    dual_w[sbm] = 150 / sbm.sum()
    for k, n in {"RW": 25, "HH": 25, "GEN": 40}.items():
        m = (l1 == k)
        dual_w[m] = n / m.sum()
    dual_w = dual_w / dual_w.sum()
    dual = np.zeros(P, bool)
    dual[rng.choice(P, n_dual, replace=False, p=dual_w)] = True
    acct_person = np.concatenate([np.arange(P), np.where(dual)[0]])
    A = len(acct_person)
    is_second = np.r_[np.zeros(P, bool), np.ones(n_dual, bool)]
    frac = np.zeros((P, C))
    f = rng.uniform(.25, .5, P)
    frac[:] = f[:, None]
    frac[sbm, CI["business_services"]] = 0.8
    frac[~dual] = 0
    SA = np.where(is_second[:, None, None], S[acct_person] * frac[acct_person][:, None, :],
                  S[acct_person] * (1 - frac[acct_person])[:, None, :])
    fa = np.where(is_second, f[acct_person], 1 - f[acct_person] * dual[acct_person])
    TA = np.rint(T[acct_person] * fa[:, None]).astype(int)
    RA = np.minimum(np.rint(R[acct_person] * fa[:, None]).astype(int), TA)
    RECA = np.minimum(np.rint(REC[acct_person] * fa[:, None]).astype(int), TA)
    totA = SA.sum(2)
    TA = np.where(totA > 0, np.maximum(TA, 1), 0)
    # second accounts opened later
    second_open = np.full(A, -999)
    second_open[is_second] = np.maximum(open_idx[acct_person[is_second]],
                                        -rng.integers(0, 60, n_dual))

    # IDs (random, so no ordering leaks)
    cust_id = rng.choice(np.arange(1_000_000, 10_000_000), P, replace=False)
    acct_num = rng.choice(np.arange(0, 100_000_000), A, replace=False)
    acct_str = np.array([f"{a:08d}" for a in acct_num])
    acct_id = np.array(["KB-" + a for a in acct_str])

    # ------------------------------------------------------------------ credit fields
    fico_med = {"TRANSACTOR": 785, "LIGHT_REVOLVER": 745, "HEAVY_REVOLVER": 670,
                "DORMANT": 730, "DISTRESSED": 575}
    fico = np.array([fico_med[t] for t in l0], float) + np.clip((age - 46) * 1.2, -30, 30) \
        + rng.normal(0, 48, P)
    fico[camp] = 640 + 60 * camp_c[camp] + rng.normal(0, 14, camp.sum())
    fico = np.clip(np.round(fico), 300, 850).astype(int)
    no_score = rng.random(P) < np.where(camp, .35 * (1.3 - camp_c), np.where(age < 25, .12, .012))
    fico_out = np.where(no_score, 999, fico)

    util_p = {"TRANSACTOR": (1.2, 20), "LIGHT_REVOLVER": (2.5, 10), "HEAVY_REVOLVER": (7, 5),
              "DORMANT": (.5, 30), "DISTRESSED": (18, 1.6)}
    util = np.array([rng.beta(*util_p[t]) for t in l0])
    mrev = np.zeros(P, int)
    mrev[l0 == "LIGHT_REVOLVER"] = rng.integers(1, 6, (l0 == "LIGHT_REVOLVER").sum())
    mrev[l0 == "HEAVY_REVOLVER"] = rng.integers(7, 13, (l0 == "HEAVY_REVOLVER").sum())
    mrev[l0 == "DISTRESSED"] = 12
    tr = (l0 == "TRANSACTOR") & (rng.random(P) < .05)
    mrev[tr] = 1

    score = np.log(income) + 0.6 * np.log(annual + 500) + 0.004 * (fico - 700) \
        + rng.normal(0, .35, P)
    score[camp] = -99
    # tiers ~55/32/10/3 overall; campus all Spark
    n_sp = int(.55 * P) - camp.sum()
    order = np.argsort(score[~camp])
    tier = np.empty(P, dtype=object)
    nc = np.where(~camp)[0][order]
    cuts = np.cumsum([n_sp, int(.32 * P), int(.10 * P)])
    tier[nc[:cuts[0]]] = "Spark"
    tier[nc[cuts[0]:cuts[1]]] = "Core"
    tier[nc[cuts[1]:cuts[2]]] = "Summit"
    tier[nc[cuts[2]:]] = "Apex"
    tier[camp] = "Spark"
    lim_med = {"Spark": 3000, "Core": 9000, "Summit": 20000, "Apex": 38000}
    limit = np.array([lim_med[t] for t in tier]) * np.exp(rng.normal(0, .35, P))
    limit[fico < 620] *= 0.6
    limit[l0 == "DISTRESSED"] *= 0.6
    limit[camp] = 500 + 1500 * camp_c[camp] + rng.normal(0, 150, camp.sum())
    limit = np.clip(np.round(limit, -2), 300, None)

    cash_adv = np.zeros(P)
    m = l0 == "DISTRESSED"
    cash_adv[m] = np.where(rng.random(m.sum()) < .9, rng.uniform(600, 5000, m.sum()), 0)
    m = gig & (rng.random(P) < .25)
    cash_adv[m] = rng.uniform(100, 800, m.sum())
    m = (l0 == "HEAVY_REVOLVER") & (rng.random(P) < .10)
    cash_adv[m] = rng.uniform(100, 1500, m.sum())
    m = (cash_adv == 0) & (rng.random(P) < .02)
    cash_adv[m] = rng.uniform(50, 500, m.sum())
    cash_adv = np.round(cash_adv)
    minpay = np.zeros(P, int)
    minpay[l0 == "DISTRESSED"] = rng.integers(6, 13, (l0 == "DISTRESSED").sum())
    minpay[l0 == "HEAVY_REVOLVER"] = rng.integers(0, 7, (l0 == "HEAVY_REVOLVER").sum())
    minpay[l0 == "LIGHT_REVOLVER"] = rng.integers(0, 2, (l0 == "LIGHT_REVOLVER").sum())
    late_l = {"TRANSACTOR": .03, "LIGHT_REVOLVER": .15, "HEAVY_REVOLVER": .5, "DORMANT": .05,
              "DISTRESSED": 3}
    lates = rng.poisson([late_l[t] for t in l0])
    autopay_p = {"TRANSACTOR": .7, "LIGHT_REVOLVER": .4, "HEAVY_REVOLVER": .2, "DORMANT": .3,
                 "DISTRESSED": .05}
    autopay = np.where(rng.random(P) < [autopay_p[t] for t in l0], "Y", "N")

    # dependents (as of account open: stale for new parents)
    dep_l = np.where(l1 == "HH", 0, np.where((age >= 28) & (age <= 55), 0.9, 0.25))
    dependents = rng.poisson(dep_l)
    hh = l1 == "HH"
    dependents[hh] = rng.choice([1, 2, 3, 4], hh.sum(), p=[.3, .4, .22, .08])
    dependents[camp] = 0
    dependents[ev["new_parent"]] = np.where(rng.random(ev["new_parent"].sum()) < .6, 0,
                                            dependents[ev["new_parent"]])
    cgm = ev["caregiver"]
    dependents[cgm] = np.maximum(dependents[cgm], 1)
    dependents = np.clip(dependents, 0, 5)

    # education follows age and income
    escore = np.log(income) + rng.normal(0, .45, P)
    edu = np.empty(P, dtype=object)
    cut = np.quantile(escore, np.cumsum([.06, .25, .18, .10, .26]))
    lvl = np.searchsorted(cut, escore)
    edu[:] = np.array(EDU_LEVELS)[lvl]
    m = (age < 23) & ~camp
    edu[m] = rng.choice(["High School", "Some College"], m.sum(), p=[.6, .4])
    edu[camp] = rng.choice(["High School", "Some College", "Associate"], camp.sum(),
                           p=[.2, .7, .1])
    edu[rng.random(P) < .06] = "Unknown"
    edu_raw = edu.copy()
    for lv, vs in EDU_VARIANTS.items():
        idx = np.where(edu == lv)[0]
        swap = idx[rng.random(len(idx)) < .22]
        edu_raw[swap] = rng.choice(vs, len(swap))

    band_idx = np.searchsorted([40, 60, 80, 120], income, side="right")
    income_band = np.array(INCOME_BANDS)[band_idx].astype(object)
    income_band[rng.random(P) < .07] = "Unknown"
    pre2019 = mob >= 96
    legacy = pre2019 & (rng.random(P) < min(1, .08 / max(pre2019.mean(), 1e-9)))
    income_band[legacy & (income_band != "Unknown")] = \
        (band_idx[legacy & (income_band != "Unknown")] + 1).astype(str)

    # attrition
    p_att = np.array([{"TRANSACTOR": .06, "LIGHT_REVOLVER": .07, "HEAVY_REVOLVER": .09,
                       "DORMANT": .30, "DISTRESSED": .15}[t] for t in l0])
    low_use = ~np.isin(l1, ["DORMANT", "BONUS"])
    p_att[low_use] *= np.clip((annual[low_use] / 9000) ** -1.0, 0.45, 3.5)  # low use -> churn
    p_att[ev["fading"]] = .55
    p_att[bonus] = .20
    p_att[camp] = .09
    attrited = (rng.random(P) < p_att).astype(int)

    # ------------------------------------------------------------------ Source A rows
    q1 = SA[:, 0:3].sum((1, 2))
    q4 = SA[:, 9:12].sum((1, 2))
    cq1 = TA[:, 0:3].sum(1)
    cq4 = TA[:, 9:12].sum(1)
    open_a = np.where(is_second, second_open, open_idx[acct_person])
    mob_a = np.where(is_second, 12 - second_open, mob[acct_person])
    mob_a = np.maximum(mob_a, 1)
    months_open = np.clip(12 - np.maximum(open_a, 0), 0, 12)
    inactive = np.array([((totA[i, max(open_a[i], 0):] == 0).sum()) for i in range(A)])
    pa = acct_person
    a_limit = np.where(is_second, np.round(limit[pa] * rng.uniform(.4, 1.0, A), -2), limit[pa])
    a_util = np.clip(util[pa] * np.exp(rng.normal(0, .1, A)), 0, 1)
    a_bal = np.round(a_util * a_limit)
    otb = np.round(a_limit - a_bal + rng.normal(0, .02, A) * a_limit)
    mob_out = mob_a.copy()
    migrated = (rng.random(A) < .05) & (mob_a > 13)
    mob_out[migrated] = 36  # T12
    fico_band = np.select([fico_out == 999, fico_out < 580, fico_out < 670, fico_out < 740,
                           fico_out < 800], ["No Score", "Poor", "Fair", "Good", "Very Good"],
                          "Exceptional")
    acc = pd.DataFrame({
        "acct_id": acct_id, "cust_id": cust_id[pa], "customer_age": age[pa],
        "gender": gender[pa], "education_raw": edu_raw[pa], "income_band": income_band[pa],
        "dependents": dependents[pa], "card_tier": tier[pa], "months_on_book": mob_out,
        "relationship_count": np.clip(1 + rng.poisson(1.2, A) + sbm[pa], 1, 6),
        "credit_limit": a_limit.astype(int), "avg_revolving_bal": a_bal.astype(int),
        "avg_open_to_buy": otb.astype(int), "avg_utilization": np.round(a_util, 3),
        "months_revolved_12m": mrev[pa],
        "total_trans_amt_12m": np.round(totA.sum(1)).astype(int),
        "total_trans_ct_12m": TA.sum(1),
        "amt_chng_q4_q1": np.where(q1 > 0, np.round(q4 / np.where(q1 > 0, q1, 1), 3), np.nan),
        "ct_chng_q4_q1": np.where(cq1 > 0, np.round(cq4 / np.where(cq1 > 0, cq1, 1), 3), np.nan),
        "months_inactive_12m": inactive,
        "contacts_12m": np.clip(rng.poisson(2, A) + ev["fading"][pa], 0, 6),
        "cash_advance_amt_12m": np.where(is_second, 0, cash_adv[pa]).astype(int),
        "min_pay_only_months_12m": minpay[pa], "late_payments_12m": lates[pa],
        "autopay": autopay[pa], "fico_score": fico_out[pa], "fico_band": fico_band[pa],
        "home_state": home_state[pa], "attrited_flag": attrited[pa],
    })
    acc = acc.sample(frac=1, random_state=shuffle_seed()).reset_index(drop=True)

    # ------------------------------------------------------------------ Source B batches
    out_data = os.path.join(output, "data")
    os.makedirs(os.path.join(out_data, "parallax"), exist_ok=True)
    cents = np.rint(SA * 100).astype(np.int64)
    OOS_A = oos[pa]
    FOR_A = foreign[pa]
    DEST_A = dest[pa]
    WDS_A = WDS[pa]
    june_dupes = set()
    b_rows_total = 0
    for mo in range(M):
        have = np.where(totA[:, mo] > 0)[0]
        tot_c = cents[have, mo].sum(1)
        df = pd.DataFrame({"acct_ref": acct_str[have], "stmt_month": MONTHS[mo]})
        for j, c in enumerate(CATS):
            df["spend_cents_" + c] = cents[have, mo, j]
        df["txn_ct"] = TA[have, mo]
        df["foreign_spend_cents"] = np.rint(tot_c * FOR_A[have, mo]).astype(np.int64)
        df["out_of_state_spend_cents"] = np.rint(tot_c * OOS_A[have, mo]).astype(np.int64)
        df["top_merchant_state"] = DEST_A[have, mo]
        df["round_amt_txn_ct"] = RA[have, mo]
        df["recurring_txn_ct"] = RECA[have, mo]
        df["weekday_daytime_share"] = np.round(WDS_A[have, mo], 2)
        df = df.sample(frac=1, random_state=shuffle_seed(mo)).reset_index(drop=True)
        if mo in (2, 3):  # T2: Excel export dropped leading zeros
            df["acct_ref"] = df["acct_ref"].astype(int).astype(str)
        if mo == 5:  # T6: part of June re-sent
            dup = df.sample(frac=.15, random_state=shuffle_seed(99))
            june_dupes = set(dup["acct_ref"])
            df = pd.concat([df, dup], ignore_index=True)
        if mo >= 6:  # T7: schema drift
            df = df.rename(columns={"spend_cents_rideshare_transit":
                                    "spend_cents_ground_transport"})
        if mo == 7:  # T4: August re-sent in dollars
            for col in [c for c in df.columns if c.endswith("_cents") or "_cents_" in c]:
                df[col] = np.round(df[col] / 100, 2)
        if mo == 9:  # T5: month format
            df["stmt_month"] = "Oct-26"
        b_rows_total += len(df)
        df.to_csv(os.path.join(out_data, "parallax", f"parallax_{MONTHS[mo]}.csv"), index=False)

    # ------------------------------------------------------------------ Source C
    p_match = np.where(camp, .30, np.where(age < 26, .62, .86))
    p_match[bonus] = .80
    matched = rng.random(P) < p_match
    zip3 = np.array([rng.choice(URBAN_ZIP3[s]) if (l1[i] == "CITY" and rng.random() < .8) or
                     rng.random() < .25 else rng.choice(STATE_ZIP3[s])
                     for i, s in enumerate(home_state)])
    mover = ev["new_homeowner"] | (rng.random(P) < .06)
    zip3_dec = zip3.copy()
    mv = np.where(mover & (rng.random(P) < .5))[0]
    zip3_dec[mv] = [rng.choice(STATE_ZIP3[home_state[i]]) for i in mv]
    mv_month = np.where(ev["new_homeowner"], np.clip(t0["new_homeowner"] + rng.integers(-1, 2, P),
                                                     0, 11), rng.integers(0, 12, P))
    old_move = rng.random(P) < .5
    partner = (rng.random(P) < np.where((age >= 27) & ~camp, .6, .15)).astype(int)
    hh_jan = 1 + partner + dependents + (rng.random(P) < .05)
    hh_dec = hh_jan.copy()
    npc = ev["new_parent"] & (rng.random(P) < .75)
    hh_dec[npc] += 1
    noise = ~ev["new_parent"] & (rng.random(P) < .05)
    hh_dec[noise] += rng.choice([-1, 1], noise.sum())
    hh_dec = np.maximum(hh_dec, 1)
    own_p = np.clip(0.15 + 0.012 * (age - 22) + 0.002 * (income - 60), .05, .9)
    own_p[camp] = .02
    owner = rng.random(P) < own_p
    owner[ev["new_homeowner"]] = False
    mort = owner & (rng.random(P) < np.where(age < 65, .8, .35))
    mort_date = np.array([f"{2026 - int(rng.integers(1, 25))}-{int(rng.integers(1, 13)):02d}-01"
                          for _ in range(P)], dtype=object)
    refi = mort & (rng.random(P) < .07)
    refi_month = rng.integers(0, 12, P)
    nh_caught = ev["new_homeowner"] & (rng.random(P) < .80)
    auto_loan = rng.random(P) < np.where(gig, .6, np.where(age < 25, .15, .35))
    stud_loan = rng.random(P) < np.where(camp, .65, np.where(age < 35, .30, .07))
    trade = np.where(camp, rng.integers(1, 4, P), np.where(age < 25, rng.integers(2, 6, P),
                                                           rng.integers(3, 16, P)))
    oldest = np.where(camp, rng.integers(6, 49, P),
                      np.clip((age - 18) * 12 * rng.uniform(.4, .95, P), 6, None).astype(int))
    inq = rng.poisson(np.where(bonus, 4, np.where(ev["new_homeowner"], 2.2,
                                                  np.where(camp, 1.4, .6))))
    inq = inq + newacct
    rev_util = np.clip(util * 100 + rng.normal(0, 8, P), 0, 100).round(0)
    biz = np.where(rng.random(P) < np.where(sbm, .70, np.where(gig, .12, .025)), "Y", "N") \
        .astype(object)
    biz[rng.random(P) < .10] = ""
    checking = rng.random(P) < .55
    cad = np.empty(P, dtype=object)
    retiree = (age >= 65) | (l1 == "SNOW")
    for i in range(P):
        if gig[i]:
            pr_ = {"weekly": .45, "irregular": .40, "biweekly": .15}
        elif sbm[i]:
            pr_ = {"irregular": .45, "monthly": .25, "biweekly": .2, "weekly": .1}
        elif camp[i]:
            pr_ = {"irregular": .30, "biweekly": .40, "none": .20, "weekly": .10}
        elif retiree[i]:
            pr_ = {"monthly": .85, "irregular": .05, "none": .10}
        else:
            pr_ = {"biweekly": .55, "semimonthly": .25, "monthly": .12, "weekly": .05,
                   "irregular": .03}
        cad[i] = rng.choice(list(pr_), p=np.array(list(pr_.values())) / sum(pr_.values()))
    cv = np.where(gig, rng.uniform(.5, 1.2, P), np.where(sbm, rng.uniform(.4, 1.0, P),
                  np.where(camp, rng.uniform(.4, .9, P), rng.uniform(.05, .3, P))))
    cv[cad == "irregular"] = np.maximum(cv[cad == "irregular"], rng.uniform(.4, .9, P)[cad == "irregular"])
    gov = rng.random(P) < np.where(l1 == "SNOW", .92, np.where(age >= 65, .85,
                                   np.where(age >= 62, .3, .02)))
    homeowner_out = np.where(owner, "Y", "N").astype(object)
    homeowner_out[rng.random(P) < .08] = "U"

    rows = []
    mi = np.where(matched)[0]
    inc_monthly = rng.random(2 * P) < .04  # T17
    for i in mi:
        for snap in (0, 1):
            nh_now = snap == 1 and nh_caught[i]
            if nh_now:
                mo_ = f"2026-{t0['new_homeowner'][i] + 1:02d}-{int(rng.integers(1, 28)):02d}"
                m_open, m_date, own = "Y", mo_, "Y"
            else:
                m_open = "Y" if mort[i] else "N"
                m_date = mort_date[i] if mort[i] else ""
                if snap == 1 and refi[i]:
                    m_date = f"2026-{refi_month[i] + 1:02d}-{int(rng.integers(1, 28)):02d}"
                own = homeowner_out[i]
            if snap == 0:
                addr = (f"{2025 - int(rng.integers(0, 8))}-{int(rng.integers(1, 13)):02d}-15"
                        if old_move[i] else "")
            else:
                addr = (f"2026-{mv_month[i] + 1:02d}-{int(rng.integers(1, 28)):02d}"
                        if mover[i] and (ev["new_homeowner"][i] or rng.random() < .9)
                        else (f"{2025 - int(rng.integers(0, 8))}-{int(rng.integers(1, 13)):02d}-15"
                              if old_move[i] else ""))
            inc_k = round(float(income[i] * np.exp(rng.normal(0, .08))), 1)
            if inc_monthly[2 * i + snap]:
                inc_k = round(inc_k / 12, 2)
            rows.append({
                "person_key": f"C{cust_id[i]}",
                "snapshot_date": "2026-01-15" if snap == 0 else "12/01/2026",
                "home_zip3": zip3[i] if snap == 0 else zip3_dec[i],
                "address_change_date": addr,
                "household_size_est": hh_jan[i] if snap == 0 else hh_dec[i],
                "homeowner": own, "mortgage_open": m_open, "mortgage_open_date": m_date,
                "auto_loan_open": "Y" if auto_loan[i] else "N",
                "student_loan_open": "Y" if stud_loan[i] else "N",
                "tradelines_open": int(trade[i] + (snap == 1 and nh_now)),
                "oldest_tradeline_months": int(oldest[i] + 11 * snap),
                "inquiries_6m": int(inq[i] if snap == 1 else rng.poisson(.6)),
                "revolving_util_all_issuers": rev_util[i],
                "est_income_k": inc_k,
                "business_entity_flag": biz[i],
                "checking_with_kestrel": "Y" if checking[i] else "N",
                "deposit_cadence": cad[i] if (snap == 1 and checking[i]) else "",
                "deposit_amount_cv": round(float(cv[i]), 2) if (snap == 1 and checking[i]) else "",
                "gov_benefit_deposit": ("Y" if gov[i] else "N") if (snap == 1 and checking[i]) else "",
            })
    c360 = pd.DataFrame(rows).sample(frac=1, random_state=shuffle_seed(7)).reset_index(drop=True)

    # ------------------------------------------------------------------ profit + answer key
    spend_p = S.sum((1, 2))
    tx_p = T.sum(1)
    inter = (S.sum(1) * INTERCHANGE[None, :]).sum(1)
    inter[bonus] = 0.015 * spend_p[bonus]
    apr = np.clip(20 - (fico - 600) / 250 * 4, 16, 20) / 100
    bal_p = util * limit
    interest = apr * bal_p * mrev / 12
    rewards = np.where(bonus, 0.02 * spend_p + 500, 0.015 * spend_p)
    loss = np.array([LOSS_RATE[t] for t in l0]) * bal_p
    n_acc = 1 + dual
    profit = inter + 0.25 * tx_p + interest + 0.05 * cash_adv - rewards - loss - 40 * n_acc

    # naive tier: scaled k-means k=3 on Source A amount + count (per account)
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler
    Xn = StandardScaler().fit_transform(acc[["total_trans_amt_12m", "total_trans_ct_12m"]])
    km = KMeans(3, n_init=10, random_state=0).fit(Xn)
    lab = km.labels_
    rank = np.argsort(np.argsort([acc["total_trans_amt_12m"][lab == k].mean() for k in range(3)]))
    tier_name = np.array(["Low", "Everyday", "Premium"])[rank[lab]]
    acct_tier = dict(zip(acc["acct_id"], tier_name))
    acct_amt = dict(zip(acc["acct_id"], acc["total_trans_amt_12m"]))

    acct_ids_p = [[] for _ in range(P)]
    for a in range(A):
        acct_ids_p[pa[a]].append(acct_id[a])
    naive_tier = []
    for p in range(P):
        best = max(acct_ids_p[p], key=lambda a: acct_amt[a])
        naive_tier.append(acct_tier[best])

    def t0s(k):
        return [f"{2026 + (t // 12) if t >= 0 else 2025}-{(t % 12) + 1:02d}" if ev[k][i] else ""
                for i, t in enumerate(t0[k])]

    a_lead = {}
    for a in range(A):
        if acct_str[a].startswith("0"):
            a_lead[pa[a]] = True
    dup_p = set()
    for a in range(A):
        if acct_str[a] in june_dupes:
            dup_p.add(pa[a])
    tot_p_m = np.zeros((P, M))
    np.add.at(tot_p_m, pa, totA)
    open_mask = np.arange(M)[None, :] >= np.maximum(open_idx, 0)[:, None]
    has_missing = ((tot_p_m == 0) & open_mask).any(1)
    legacy_p = np.isin(income_band, ["1", "2", "3", "4", "5"])
    edu_bad_p = ~np.isin(edu_raw, EDU_LEVELS + ["Unknown"])
    mig_p = np.zeros(P, bool)
    mig_p[pa[migrated]] = True
    traps = []
    for p in range(P):
        t = []
        if dual[p]: t.append("T1")
        if a_lead.get(p): t.append("T2")
        if p in dup_p: t.append("T6")
        if has_missing[p]: t.append("T8")
        if legacy_p[p]: t.append("T10")
        if edu_bad_p[p]: t.append("T11")
        if mig_p[p]: t.append("T12")
        if fico_out[p] == 999: t.append("T16")
        if not matched[p]: t.append("T18")
        traps.append("|".join(t))

    key = pd.DataFrame({
        "cust_id": cust_id, "acct_ids": ["|".join(a) for a in acct_ids_p], "l0": l0, "l1": l1,
        "l1_name": [L1_NAMES[k] for k in l1],
        "ev_new_parent": ev["new_parent"].astype(int), "ev_new_parent_t0": t0s("new_parent"),
        "ev_new_homeowner": ev["new_homeowner"].astype(int),
        "ev_new_homeowner_t0": t0s("new_homeowner"),
        "ev_fading": ev["fading"].astype(int), "ev_fading_t0": t0s("fading"),
        "ev_caregiver": ev["caregiver"].astype(int), "ev_caregiver_t0": t0s("caregiver"),
        "l3_bonus_hunter": bonus.astype(int), "true_profit_12m": np.round(profit, 2),
        "p_attrite": p_att, "attrited_flag": attrited, "naive_tier": naive_tier,
        "c360_matched": matched.astype(int), "traps_touching": traps,
    }).sort_values("cust_id").reset_index(drop=True)

    # ------------------------------------------------------------------ write
    acc.to_csv(os.path.join(out_data, "kestrel_accounts_2026.csv"), index=False)
    c360.to_csv(os.path.join(out_data, "kestrel_c360_snapshots.csv"), index=False)
    os.makedirs(os.path.join(output, "instructor"), mode=0o700, exist_ok=True)
    kname = "answer_key.csv" if variant == "A" else f"answer_key_{variant}.csv"
    key.to_csv(os.path.join(output, "instructor", kname), index=False)
    write_dictionary(os.path.join(out_data, "DATA_DICTIONARY.md"))
    if not quiet:
        print(f"variant {variant} seed {seed}: {P} people, {A} accounts, "
              f"{b_rows_total} merchant-feed rows, {len(c360)} C360 rows "
              f"({matched.mean():.1%} matched)")
        print(key.groupby("l1")["true_profit_12m"].agg(["size", "mean"]).round(0).to_string())
        print("naive tiers:", pd.Series(naive_tier).value_counts(normalize=True).round(3).to_dict())
        print("attrition:", round(attrited.mean(), 3), " median age:", np.median(age))
    return key


DICTIONARY = """# Kestrel Bank card portfolio: data dictionary

Three files from three different teams. They were never designed to be used
together. Column meanings and units are as the source teams describe them.

![How the files connect](data_files.png)

| File | Source | Grain | Rows (approx.) |
|---|---|---|---|
| `kestrel_accounts_2026.csv` | Kestrel card platform | one row per card **account** | 12,240 |
| `parallax/parallax_2026-01.csv` ... `parallax_2026-12.csv` | Parallax Merchant Insights (merchant feed vendor) | one row per account per statement month, only accounts with spend that month | ~11,000 per file |
| `kestrel_c360_snapshots.csv` | Kestrel Customer 360 (CRM) + Wrenfield Data Partners (bureau and lifestage append) | one row per **person** per snapshot (January and December 2026) | ~19,000 |

Period covered: January to December 2026.

## A. `kestrel_accounts_2026.csv` (Kestrel card platform)

| Column | Meaning |
|---|---|
| `acct_id` | Card account number, `KB-` followed by 8 digits |
| `cust_id` | Customer (person) number, 7 digits |
| `customer_age` | Age in years at 31 Dec 2026 |
| `gender` | F / M / X (self-reported) |
| `education_raw` | Highest education, as typed at application |
| `income_band` | Annual household income band at application (see codebook below) |
| `dependents` | Number of dependents reported at application |
| `card_tier` | Spark (starter), Core, Summit, Apex |
| `months_on_book` | Months since the account was opened |
| `relationship_count` | Number of Kestrel products held |
| `credit_limit` | Credit limit, USD |
| `avg_revolving_bal` | Average balance carried month to month in 2026, USD |
| `avg_open_to_buy` | Average available credit in 2026, USD |
| `avg_utilization` | Average balance / limit in 2026 (ratio) |
| `months_revolved_12m` | Months in 2026 where a balance was carried past the due date |
| `total_trans_amt_12m` | Total purchase amount in 2026, USD |
| `total_trans_ct_12m` | Number of purchases in 2026 |
| `amt_chng_q4_q1` | Purchase amount in Q4 2026 divided by Q1 2026 (blank if no Q1 spend) |
| `ct_chng_q4_q1` | Purchase count in Q4 2026 divided by Q1 2026 (blank if no Q1 purchases) |
| `months_inactive_12m` | Months in 2026 with no purchases |
| `contacts_12m` | Customer contacts with the call center in 2026 |
| `cash_advance_amt_12m` | Cash advances in 2026, USD |
| `min_pay_only_months_12m` | Months in 2026 where only the minimum payment was made |
| `late_payments_12m` | Late payments in 2026 |
| `autopay` | Y / N |
| `fico_score` | FICO score at December 2026 |
| `fico_band` | FICO band at December 2026 |
| `home_state` | Billing state |
| `attrited_flag` | 1 = account closed by 31 Dec 2026 |

**Income band codebook.** Accounts opened on the old platform carry numeric codes.

| Code | Band |
|---|---|
| 1 | <$40K |
| 2 | $40K-$60K |
| 3 | $60K-$80K |
| 4 | $80K-$120K |
| 5 | $120K+ |

## B. Parallax merchant feed (`parallax/parallax_2026-MM.csv`)

| Column | Meaning |
|---|---|
| `acct_ref` | Kestrel account number (8 digits, without the `KB-` prefix) |
| `stmt_month` | Statement month |
| `spend_cents_<group>` | Purchase amount in the merchant group that month, **in cents** (18 groups below) |
| `txn_ct` | Number of purchases that month, all groups |
| `foreign_spend_cents` | Purchases with a merchant outside the US, cents |
| `out_of_state_spend_cents` | Purchases with a merchant outside the account's home state, cents |
| `top_merchant_state` | State with the most purchase amount that month |
| `round_amt_txn_ct` | Purchases that were an exact multiple of $50 |
| `recurring_txn_ct` | Purchases at the same merchant within 5% of the prior month's amount |
| `weekday_daytime_share` | Share of the month's purchase amount made Monday-Friday, 9am-5pm |

**Merchant groups** (Parallax groups merchant category codes into 18 groups):

| Group | Includes |
|---|---|
| airline | airlines |
| lodging | hotels, motels, resorts, short-term rentals |
| travel_other | car rental, travel agencies, cruise lines |
| dining | restaurants, fast food, bars, coffee |
| entertainment | movies, events, recreation, streaming events |
| grocery | supermarkets, convenience stores |
| wholesale_club | warehouse clubs |
| fuel | gas stations, EV charging |
| auto_service | repair, parts, car wash, tolls, parking |
| rideshare_transit | rideshare, taxis, transit, parking apps |
| home | home improvement, furniture, appliances, contractors |
| bills | utilities, telecom, insurance |
| digital | app stores, streaming, software subscriptions |
| education | tuition, books, school supplies |
| baby_kids | baby and children's stores, childcare |
| health | pharmacy, doctors, dentists, home health |
| business_services | office supply, B2B software, advertising, shipping |
| retail_other | department stores, clothing, general merchandise, online retail |

## C. Customer 360 extract (`kestrel_c360_snapshots.csv`)

| Column | Meaning |
|---|---|
| `person_key` | `C` followed by the 7-digit Kestrel customer number |
| `snapshot_date` | Date the snapshot was taken |
| `home_zip3` | First 3 digits of home ZIP code |
| `address_change_date` | Date of the most recent address change on file |
| `household_size_est` | Estimated household size (vendor model) |
| `homeowner` | Y / N / U (unknown) |
| `mortgage_open` | Any open mortgage on the credit file, Y / N |
| `mortgage_open_date` | Open date of the most recent mortgage on file |
| `auto_loan_open`, `student_loan_open` | Y / N |
| `tradelines_open` | Open credit accounts at all lenders |
| `oldest_tradeline_months` | Age of the oldest credit account, months |
| `inquiries_6m` | Credit inquiries in the last 6 months |
| `revolving_util_all_issuers` | Revolving balance / limit across all card issuers, percent |
| `est_income_k` | Modeled annual income, USD thousands |
| `business_entity_flag` | Y = an LLC or DBA registration matched by name and address |
| `checking_with_kestrel` | Y / N |
| `deposit_cadence` | How often deposits arrive in the Kestrel checking account (December snapshot) |
| `deposit_amount_cv` | Variation in deposit amounts (standard deviation / mean, December snapshot) |
| `gov_benefit_deposit` | Y = a government benefit deposit (e.g. Social Security) arrives each month |

Not every Kestrel customer has a Customer 360 record.
"""


def write_dictionary(path):
    with open(path, "w") as fh:
        fh.write(DICTIONARY)


def graded_release(output: Path) -> None:
    """Create a new private release outside the public repository."""
    output = output.resolve()
    repo = Path(SEG).parent.resolve()
    if output == repo or repo in output.parents:
        raise ValueError("Put graded releases outside this repository.")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seed = secrets.randbits(128)
    generate(seed, quiet=True, output=output)
    (output / "instructor" / "seed.txt").write_text(f"{seed}\n", encoding="utf-8")
    print("Generated student data and private instructor materials in separate folders.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--seed", type=int, default=20260)
    ap.add_argument("--variant", choices=("A", "B", "C", "D", "E", "F"), default="A")
    ap.add_argument("--new-graded-release", type=Path, metavar="DIRECTORY")
    ap.add_argument("--output", type=Path, help="Output directory for a practice variant.")
    a = ap.parse_args()
    if a.new_graded_release:
        if a.output or a.seed != 20260 or a.variant != "A":
            ap.error("A new graded release chooses its own private seed and variant.")
        graded_release(a.new_graded_release)
    else:
        if (a.variant != "A" or a.seed != 20260) and not a.output:
            ap.error("Specify --output for variants so the published practice files stay intact.")
        generate(a.seed, a.variant, output=a.output or SEG)
