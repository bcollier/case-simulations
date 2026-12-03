"""Builders for test data: decisions and runs in the shapes the game uses."""
import copy

from fogline import engine, game
from fogline.scenario import START_STATE

ADMIN_KEY = "test-admin-key"


def decision(**overrides) -> dict:
    """A complete, valid quarter decision with sensible defaults."""
    d = {"threshold": 0.3, "team": 4, "fog_service": "operate", "invest": "none", "measure": "incidents",
         "main_lever": "team", "main_stage": "Action", "note": "test"}
    d.update(overrides)
    return d


def new_run(**overrides) -> dict:
    """A run dict as the API creates it, before any quarter is played."""
    run = {"id": "0" * 32, "student": "Tess Tester", "course": "45-884", "started": 0.0, "phase": "quarter",
           "state": copy.deepcopy(START_STATE), "quarters": [], "evidence": {}, "plan": None,
           "notebook": [], "chats": {}, "pre": None, "post": None}
    run.update(overrides)
    return run


def played_run(decisions: list) -> dict:
    """A run with one quarter played per decision (through game.play_quarter)."""
    run = new_run()
    for d in decisions:
        game.play_quarter(run, decision(**d))
    return run


def permit_threshold(state: dict = None) -> float:
    s = state or START_STATE
    return engine.threshold_for_recall(s["stack"], s["fog_data"])
