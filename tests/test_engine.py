"""The detector model and the quarter step (fogline/engine.py)."""
import pytest

from fogline import engine
from fogline.scenario import QUARTERS, START_STATE
from helpers import decision

THRESHOLDS = [i / 10 for i in range(11)]
STACKS = ["vision", "hybrid", "fusion"]


def step(state=None, quarter=0, **d):
    """Play one quarter from `state` (default: the start of the game)."""
    return engine.step(dict(state or START_STATE), decision(**d), QUARTERS[quarter])


# ---------- detector model ----------

@pytest.mark.parametrize("stack", STACKS)
def test_raising_threshold_trades_recall_for_precision(stack):
    pts = [engine.operating_point(stack, t, 0) for t in THRESHOLDS]
    for lo, hi in zip(pts, pts[1:]):
        assert hi["recall"] <= lo["recall"] + 1e-12
        assert hi["fpr"] <= lo["fpr"] + 1e-12
        assert hi["precision"] >= lo["precision"] - 1e-12
    assert all(0 <= p["recall"] <= 1 and 0 <= p["precision"] <= 1 for p in pts)


@pytest.mark.parametrize("t", THRESHOLDS)
def test_better_sensors_raise_recall_at_every_threshold(t):
    v, h, f = (engine.operating_point(s, t, 0)["recall"] for s in STACKS)
    assert v <= h <= f


def test_fog_data_raises_curve_and_is_capped():
    assert engine.separation("vision", 2) == pytest.approx(engine.SEPARATION["vision"] + 2 * engine.FOG_DATA_GAIN)
    assert engine.separation("vision", 99) == engine.separation("vision", engine.FOG_DATA_MAX)


def test_cutoff_maps_threshold_range():
    assert engine.cutoff(0) == engine.CUTOFF_MIN and engine.cutoff(1) == engine.CUTOFF_MAX


@pytest.mark.parametrize("stack", STACKS)
def test_threshold_for_recall_is_the_highest_that_meets_it(stack):
    t = engine.threshold_for_recall(stack, 0)
    assert engine.operating_point(stack, t, 0)["recall"] >= engine.PERMIT_RECALL
    assert engine.operating_point(stack, t + 0.01, 0)["recall"] < engine.PERMIT_RECALL


def test_night_arithmetic():
    n = engine.night("vision", 0.3, 0, 40, 4)
    assert n["lookalikes"] == 40 * engine.LOOKALIKES_PER_HAZARD
    assert n["flags"] == pytest.approx(n["tp"] + n["fp"])
    assert n["fn"] == pytest.approx(40 - n["tp"]) and n["tn"] == pytest.approx(n["lookalikes"] - n["fp"])
    assert n["capacity"] == 4 * engine.FLAGS_PER_OPERATOR_NIGHT
    assert n["stalls"] == pytest.approx(max(0, n["flags"] - n["capacity"]))


def test_better_stack_needs_fewer_flags_at_permit():
    flags = [engine.night(s, engine.threshold_for_recall(s, 0), 0, 40, 4)["flags"] for s in STACKS]
    assert flags[0] > flags[1] > flags[2]
    assert abs(flags[0] - 211) < 5   # the figure Dana quotes in the game


# ---------- one quarter ----------

def test_step_is_deterministic():
    assert step() == step()


def test_counts_and_permit_flags_when_operating():
    _, r = step(threshold=engine.threshold_for_recall("vision", 0), team=8)
    c = r["counts"]
    assert c["flags"] == pytest.approx(c["tp"] + c["fp"], abs=1)
    assert c["incidents"] == round(c["fn"] * engine.INCIDENT_SHARE)
    assert r["permit"] == {"operated": True, "recall_ok": True, "stalls_ok": True}
    assert r["recall"] >= engine.PERMIT_RECALL


def test_costs_add_up_to_cash_change():
    _, r = step(measure="replay", team=5, invest="radar")
    expected = {
        "operations": START_STATE["cars"] * engine.OPEX_PER_CAR + engine.OPEX_FIXED,
        "remote_team": 5 * engine.OPERATOR_COST,
        "upgrade": engine.RETROFIT_PER_CAR["radar"] * START_STATE["cars"],
        "replay_review": engine.REPLAY_COST,
    }
    for k, v in expected.items():
        assert r["costs"][k] == v
    assert r["costs"]["incidents"] == r["counts"]["incidents"] * engine.INCIDENT_COST
    assert r["cash_change"] == round(r["revenue"] - sum(r["costs"].values()))


def test_incident_reports_undercount_and_replay_shows_all():
    _, r = step()
    assert r["counts"]["incidents"] < r["counts"]["fn"] and r["measured"]["fn"] is None and r["measured"]["recall"] is None
    _, r = step(measure="replay")
    assert r["measured"]["fn"] == r["counts"]["fn"] and r["measured"]["recall"] == r["recall"]


def test_more_operators_mean_fewer_stalls_and_more_cost():
    t = engine.threshold_for_recall("vision", 0)
    _, small = step(threshold=t, team=4)
    _, big = step(threshold=t, team=8)
    assert small["counts"]["stalls"] > big["counts"]["stalls"]
    assert big["costs"]["remote_team"] > small["costs"]["remote_team"]
    assert small["permit"]["stalls_ok"] is False


def test_stalls_lower_rating_and_trust():
    t = engine.threshold_for_recall("vision", 0)
    _, swamped = step(threshold=t, team=2)
    _, staffed = step(threshold=t, team=8)
    assert swamped["rider_rating"] < staffed["rider_rating"]
    assert swamped["trust_change"] < staffed["trust_change"]


def test_bold_threshold_breaks_safety_rule_with_close_calls():
    _, careful = step(quarter=3, threshold=engine.threshold_for_recall("vision", 0), team=8)
    _, bold = step(quarter=3, threshold=0.6)
    assert bold["counts"]["incidents"] > careful["counts"]["incidents"]
    assert bold["permit"]["recall_ok"] is False and careful["permit"]["recall_ok"] is True


def test_pausing_loses_fares_and_avoids_fog_risk():
    _, ran = step()
    s, paused = step(fog_service="pause")
    lost = START_STATE["cars"] * engine.FOG_NIGHT_REVENUE_PER_CAR * QUARTERS[0]["fog_nights"]
    assert ran["revenue"] - paused["revenue"] == pytest.approx(lost)
    assert all(v == 0 for v in paused["counts"].values())
    assert paused["recall"] is None and paused["permit"]["recall_ok"] is None and paused["permit"]["stalls_ok"]
    assert paused["rider_rating"] == pytest.approx(engine.RATING_BASE - engine.RATING_PAUSE)
    assert any("paused" in n for n in paused["notes"])


def test_radar_upgrades_next_quarter_without_downtime():
    s, _ = step(invest="radar")
    assert s["stack"] == "hybrid" and not s["retrofit"]


def test_lidar_uses_quarter_price_and_puts_a_quarter_of_the_fleet_in_the_shop():
    s, r = step(quarter=1, invest="lidar")
    assert r["costs"]["upgrade"] == QUARTERS[1]["lidar_price_per_car"] * START_STATE["cars"]
    assert s["stack"] == "fusion" and s["retrofit"]
    s2, r2 = engine.step(s, decision(), QUARTERS[2])
    assert r2["revenue"] == pytest.approx(START_STATE["cars"] * (1 - engine.RETROFIT_DOWNTIME) * engine.REVENUE_PER_CAR)
    assert any("shop" in n for n in r2["notes"]) and not s2["retrofit"]


def test_labeling_needs_fog_operations():
    s, r = step(invest="fog_data")
    assert s["fog_data"] == 1 and r["costs"]["upgrade"] == engine.LABEL_COST
    s, r = step(invest="fog_data", fog_service="pause")
    assert s["fog_data"] == 0 and r["costs"]["upgrade"] == 0
    assert any("nothing to label" in n for n in r["notes"])


def test_next_state_carries_cash_trust_rating_and_team():
    s, r = step(team=6)
    assert s["cash"] == START_STATE["cash"] + r["cash_change"]
    assert s["city_trust"] == pytest.approx(round(START_STATE["city_trust"] + r["trust_change"], 1))
    assert s["rider_rating"] == r["rider_rating"] and s["team"] == 6


def test_trust_and_rating_stay_in_bounds():
    s = dict(START_STATE, city_trust=1.0)
    s, r = engine.step(s, decision(threshold=0.9), QUARTERS[3])
    assert 0 <= s["city_trust"] <= 100 and 1 <= r["rider_rating"] <= 5


def test_notes_explain_stalls_or_spare_capacity():
    _, swamped = step(threshold=0.1, team=1)
    _, calm = step(threshold=0.6, team=10)
    assert "stalls a night" in swamped["notes"][0]
    assert "answered every flag" in calm["notes"][0]
