"""Contract tests for Ben's hand-written engine (fogline/engine.py).
They skip until engine.py is implemented."""
import pytest

from fogline import engine
from fogline.scenario import QUARTERS, START_STATE

try:
    engine.operating_point("vision", "clear", 0.5, 0)
    READY = True
except NotImplementedError:
    READY = False

pytestmark = pytest.mark.skipif(not READY, reason="engine.py not written yet")
THRESHOLDS = [i / 10 for i in range(11)]


@pytest.mark.parametrize("stack", ["vision", "hybrid", "fusion"])
@pytest.mark.parametrize("condition", ["clear", "fog"])
def test_threshold_trades_recall_for_precision(stack, condition):
    pts = [engine.operating_point(stack, condition, t, 0) for t in THRESHOLDS]
    for a, b in zip(pts, pts[1:]):
        assert b["recall"] <= a["recall"] + 1e-9
        assert b["precision"] >= a["precision"] - 1e-9
    for p in pts:
        assert 0 <= p["recall"] <= 1 and 0 <= p["precision"] <= 1


@pytest.mark.parametrize("t", THRESHOLDS)
def test_fog_never_better_than_clear(t):
    for stack in ("vision", "hybrid", "fusion"):
        c, f = engine.operating_point(stack, "clear", t, 0), engine.operating_point(stack, "fog", t, 0)
        assert f["recall"] <= c["recall"] + 1e-9 and f["precision"] <= c["precision"] + 1e-9


@pytest.mark.parametrize("t", THRESHOLDS)
def test_fusion_beats_vision_in_fog(t):
    v, h, f = (engine.operating_point(s, "fog", t, 0) for s in ("vision", "hybrid", "fusion"))
    assert v["recall"] <= h["recall"] + 1e-9 <= f["recall"] + 2e-9


def test_fog_data_raises_fog_curve_only():
    for t in THRESHOLDS:
        assert engine.operating_point("vision", "fog", t, 2)["recall"] >= engine.operating_point("vision", "fog", t, 0)["recall"] - 1e-9
        assert engine.operating_point("vision", "clear", t, 2) == engine.operating_point("vision", "clear", t, 0)


def _decision(**kw):
    d = {"clear_threshold": 0.5, "fog_threshold": 0.4, "invest": "none", "telemetry": "airbag"}
    d.update(kw)
    return d


def test_step_logging_contract():
    _, r_air = engine.step(dict(START_STATE), _decision(), QUARTERS[0])
    _, r_full = engine.step(dict(START_STATE), _decision(telemetry="full"), QUARTERS[0])
    for c in ("clear", "fog"):
        assert r_air[c]["fn_logged"] <= r_air[c]["fn_true"]
        assert r_full[c]["fn_logged"] == r_full[c]["fn_true"]


def test_step_is_deterministic():
    a = engine.step(dict(START_STATE), _decision(), QUARTERS[0])
    b = engine.step(dict(START_STATE), _decision(), QUARTERS[0])
    assert a == b


def test_lidar_costs_money_and_takes_fleet_offline():
    s_none, r_none = engine.step(dict(START_STATE), _decision(), QUARTERS[0])
    s_lidar, r_lidar = engine.step(dict(START_STATE), _decision(invest="lidar"), QUARTERS[0])
    assert r_lidar["cash_change"] < r_none["cash_change"]
    assert s_lidar["stack"] == "fusion" and s_lidar["offline_quarters"] >= 1


def test_misses_hurt_trust_more_than_phantom_brakes():
    _, careful = engine.step(dict(START_STATE), _decision(fog_threshold=0.1), QUARTERS[3])
    _, bold = engine.step(dict(START_STATE), _decision(fog_threshold=0.9), QUARTERS[3])
    assert bold["fog"]["fn_true"] > careful["fog"]["fn_true"]
    assert bold["rider_rating"] >= careful["rider_rating"]
