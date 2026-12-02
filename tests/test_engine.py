"""Contract tests for the engine (fogline/engine.py)."""
import pytest

from fogline import engine
from fogline.scenario import QUARTERS, START_STATE

THRESHOLDS = [i / 10 for i in range(11)]


@pytest.mark.parametrize("stack", ["vision", "hybrid", "fusion"])
def test_threshold_trades_recall_for_precision(stack):
    pts = [engine.operating_point(stack, t, 0) for t in THRESHOLDS]
    for a, b in zip(pts, pts[1:]):
        assert b["recall"] <= a["recall"] + 1e-9
        assert b["precision"] >= a["precision"] - 1e-9


@pytest.mark.parametrize("t", THRESHOLDS)
def test_sensors_raise_the_curve(t):
    v, h, f = (engine.operating_point(s, t, 0) for s in ("vision", "hybrid", "fusion"))
    assert v["recall"] <= h["recall"] <= f["recall"]


def test_better_stack_needs_fewer_flags_at_permit():
    flags = [engine.night(s, engine.threshold_for_recall(s, 0), 0, 40, 4)["flags"] for s in ("vision", "hybrid", "fusion")]
    assert flags[0] > flags[1] > flags[2]
    assert abs(flags[0] - 211) < 5   # the number Dana quotes


def test_fog_data_raises_curve():
    for t in THRESHOLDS:
        assert engine.operating_point("vision", t, 2)["recall"] >= engine.operating_point("vision", t, 0)["recall"]


def _d(**kw):
    d = {"threshold": 0.3, "team": 4, "fog_service": "operate", "invest": "none", "measure": "incidents"}
    d.update(kw)
    return d


def test_incident_reports_undercount():
    _, r = engine.step(dict(START_STATE), _d(), QUARTERS[0])
    assert r["counts"]["incidents"] < r["counts"]["fn"]
    assert r["measured"]["fn"] is None
    _, r2 = engine.step(dict(START_STATE), _d(measure="replay"), QUARTERS[0])
    assert r2["measured"]["fn"] == r2["counts"]["fn"]


def test_deterministic():
    assert engine.step(dict(START_STATE), _d(), QUARTERS[0]) == engine.step(dict(START_STATE), _d(), QUARTERS[0])


def test_more_operators_fewer_stalls():
    t = engine.threshold_for_recall("vision", 0)
    _, small = engine.step(dict(START_STATE), _d(threshold=t, team=4), QUARTERS[0])
    _, big = engine.step(dict(START_STATE), _d(threshold=t, team=8), QUARTERS[0])
    assert small["counts"]["stalls"] > big["counts"]["stalls"] == 0 or big["counts"]["stalls"] < 20
    assert big["costs"]["remote_team"] > small["costs"]["remote_team"]


def test_pause_loses_fares_and_has_no_fog_risk():
    _, run = engine.step(dict(START_STATE), _d(), QUARTERS[0])
    _, pause = engine.step(dict(START_STATE), _d(fog_service="pause"), QUARTERS[0])
    assert pause["revenue"] < run["revenue"] and pause["counts"]["fn"] == 0


def test_upgrades_take_effect_next_quarter():
    s, _ = engine.step(dict(START_STATE), _d(invest="radar"), QUARTERS[0])
    assert s["stack"] == "hybrid"
    s, _ = engine.step(dict(START_STATE), _d(invest="lidar"), QUARTERS[1])
    assert s["stack"] == "fusion" and s["retrofit"]
    s2, r = engine.step(s, _d(), QUARTERS[2])
    assert any("shop" in n for n in r["notes"]) and not s2["retrofit"]


def test_labeling_needs_fog_operations():
    s, _ = engine.step(dict(START_STATE), _d(invest="fog_data"), QUARTERS[0])
    assert s["fog_data"] == 1
    s, r = engine.step(dict(START_STATE), _d(invest="fog_data", fog_service="pause"), QUARTERS[0])
    assert s["fog_data"] == 0 and r["costs"]["upgrade"] == 0


def test_bold_threshold_causes_close_calls():
    _, careful = engine.step(dict(START_STATE), _d(threshold=engine.threshold_for_recall("vision", 0), team=8), QUARTERS[3])
    _, bold = engine.step(dict(START_STATE), _d(threshold=0.6), QUARTERS[3])
    assert bold["counts"]["incidents"] > careful["counts"]["incidents"]
    assert bold["permit"]["recall_ok"] is False and careful["permit"]["recall_ok"] is True
