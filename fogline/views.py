"""What the student's browser receives: a run with hidden numbers removed, the
numbers they've uncovered in interviews, and their completion code."""
import hashlib
import hmac

from . import characters, config, engine, game, insights
from .scenario import QUARTERS

# Phases before the city's audit: true unflagged counts stay hidden unless the student paid for replay review.
HIDDEN_PHASES = ("story", "pre", "briefing", "investigate", "quarter")
# Phases before Q1: only the investigation leads are open.
BEFORE_Q1 = ("story", "pre", "briefing", "investigate")


def quarter_no(run: dict) -> int:
    """The quarter being planned (1-4); stays at 4 once the year is over."""
    return min(len(run["quarters"]) + 1, len(QUARTERS))


def completion_code(run_id: str) -> str:
    """The code students paste into Canvas: an HMAC of the run id, so it can't be guessed."""
    digest = hmac.new(config.CODE_SECRET.encode(), run_id.encode(), hashlib.sha256).hexdigest().upper()
    return f"FOG-{digest[:4]}-{digest[4:6]}"


def known_numbers(run: dict) -> dict:
    """Numbers the student has uncovered by interviewing; the decision screen shows only these."""
    notebook, quarter = set(run.get("notebook", [])), QUARTERS[quarter_no(run) - 1]
    # fact in the notebook -> (number it unlocks, value)
    unlocks = {
        "op_capacity": ("capacity_per_operator", engine.FLAGS_PER_OPERATOR_NIGHT),
        "op_cost": ("operator_cost", engine.OPERATOR_COST),
        "radar_price": ("radar_per_car", engine.RETROFIT_PER_CAR["radar"]),
        "lidar_price_drop": ("lidar_per_car", quarter["lidar_price_per_car"]),
        "lidar_downtime": ("lidar_downtime", engine.RETROFIT_DOWNTIME),
        "pause_cost": ("pause_per_car_night", engine.FOG_NIGHT_REVENUE_PER_CAR),
        "sensor_effect": ("sensor_compare", True),
        "incident_undercount": ("incident_share", engine.INCIDENT_SHARE),
        "audit_method": ("audit_counts_replays", True),
        "label_data": ("label_needs_fog", True),
        "pause_rule": ("pause_q4_clear_only", True),
        "check_cost": ("check_cost", engine.CHECK_COST),
    }
    return dict(value for fact, value in unlocks.items() if fact in notebook)


def student_label(run: dict) -> str:
    """How a run is identified on screens and reports: a name, a class code, or (older runs) an Andrew ID."""
    if run.get("class_code"):
        return "Class participant"
    return run.get("student") or run.get("andrew_id") or run.get("name", "")


def student_view(run: dict) -> dict:
    """The run as the student may see it: hidden numbers stay hidden until the audit."""
    v = {k: run.get(k) for k in ("id", "course", "phase", "state", "evidence", "plan", "notebook", "debrief", "audit")}
    v["forms"] = game.check_forms(run)
    v["uses_class_code"] = bool(run.get("access_code_id") or run.get("class_code"))
    v["student"] = student_label(run)
    hide = run["phase"] in HIDDEN_PHASES
    v["quarters"] = [game.visible(q) if hide else q for q in run["quarters"]]
    v["chats"] = run.get("chats", {})
    v["mentor"] = run.get("mentor", [])
    v["notes"] = characters.notebook_entries(run)
    v["leads"] = characters.open_leads(run, 0 if run["phase"] in BEFORE_Q1 else quarter_no(run))
    v["known"] = known_numbers(run)
    v["insights"] = insights.what_i_know(run, quarter_no(run))
    return v
