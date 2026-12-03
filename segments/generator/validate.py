#!/usr/bin/env python
"""
Hidden Wallets (Clustering V2): validator for the generated data.
=================================================================

Reads the three student files exactly as a student would, cleans and merges
them, runs the difficulty-ladder pipelines from SPEC.md section 5 and scores
them against the hidden answer key.

    /opt/anaconda3/bin/python segments/generator/validate.py            # variant A
    /opt/anaconda3/bin/python segments/generator/validate.py --no-figs  # metrics only

Checks
  (a) NAIVE: Source A only, scaled amount + count, k-means with k from
      elbow/silhouette. Should reproduce the boring Low / Everyday / Premium tiers.
  (b) ADVANCED: correct merge + cleaning + engineered features, then
      HDBSCAN (small dense groups) -> GMM chosen by BIC (lifestyles) ->
      GMM on life-event deltas -> Ward sub-split of the family cluster.
      Per-segment precision / recall / F1, ARI and AMI.
  (c) LEAKAGE: IDs and row order carry no segment signal; no single raw column
      recovers a hidden segment by itself.
  (d) FIGURES in generator/figures/ and metrics in generator/validation_results.json.

Segment recall (SPEC 5) = recall of the best-matching cluster whose precision is
at least 0.5 (so one giant cluster earns nothing).
"""
import argparse
import glob
import json
import os
import warnings

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "4")  # avoid thread thrashing on busy machines

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_mutual_info_score as AMI
from sklearn.metrics import adjusted_rand_score as ARI
from sklearn.metrics import silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.dirname(HERE)
DATA = os.path.join(SEG, "data")
FIG = os.path.join(HERE, "figures")
CATS = ["airline", "lodging", "travel_other", "dining", "entertainment", "grocery",
        "wholesale_club", "fuel", "auto_service", "rideshare_transit", "home", "bills",
        "digital", "education", "baby_kids", "health", "business_services", "retail_other"]
L1_SEGS = ["RW", "SB", "GIG", "CAMPUS", "SNOW", "HH", "CITY"]
EVENTS = ["ev_new_parent", "ev_new_homeowner", "ev_fading", "ev_caregiver"]
NICE = {"RW": "Road Warriors", "SB": "Solo Business", "GIG": "Gig Drivers",
        "CAMPUS": "Campus Starters", "SNOW": "Snowbirds", "HH": "Household Anchors",
        "CITY": "City Socials", "BONUS": "Bonus Hunters", "ev_new_parent": "New Parent",
        "ev_new_homeowner": "New Homeowner", "ev_fading": "Fading Wallet",
        "ev_caregiver": "Caregivers", "GEN": "Generalists", "DORMANT": "Dormant"}
SEED = 0
URBAN_ZIP3 = ["152", "191", "441", "432", "253"]  # Pittsburgh, Philadelphia, Cleveland, Columbus, Charleston


# =============================================================== scoring helpers
def seg_scores(labels, truth_bool):
    """best cluster: recall with precision >= .5, plus best F1 over clusters."""
    labels = np.asarray(labels)
    t = np.asarray(truth_bool, bool)
    best_r, best_f1, best_p = 0.0, 0.0, 0.0
    n_t = t.sum()
    for k in np.unique(labels):
        m = labels == k
        tp = (m & t).sum()
        if tp == 0:
            continue
        prec, rec = tp / m.sum(), tp / n_t
        f1 = 2 * prec * rec / (prec + rec)
        if prec >= .5 and rec > best_r:
            best_r, best_p = rec, prec
        best_f1 = max(best_f1, f1)
    return {"recall": round(float(best_r), 3), "precision": round(float(best_p), 3),
            "f1": round(float(best_f1), 3)}


def truth_masks(key):
    t = {s: (key["l1"] == s).values for s in L1_SEGS}
    t["BONUS"] = key["l3_bonus_hunter"].values == 1
    for e in EVENTS:
        t[e] = key[e].values == 1
    return t


def all_scores(labels, key):
    return {s: seg_scores(labels, m) for s, m in truth_masks(key).items()}


# =============================================================== loading + cleaning
def load_accounts():
    return pd.read_csv(os.path.join(DATA, "kestrel_accounts_2026.csv"))


def load_feed(fix_aug=True, fix_zeros=True, dedupe=True):
    frames = []
    for f in sorted(glob.glob(os.path.join(DATA, "parallax", "parallax_2026-*.csv"))):
        df = pd.read_csv(f, dtype={"acct_ref": str})
        month = os.path.basename(f)[9:16]
        if "spend_cents_ground_transport" in df:                    # T7
            df = df.rename(columns={"spend_cents_ground_transport":
                                    "spend_cents_rideshare_transit"})
        df["stmt_month"] = month                                     # T5 (file name is reliable)
        money = [c for c in df.columns if "cents" in c]
        if fix_aug and month == "2026-08":                           # T4
            df[money] = (df[money] * 100).round()
        if fix_zeros:                                                # T2
            df["acct_ref"] = df["acct_ref"].str.zfill(8)
        if dedupe:                                                   # T6
            df = df.drop_duplicates()
        frames.append(df)
    b = pd.concat(frames, ignore_index=True)
    money = [c for c in b.columns if "cents" in c]
    b[money] = b[money] / 100                                        # T3 -> dollars
    b["acct_id"] = "KB-" + b["acct_ref"]
    return b


def load_c360():
    c = pd.read_csv(os.path.join(DATA, "kestrel_c360_snapshots.csv"), dtype=str)
    c["snap"] = pd.to_datetime(c["snapshot_date"], format="mixed").dt.month   # T9
    c["cust_id"] = c["person_key"].str[1:].astype(int)
    num = ["household_size_est", "tradelines_open", "oldest_tradeline_months", "inquiries_6m",
           "revolving_util_all_issuers", "est_income_k", "deposit_amount_cv"]
    for col in num:
        c[col] = pd.to_numeric(c[col], errors="coerce")
    small = c["est_income_k"] < 20                                    # T17 monthly values
    c.loc[small, "est_income_k"] *= 12
    jan = c[c["snap"] == 1].set_index("cust_id")
    dec = c[c["snap"] == 12].set_index("cust_id")
    return jan, dec


def person_table(fix_aug=True, inner_join=False):
    """Clean merge to one row per person with engineered features."""
    a = load_accounts()
    b = load_feed(fix_aug=fix_aug)
    jan, dec = load_c360()
    a2p = dict(zip(a["acct_id"], a["cust_id"]))
    b["cust_id"] = b["acct_id"].map(a2p)
    b = b.dropna(subset=["cust_id"])
    b["cust_id"] = b["cust_id"].astype(int)
    b["m"] = b["stmt_month"].str[5:7].astype(int) - 1
    sc = ["spend_cents_" + c for c in CATS]
    agg = b.groupby(["cust_id", "m"])[sc + ["txn_ct", "foreign_spend_cents",
                                            "out_of_state_spend_cents", "round_amt_txn_ct",
                                            "recurring_txn_ct"]].sum()
    wds = b.groupby(["cust_id", "m"])["weekday_daytime_share"].mean()
    top = b.sort_values("spend_cents_grocery").groupby(["cust_id", "m"])["top_merchant_state"].last()
    people = np.sort(a["cust_id"].unique())
    if inner_join:  # T8 trap: keep only person-months that exist; drop people missing any month
        cnt = agg.reset_index().groupby("cust_id")["m"].nunique()
        people = np.intersect1d(people, cnt[cnt == 12].index.values)
    P, M = len(people), 12
    pidx = {p: i for i, p in enumerate(people)}
    agg = agg[agg.index.get_level_values(0).isin(people)]
    ii = agg.index.get_level_values(0).map(pidx).values
    mm = agg.index.get_level_values(1).values
    cube = np.zeros((P, M, len(CATS)))
    cube[ii, mm] = agg[sc].values
    def mat(col, src=agg):
        x = np.zeros((P, M))
        x[ii, mm] = src[col].values
        return x
    tx, fo, oo, rd, rc = (mat(c) for c in ["txn_ct", "foreign_spend_cents",
                                           "out_of_state_spend_cents", "round_amt_txn_ct",
                                           "recurring_txn_ct"])
    W = np.full((P, M), np.nan)
    wds = wds[wds.index.get_level_values(0).isin(people)]
    W[wds.index.get_level_values(0).map(pidx).values, wds.index.get_level_values(1).values] = wds.values
    sun = np.zeros((P, M))
    top = top[top.index.get_level_values(0).isin(people)]
    sun[top.index.get_level_values(0).map(pidx).values, top.index.get_level_values(1).values] = \
        top.isin(["FL", "AZ"]).values

    spm = cube.sum(2)
    tot = spm.sum(1)
    eps = 1e-9
    f = pd.DataFrame(index=people)
    f.index.name = "cust_id"
    shares = cube.sum(1) / (tot[:, None] + eps)
    for j, c in enumerate(CATS):
        f["sh_" + c] = shares[:, j]
    # robust wallet: median over active months of each month's share (ignores
    # one-off spikes such as vacations, a house move or the holidays)
    msh = cube / (spm[:, :, None] + eps)
    msh[spm == 0] = np.nan
    med = np.nan_to_num(np.nanmedian(msh, 1))
    med = med / np.maximum(med.sum(1, keepdims=True), eps)
    for j, c in enumerate(CATS):
        f["msh_" + c] = med[:, j]
    f["msh_education"] = f["sh_education"]  # education is seasonal by nature: keep the annual share
    fsh = fo / (spm + eps)
    fsh[spm == 0] = np.nan
    f["foreign_med"] = np.nan_to_num(np.nanmedian(fsh, 1))
    osh = oo / (spm + eps)
    osh[spm == 0] = np.nan
    f["oos_med"] = np.nan_to_num(np.nanmedian(osh, 1))
    f["log_spend"] = np.log1p(tot)
    f["log_txn"] = np.log1p(tx.sum(1))
    f["log_ticket"] = np.log1p(tot / np.maximum(tx.sum(1), 1))
    f["months_active"] = (spm > 0).sum(1)
    f["wds"] = np.nan_to_num(np.nanmean(W, 1), nan=.45)
    f["recurring_pm"] = rc.sum(1) / 12
    f["foreign_sh"] = fo.sum(1) / (tot + eps)
    f["oos_sh"] = oo.sum(1) / (tot + eps)
    win, summ = [0, 1, 2, 11], [5, 6, 7]
    f["oos_winter"] = oo[:, win].sum(1) / (spm[:, win].sum(1) + eps)
    f["oos_summer"] = oo[:, summ].sum(1) / (spm[:, summ].sum(1) + eps)
    ms_ = oo / (spm + eps)
    f["oos_winter_min"] = np.where((spm[:, win] > 0).all(1), ms_[:, win].min(1), 0)
    f["sun_months"] = sun[:, win].sum(1)
    mshare = oo / (spm + eps)
    f["oos_min6"] = np.where((spm[:, 6:] > 0).all(1), mshare[:, 6:].min(1), 0)
    f["round_sh"] = rd.sum(1) / np.maximum(tx.sum(1), 1)
    roll4 = np.array([spm[:, i:i + 4].sum(1) for i in range(9)]).T
    f["early_conc"] = roll4.max(1) / (tot + eps)
    hab = cube[:, :, [CATS.index(c) for c in ("grocery", "wholesale_club", "fuel", "bills")]].sum(2)
    f["hab_trend"] = np.log((hab[:, 9:].sum(1) / 3 + 1) / (hab[:, :6].sum(1) / 6 + 1))
    f["spend_trend"] = np.log((spm[:, 9:].sum(1) / 3 + 1) / (spm[:, :6].sum(1) / 6 + 1))
    bl = cube[:, :, CATS.index("bills")]
    f["bills_trend"] = np.log((bl[:, 9:].sum(1) / 3 + 1) / (bl[:, :6].sum(1) / 6 + 1))
    home = cube[:, :, CATS.index("home")]
    h3 = np.array([home[:, i:i + 3].sum(1) for i in range(10)]).T
    f["home_max3_sh"] = h3.max(1) / (tot + eps)
    baby = cube[:, :, CATS.index("baby_kids")]
    f["baby_late_sh"] = baby[:, 6:].sum(1) / (spm[:, 6:].sum(1) + eps)
    f["baby_jump"] = np.log((baby[:, 6:].sum(1) + 10) / (baby[:, :4].sum(1) * 1.5 + 10))
    hl = cube[:, :, CATS.index("health")]
    f["health_late_sh"] = hl[:, 6:].sum(1) / (spm[:, 6:].sum(1) + eps)
    f["edu_peak"] = cube[:, [0, 7], CATS.index("education")].sum(1) / (tot + eps)

    # Source A, aggregated to the person (T1)
    ap = a.groupby("cust_id").agg(age=("customer_age", "first"), fico=("fico_score", "first"),
                                  limit=("credit_limit", "sum"), bal=("avg_revolving_bal", "sum"),
                                  mrev=("months_revolved_12m", "max"),
                                  cash=("cash_advance_amt_12m", "sum"),
                                  minpay=("min_pay_only_months_12m", "max"),
                                  late=("late_payments_12m", "sum"),
                                  mob=("months_on_book", "min"), n_acct=("acct_id", "size"),
                                  dependents=("dependents", "first"),
                                  attrited=("attrited_flag", "max"),
                                  amt=("total_trans_amt_12m", "sum"),
                                  ct=("total_trans_ct_12m", "sum"))
    ap = ap.reindex(people)
    f["age"] = ap["age"].values
    f["no_fico"] = (ap["fico"] == 999).astype(int).values                  # T16
    f["fico"] = ap["fico"].where(ap["fico"] != 999, 650).values
    f["util"] = (ap["bal"] / ap["limit"]).values                              # T14 (0-1)
    f["log_limit"] = np.log(ap["limit"]).values
    f["mrev"] = ap["mrev"].values
    f["log_cash"] = np.log1p(ap["cash"]).values
    f["minpay"] = ap["minpay"].values
    f["late"] = ap["late"].values
    f["mob"] = ap["mob"].values
    f["n_acct"] = ap["n_acct"].values
    f["attrited"] = ap["attrited"].values  # validation only (T15)
    f["a_log_amt"] = np.log1p(ap["amt"]).values
    f["a_log_ct"] = np.log1p(ap["ct"]).values
    f["dependents"] = ap["dependents"].values

    # Source C: snapshot deltas + missingness (T18)
    f["c_missing"] = (~f.index.isin(dec.index)).astype(int)
    d = dec.reindex(people)
    j = jan.reindex(people)
    f["hh_delta"] = (d["household_size_est"] - j["household_size_est"]).fillna(0).values
    f["mort_new"] = ((d["mortgage_open"] == "Y") & (j["mortgage_open"] == "N")).astype(int).values
    f["moved_2026"] = d["address_change_date"].fillna("").str.startswith("2026").astype(int).values
    f["biz_flag"] = (d["business_entity_flag"] == "Y").astype(int).values
    f["gig_deposit"] = d["deposit_cadence"].isin(["weekly", "irregular"]).astype(int).values
    f["dep_cv"] = d["deposit_amount_cv"].fillna(0).values
    f["gov_benefit"] = (d["gov_benefit_deposit"] == "Y").astype(int).values
    f["inquiries"] = d["inquiries_6m"].fillna(0).values
    f["student_loan"] = (d["student_loan_open"] == "Y").astype(int).values
    f["thin_file"] = (d["tradelines_open"] <= 3).fillna(False).astype(int).values
    f["hh_size"] = d["household_size_est"].fillna(d["household_size_est"].median()).values
    f["urban"] = d["home_zip3"].isin(URBAN_ZIP3).astype(int).values
    f["young"] = (f["age"] <= 24).astype(int)
    return f, a, b


# feature groups ------------------------------------------------------------
SHARE_F = ["sh_" + c for c in CATS]
MSHARE_F = ["msh_" + c for c in CATS]
L1_F = MSHARE_F + ["log_spend", "log_txn", "wds", "foreign_med", "edu_peak", "age"]
DENS_F = ["oos_winter_min", "oos_summer", "round_sh", "log_ticket", "early_conc"]
EVENT_F = ["baby_jump", "baby_late_sh", "hh_delta", "home_max3_sh", "mort_new", "moved_2026",
           "hab_trend", "spend_trend", "health_late_sh", "oos_min6"]
A_ONLY_F = ["age", "fico", "no_fico", "util", "log_limit", "mrev", "log_cash", "minpay", "late",
            "mob", "n_acct", "dependents_dummy"]


def z(X):
    return StandardScaler().fit_transform(np.asarray(X, float))


# =============================================================== pipelines
def naive(a, key, scaled=True):
    X = a[["total_trans_amt_12m", "total_trans_ct_12m"]].values.astype(float)
    Xs = z(X) if scaled else X
    elbow, sil = {}, {}
    for k in range(2, 9):
        km = KMeans(k, n_init=10, random_state=SEED).fit(Xs)
        elbow[k] = km.inertia_
        sil[k] = silhouette_score(Xs, km.labels_, sample_size=4000, random_state=SEED)
    km = KMeans(3, n_init=10, random_state=SEED).fit(Xs)
    return km.labels_, elbow, sil


def to_person(acct_labels, a, key):
    """map account labels to people (primary = larger-spend account)."""
    d = a.assign(lab=acct_labels).sort_values("total_trans_amt_12m")
    m = d.groupby("cust_id")["lab"].last()
    return m.reindex(key["cust_id"]).values


def advanced(f, key, k_range=range(8, 21, 2)):
    out = {}
    people = f.index.values
    # stage 0: inactive accounts (rule)
    inactive = (f["log_spend"] < np.log1p(800)) & (f["months_active"] <= 6)
    # stage 1: HDBSCAN on seasonal / manufactured-spend features
    Xd = z(f[DENS_F])
    hd = HDBSCAN(min_cluster_size=60, min_samples=15).fit(Xd[~inactive.values])
    dens = np.full(len(f), -1)
    dens[~inactive.values] = hd.labels_
    # keep small density clusters with a striking profile: a strong winter-only
    # out-of-state pattern, or mostly round-dollar purchases (read off the cluster means)
    sizes = pd.Series(dens[dens >= 0]).value_counts()
    small = []
    for c in sizes[sizes < .05 * len(f)].index:
        mu = f.loc[dens == c, DENS_F].mean()
        if mu["oos_winter_min"] - mu["oos_summer"] > .3 or mu["round_sh"] > .3:
            small.append(c)
    out["hdbscan_labels"] = dens
    special = np.isin(dens, small)
    # stage 2: GMM (full covariance) on lifestyle features, k by BIC
    rest = ~(inactive.values | special)
    Xl = z(np.c_[np.sqrt(f.loc[rest, MSHARE_F].values), f.loc[rest, L1_F[len(MSHARE_F):]].values])
    Xl = PCA(12, whiten=True, random_state=SEED).fit_transform(Xl)
    bics = {}
    best = None
    for k in k_range:
        g = GaussianMixture(k, covariance_type="full", n_init=2, random_state=SEED).fit(Xl)
        bics[k] = g.bic(Xl)
        if best is None or bics[k] < bics[best[0]]:
            best = (k, g)
    gl = best[1].predict(Xl)
    out["bic"] = bics
    out["gmm_k"] = best[0]
    out["gmm_components"] = gl
    names = name_components(f.loc[rest, MSHARE_F], gl)
    out["component_names"] = names
    final = np.full(len(f), -1)
    final[inactive.values] = 900
    final[special] = 1000 + dens[special]
    final[rest] = [FAMILY_ID[names[c]] for c in gl]
    out["final"] = final
    out["X_l1"] = (Xl, rest)
    # stage 3: life events, one small clustering per event on its own delta features
    act = ~inactive.values
    ev = {}
    # fading wallet: GMM on trend features (last 3 months vs first 6)
    ev["ev_fading"] = _gmm_labels(f.loc[act, ["hab_trend", "spend_trend"]], range(2, 7), act)
    # new parent: GMM on baby / health deltas (soft membership -> hard label)
    ev["ev_new_parent"] = _gmm_labels(f.loc[act, ["baby_jump", "baby_late_sh", "health_late_sh"]],
                                      range(2, 7), act)
    # new homeowner: HDBSCAN on move / home-spend deltas
    Xh = z(f.loc[act, ["home_max3_sh", "mort_new", "moved_2026", "bills_trend"]])
    hl = np.full(len(f), -1)
    hl[act] = HDBSCAN(min_cluster_size=60, min_samples=10).fit(Xh).labels_
    ev["ev_new_homeowner"] = hl
    out["event_labels"] = ev
    # stage 4: Ward on the family-like cluster(s): the GMM cluster with highest grocery+wholesale
    famm = np.zeros(len(f), bool)
    famm[np.where(rest)[0][[names[c] == "Family" for c in gl]]] = True
    Xw = z(f.loc[famm, ["msh_health", "oos_med", "oos_min6", "age"]])
    ward = AgglomerativeClustering(n_clusters=4, linkage="ward").fit(Xw)
    wl = np.full(len(f), -1)
    wl[famm] = ward.labels_
    out["ward_labels"] = wl
    out["family_cluster_mask"] = famm
    return out


# A student names each cluster from its profile ("segment card") and merges
# clusters that get the same name. Done here without the answer key: each
# GMM component is named by the spending family with the largest standardized
# mean difference vs the portfolio; weak signatures (< 0.6 SD) = "Generalist".
FAMILIES = {"Travel": ["msh_airline", "msh_lodging", "msh_travel_other"],
            "Business": ["msh_business_services"],
            "Vehicle": ["msh_fuel", "msh_auto_service"],
            "Student": ["msh_education", "msh_digital"],
            "Family": ["msh_grocery", "msh_wholesale_club", "msh_baby_kids"],
            "Social": ["msh_dining", "msh_entertainment", "msh_rideshare_transit"]}
FAMILY_ID = {"Generalist": 0, "Travel": 1, "Business": 2, "Vehicle": 3, "Student": 4,
             "Family": 5, "Social": 6}


def _gmm_labels(X, k_range, mask):
    Xz = z(X)
    best = None
    for k in k_range:
        g = GaussianMixture(k, covariance_type="full", n_init=2, random_state=SEED).fit(Xz)
        b = g.bic(Xz)
        if best is None or b < best[0]:
            best = (b, g)
    lab = np.full(len(mask), -1)
    lab[mask] = best[1].predict(Xz)
    return lab


def name_components(fr, comp, min_smd=0.6):
    zf = (fr - fr.mean()) / fr.std()
    names = {}
    for c in np.unique(comp):
        m = zf[comp == c].mean()
        score = {k: m[v].sum() / np.sqrt(len(v)) for k, v in FAMILIES.items()}
        best = max(score, key=score.get)
        names[c] = best if score[best] >= min_smd else "Generalist"
    return names


def run(no_figs=False, variant="A"):
    res = {}
    key_file = "answer_key.csv" if variant == "A" else f"answer_key_{variant}.csv"
    key = pd.read_csv(os.path.join(SEG, "instructor", key_file)).sort_values("cust_id")
    f, a, b = person_table()
    assert (f.index.values == key["cust_id"].values).all()
    T = truth_masks(key)
    l0, l1 = key["l0"].values, key["l1"].values

    # ---- (a) naive
    lab, elbow, sil = naive(a, key)
    labu, _, _ = naive(a, key, scaled=False)
    pn = to_person(lab, a, key)
    prof = a.assign(c=lab).groupby("c").agg(n=("acct_id", "size"),
                                            amt=("total_trans_amt_12m", "mean"),
                                            ct=("total_trans_ct_12m", "mean"),
                                            attr=("attrited_flag", "mean"))
    prof["share"] = prof["n"] / prof["n"].sum()
    prof = prof.sort_values("amt")
    prof.index = ["Low", "Everyday", "Premium"]
    prem_c = a.assign(c=lab).groupby("c")["total_trans_amt_12m"].mean().idxmax()
    prem_people = key[pn == prem_c]
    comp = prem_people.apply(
        lambda r: "Bonus Hunters" if r.l3_bonus_hunter else
        ("Road Warriors" if r.l1 == "RW" else ("Solo Business" if r.l1 == "SB" else
         ("New Homeowner" if r.ev_new_homeowner else "Other"))), axis=1).value_counts(normalize=True)
    res["naive"] = {
        "tiers": prof.round(3).to_dict(orient="index"),
        "premium_composition": comp.round(3).to_dict(),
        "ari_l0": round(ARI(l0, pn), 3), "ari_l1": round(ARI(l1, pn), 3),
        "ari_unscaled_vs_scaled": round(ARI(lab, labu), 3),
        "silhouette": {k: round(v, 3) for k, v in sil.items()},
        "segments": all_scores(pn, key),
    }
    # ---- naive+ (Source A credit features, k=5)
    Xp = z(np.c_[np.log1p(a["total_trans_amt_12m"]), np.log1p(a["total_trans_ct_12m"]),
                 a["avg_utilization"], np.log(a["credit_limit"]), a["months_revolved_12m"],
                 np.log1p(a["cash_advance_amt_12m"])])
    ks = 5
    lp = KMeans(ks, n_init=10, random_state=SEED).fit_predict(Xp)
    pp = to_person(lp, a, key)
    l0m = {t: l0 == t for t in ["TRANSACTOR", "LIGHT_REVOLVER", "HEAVY_REVOLVER", "DORMANT",
                                 "DISTRESSED"]}
    res["naive_plus"] = {"k": ks, "ari_l0": round(ARI(l0, pp), 3), "ari_l1": round(ARI(l1, pp), 3),
                         "l0_segments": {t: seg_scores(pp, m) for t, m in l0m.items()}}
    # ---- intermediate: A+B shares, k-means k=8
    # shares are undefined for people with no 2026 spend: they form their own group
    act = f["log_spend"].values > np.log1p(100)
    Xi = z(np.c_[np.sqrt(f.loc[act, SHARE_F].values), f.loc[act, "log_spend"],
                 f.loc[act, "log_txn"]])
    li = np.full(len(f), -1)
    li[act] = KMeans(8, n_init=10, random_state=SEED).fit_predict(Xi)
    # same clusters after the naming/merge step the advanced pipeline uses (apples to apples)
    ann = f.loc[act, SHARE_F].copy()
    ann.columns = MSHARE_F
    nm = name_components(ann, li[act])
    lin = li.copy()
    lin[act] = [FAMILY_ID[nm[c]] for c in li[act]]
    res["intermediate"] = {"ari_l1": round(ARI(l1, li), 3),
                           "ari_l1_after_naming": round(ARI(l1, lin), 3),
                           "segments": all_scores(li, key)}
    # ---- advanced
    adv = advanced(f, key)
    fin = adv["final"]
    sc = all_scores(fin, key)
    for e in EVENTS:
        det = adv["ward_labels"] if e == "ev_caregiver" else adv["event_labels"][e]
        sc[e] = seg_scores(det, T[e])
    res["advanced"] = {"ari_l1": round(ARI(l1, fin), 3), "ami_l1": round(AMI(l1, fin), 3),
                       "gmm_k_bic": adv["gmm_k"], "segments": sc}

    # ---- method-win tests (advanced feature set)
    mw = {}
    Xd = z(f[DENS_F])
    kmd = KMeans(8, n_init=10, random_state=SEED).fit_predict(Xd)
    Xall = z(f[L1_F + DENS_F + EVENT_F])
    kma = KMeans(8, n_init=10, random_state=SEED).fit_predict(Xall)
    for s in ["SNOW", "BONUS"]:
        h = seg_scores(adv["hdbscan_labels"], T[s])["recall"]
        k1 = seg_scores(kmd, T[s])["recall"]
        k2 = seg_scores(kma, T[s])["recall"]
        mw[f"density_{s}"] = {"hdbscan": h, "kmeans8_same_features": k1,
                              "kmeans8_all_features": k2, "pass": h - k2 >= .4}
    Xl, rest = adv["X_l1"]
    k = adv["gmm_k"]
    gm = GaussianMixture(k, covariance_type="full", n_init=2, random_state=SEED).fit_predict(Xl)
    km = KMeans(k, n_init=10, random_state=SEED).fit_predict(Xl)
    for s in ["GIG", "CAMPUS"]:
        g1 = seg_scores(gm, T[s][rest])["f1"]
        k1 = seg_scores(km, T[s][rest])["f1"]
        mw[f"gmm_{s}"] = {"gmm_full_f1": g1, "kmeans_f1": k1, "pass": g1 - k1 >= .15}
    wf1 = seg_scores(adv["ward_labels"], T["ev_caregiver"])["f1"]
    kf1 = max(seg_scores(KMeans(kk, n_init=5, random_state=SEED).fit_predict(Xall),
                         T["ev_caregiver"])["f1"] for kk in range(4, 9))
    mw["ward_caregivers"] = {"ward_f1": wf1, "kmeans_k_le_8_best_f1": kf1,
                             "pass": wf1 >= .5 and kf1 < .3}
    # merge matters: Source A only
    fa = f[["age", "fico", "no_fico", "util", "log_limit", "mrev", "log_cash", "minpay", "late",
            "mob", "n_acct", "dependents", "a_log_amt", "a_log_ct"]].copy()
    XA = z(fa)
    best_a = {s: 0 for s in L1_SEGS}
    for kk in range(4, 11):
        la = KMeans(kk, n_init=5, random_state=SEED).fit_predict(XA)
        for s in L1_SEGS:
            best_a[s] = max(best_a[s], seg_scores(la, T[s])["recall"])
    mw["merge_matters"] = {"best_recall_source_A_only": best_a,
                           "pass": max(best_a.values()) < .5}
    # trap cost
    tc = {}
    for name, kw in {"skip_T4_aug_dollars": {"fix_aug": False},
                     "T8_inner_join": {"inner_join": True}}.items():
        f2, _, _ = person_table(**kw)
        k2 = key.set_index("cust_id").loc[f2.index].reset_index()
        adv2 = advanced(f2, k2)
        ari2 = ARI(k2["l1"].values, adv2["final"])
        # people dropped by an inner join count as one unlabeled group
        full = pd.Series(-5, index=key["cust_id"].values)
        full.loc[f2.index] = adv2["final"]
        ari_all = ARI(l1, full.values)
        sc2 = all_scores(full.values, key)
        for e in EVENTS:
            ev2 = pd.Series(-5, index=key["cust_id"].values)
            ev2.loc[f2.index] = (adv2["ward_labels"] if e == "ev_caregiver"
                                 else adv2["event_labels"][e])
            sc2[e] = seg_scores(ev2.values, T[e])
        tc[name] = {"people_kept": len(f2), "ari_l1_all_customers": round(ari_all, 3),
                    "ari_l1_drop": round(res["advanced"]["ari_l1"] - ari_all, 3),
                    "recall_drop": {s: round(sc[s]["recall"] - sc2[s]["recall"], 3)
                                    for s in sc}}
    mw["trap_cost"] = tc
    res["method_wins"] = mw

    # ---- (c) leakage
    res["leakage"] = leakage(f, a, key)
    out = os.path.join(HERE, "validation_results.json")
    with open(out, "w") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    if not no_figs:
        import figures
        figures.make_all(res, f, a, key, lab, adv, elbow, sil)
    return res


def leakage(f, a, key):
    T = truth_masks(key)
    out = {}
    # 1. ID patterns: digits of ids vs segments
    cid = key["cust_id"].values
    l1 = key["l1"].values
    out["ari_l1_vs_custid_decile"] = round(ARI(l1, pd.qcut(cid, 10, labels=False)), 4)
    acct_first = key["acct_ids"].str[3:5].values
    out["ari_l1_vs_acct_prefix"] = round(ARI(l1, acct_first), 4)
    out["ari_l1_vs_custid_last_digit"] = round(ARI(l1, cid % 10), 4)
    # row order in the account file
    ao = a.groupby("cust_id").apply(lambda d: d.index.min()).reindex(cid).values
    out["ari_l1_vs_row_order_decile"] = round(ARI(l1, pd.qcut(ao, 10, labels=False)), 4)
    # 2. single raw columns: best one-threshold F1 per segment
    cols = {}
    num_a = ["customer_age", "dependents", "months_on_book", "relationship_count", "credit_limit",
             "avg_revolving_bal", "avg_utilization", "months_revolved_12m",
             "total_trans_amt_12m", "total_trans_ct_12m", "amt_chng_q4_q1", "ct_chng_q4_q1",
             "months_inactive_12m", "contacts_12m", "cash_advance_amt_12m",
             "min_pay_only_months_12m", "late_payments_12m", "fico_score", "attrited_flag"]
    ag = a.sort_values("total_trans_amt_12m").groupby("cust_id").last().reindex(key["cust_id"])
    for c in num_a:
        cols["A." + c] = ag[c].values.astype(float)
    for c in ["education_raw", "income_band", "card_tier", "gender", "home_state", "autopay"]:
        for v in ag[c].dropna().unique():
            cols[f"A.{c}={v}"] = (ag[c] == v).values.astype(float)
    # B raw columns summed over the year (after the unit fixes) and single-month values
    b = load_feed()
    b["cust_id"] = b["acct_id"].map(dict(zip(a["acct_id"], a["cust_id"])))
    bnum = [c for c in b.columns if c.startswith("spend_cents_") or c in
            ("txn_ct", "foreign_spend_cents", "out_of_state_spend_cents", "round_amt_txn_ct",
             "recurring_txn_ct", "weekday_daytime_share")]
    yr = b.groupby("cust_id")[bnum].sum().reindex(key["cust_id"]).fillna(0)
    for c in bnum:
        cols["B.sum." + c] = yr[c].values
    for mo in ["2026-01", "2026-08", "2026-12"]:
        bm = b[b["stmt_month"] == mo].groupby("cust_id")
        top = bm["top_merchant_state"].first().reindex(key["cust_id"])
        for st in ["FL", "AZ"]:
            cols[f"B.{mo}.top_merchant_state={st}"] = (top == st).values.astype(float)
        mm = bm[bnum].sum().reindex(key["cust_id"]).fillna(0)
        for c in bnum:
            cols[f"B.{mo}.{c}"] = mm[c].values
    # C raw columns (December snapshot)
    c = pd.read_csv(os.path.join(DATA, "kestrel_c360_snapshots.csv"), dtype=str)
    c["cust_id"] = c["person_key"].str[1:].astype(int)
    dec = c[c["snapshot_date"].str.contains("/")].set_index("cust_id").reindex(key["cust_id"])
    for col in ["household_size_est", "tradelines_open", "oldest_tradeline_months",
                "inquiries_6m", "revolving_util_all_issuers", "est_income_k", "deposit_amount_cv"]:
        cols["C." + col] = pd.to_numeric(dec[col], errors="coerce").fillna(-1).values
    for col in ["homeowner", "mortgage_open", "auto_loan_open", "student_loan_open",
                "business_entity_flag", "checking_with_kestrel", "deposit_cadence",
                "gov_benefit_deposit"]:
        for v in dec[col].dropna().unique():
            cols[f"C.{col}={v}"] = (dec[col] == v).values.astype(float)
    md = dec["mortgage_open_date"].fillna("")
    cols["C.mortgage_open_date_2026"] = md.str.startswith("2026").values.astype(float)
    ad = dec["address_change_date"].fillna("")
    cols["C.address_change_date_2026"] = ad.str.startswith("2026").values.astype(float)
    cols["C.missing"] = dec["person_key"].isna().values.astype(float)

    single = {}
    for s, m in T.items():
        best = (0, None)
        for name, x in cols.items():
            f1 = best_threshold_f1(x, m)
            if f1 > best[0]:
                best = (f1, name)
        single[s] = {"best_f1": round(best[0], 3), "column": best[1]}
    out["single_column"] = single
    hidden = ["SNOW", "BONUS"] + EVENTS
    out["gate_hidden_single_column_below_0.75"] = all(single[s]["best_f1"] < .75 for s in hidden)
    out["gate_ids_and_order_ari_below_0.01"] = all(
        abs(out[k]) < .01 for k in ("ari_l1_vs_custid_decile", "ari_l1_vs_acct_prefix",
                                    "ari_l1_vs_custid_last_digit", "ari_l1_vs_row_order_decile"))
    return out


def best_threshold_f1(x, t):
    x = np.nan_to_num(np.asarray(x, float), nan=-1e9)
    n_t = t.sum()
    best = 0.0
    for sign in (1, -1):
        v = sign * x
        o = np.argsort(-v)
        vs = v[o]
        tp = np.cumsum(t[o])
        k = np.arange(1, len(v) + 1)
        # only cut between distinct values
        last = np.r_[vs[1:] != vs[:-1], True]
        prec = tp / k
        rec = tp / n_t
        f1 = np.where(last, 2 * prec * rec / np.maximum(prec + rec, 1e-9), 0)
        best = max(best, f1.max())
    return float(best)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-figs", action="store_true")
    ap.add_argument("--release", help="Validate a release outside the repository.")
    ap.add_argument("--variant", choices=("A", "B", "C", "D", "E", "F"), default="A")
    args = ap.parse_args()
    if args.release:
        SEG = HERE = os.path.abspath(args.release)
        DATA = os.path.join(SEG, "data")
    r = run(no_figs=args.no_figs or bool(args.release), variant=args.variant)
    print(json.dumps({k: v for k, v in r.items()}, indent=1, default=str))
