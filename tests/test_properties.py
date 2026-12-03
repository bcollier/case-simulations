"""Property-based tests: the engine's rules hold for thousands of random inputs, not just the examples
in test_engine.py. Hypothesis generates the inputs and shrinks any failure to the smallest case.

Each property is a statement a student could check against the game: recall never rises when the
cars get less cautious, better sensors never make things worse, the confusion matrix always adds
up, cash always equals revenue minus costs, and so on.
"""
import copy

from hypothesis import given, settings, strategies as st

from fogline import engine
from fogline.scenario import QUARTERS, START_STATE

STACKS = ["vision", "hybrid", "fusion"]
thresholds = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)
stacks = st.sampled_from(STACKS)
fog_data = st.integers(min_value=0, max_value=8)
teams = st.integers(min_value=0, max_value=20)
hazards = st.floats(min_value=0.0, max_value=5000.0, allow_nan=False)
decisions = st.fixed_dictionaries({
    "threshold": thresholds,
    "team": st.integers(min_value=1, max_value=20),
    "fog_service": st.sampled_from(["operate", "pause"]),
    "invest": st.sampled_from(["none", "fog_data", "radar", "lidar"]),
    "measure": st.sampled_from(["incidents", "replay"]),
})
EPS = 1e-9


@given(stacks, fog_data, thresholds, thresholds)
def test_less_caution_never_raises_recall_or_false_alarms(stack, data, a, b):
    """Raising the threshold (less cautious) can only lower recall and the false-alarm rate."""
    lo, hi = sorted((a, b))
    strict, loose = engine.operating_point(stack, hi, data), engine.operating_point(stack, lo, data)
    assert strict["recall"] <= loose["recall"] + EPS
    assert strict["fpr"] <= loose["fpr"] + EPS


@given(stacks, fog_data, thresholds)
def test_rates_are_probabilities(stack, data, t):
    op = engine.operating_point(stack, t, data)
    for key in ("recall", "fpr", "precision"):
        assert 0.0 <= op[key] <= 1.0


@given(fog_data, thresholds)
def test_better_sensors_move_the_whole_curve(data, t):
    """At the same false-alarm rate, a better stack never catches fewer real people (the curve moves up)."""
    recalls = [engine.operating_point(s, t, data)["recall"] for s in STACKS]
    fprs = {engine.operating_point(s, t, data)["fpr"] for s in STACKS}
    assert len(fprs) == 1          # look-alikes score the same whatever the sensor
    assert recalls[0] <= recalls[1] + EPS <= recalls[2] + 2 * EPS


@given(stacks, fog_data)
def test_labeled_fog_footage_never_hurts(stack, data):
    assert engine.separation(stack, data + 1) >= engine.separation(stack, data)


@given(stacks, fog_data, st.floats(min_value=0.5, max_value=0.99))
def test_threshold_for_recall_is_the_highest_that_meets_it(stack, data, target):
    t = engine.threshold_for_recall(stack, data, target)
    assert engine.operating_point(stack, t, data)["recall"] >= target - 1e-6
    if t < 1.0 - 1e-6:
        assert engine.operating_point(stack, min(1.0, t + 1e-4), data)["recall"] < target + 1e-6


@given(stacks, thresholds, fog_data, hazards, teams)
def test_one_night_adds_up(stack, t, data, h, team):
    """Confusion matrix and capacity arithmetic for one fog night."""
    n = engine.night(stack, t, data, h, team)
    tol = 1e-6 * max(1.0, h)
    assert abs(n["tp"] + n["fn"] - h) <= tol
    assert abs(n["fp"] + n["tn"] - h * engine.LOOKALIKES_PER_HAZARD) <= tol * engine.LOOKALIKES_PER_HAZARD
    assert abs(n["flags"] - (n["tp"] + n["fp"])) <= tol
    assert n["capacity"] == team * engine.FLAGS_PER_OPERATOR_NIGHT
    assert n["stalls"] >= 0
    if n["flags"] <= n["capacity"]:
        assert n["stalls"] == 0


@given(stacks, thresholds, fog_data, hazards, teams)
def test_more_operators_never_mean_more_stalls(stack, t, data, h, team):
    assert engine.night(stack, t, data, h, team + 1)["stalls"] <= engine.night(stack, t, data, h, team)["stalls"]


@settings(max_examples=300)
@given(st.integers(min_value=0, max_value=3), decisions)
def test_a_quarter_keeps_its_books(q, decision):
    """Cash moves by exactly revenue minus costs; counts are non-negative; bounded measures stay in range;
    a paused quarter sends no checks; upgrades take effect only next quarter."""
    state = copy.deepcopy(START_STATE)
    new, r = engine.step(state, decision, QUARTERS[q])
    assert r["cash_change"] == round(r["revenue"] - sum(r["costs"].values()))
    assert abs(new["cash"] - (state["cash"] + r["cash_change"])) <= 1
    assert all(v >= 0 for v in r["counts"].values())
    assert 0 <= new["city_trust"] <= 100
    assert 1.0 <= new["rider_rating"] <= 5.0
    assert state == START_STATE                      # step never mutates its input
    if decision["fog_service"] == "pause":
        assert r["operated"] is False and r["counts"]["flags"] == 0 and r["recall"] is None
    else:
        assert r["permit"]["recall_ok"] == (r["recall"] >= engine.PERMIT_RECALL)
    if decision["invest"] == "radar":
        assert new["stack"] == "hybrid"              # bought now, works next quarter
    if decision["measure"] == "incidents":
        assert r["measured"]["fn"] is None           # incident reports never reveal the true misses


@settings(max_examples=100)
@given(st.lists(decisions, min_size=4, max_size=4))
def test_a_whole_year_is_deterministic(year):
    """The same four decisions always give the same year (no hidden randomness)."""
    def play():
        s, out = copy.deepcopy(START_STATE), []
        for q, d in enumerate(year):
            s, r = engine.step(s, d, QUARTERS[q])
            out.append(r["cash_change"])
        return s, out
    assert play() == play()
