"""Sam the mentor (fogline/mentor.py) and the board debrief (fogline/debrief.py)."""
from fogline import debrief, llm, mentor
from helpers import new_run, played_run


# ---------- mentor ----------

def test_context_describes_where_the_student_is():
    run = played_run([{"threshold": 0.3, "team": 5}])
    text = mentor.context(run, "planning Q2")
    assert "Phase: quarter" in text and "planning Q2" in text
    assert "Quarters played: 1 of 4" in text and "Last quarter Q1 Winter" in text
    assert "Open leads:" in text


def test_context_says_paused_when_fog_service_was_paused():
    assert "paused fog nights" in mentor.context(played_run([{"fog_service": "pause"}]), "")


def test_ask_offline_gives_a_useful_fallback():
    run = new_run()
    reply = mentor.ask(run, "what now?", "investigate")
    assert "mentor is offline" in reply
    assert [t["role"] for t in run["mentor"]] == ["student", "mentor"]


def test_ask_caps_the_conversation(monkeypatch):
    monkeypatch.setattr(mentor, "MAX_TURNS", 1)
    run = new_run()
    mentor.ask(run, "one", "")
    assert "talked a lot" in mentor.ask(run, "two", "")


def test_ask_sends_context_with_the_latest_question(monkeypatch):
    seen = {}

    def fake(system, messages, schema, model, **kw):
        seen.update(messages=messages, purpose=kw.get("purpose"))
        return {"reply": " Talk to Marco. "}

    monkeypatch.setattr(llm, "json_call", fake)
    run = new_run(mentor=[{"role": "mentor", "text": "Hi, it's Sam.", "greeting": 0}])
    assert mentor.ask(run, "who first?", "investigate") == "Talk to Marco."
    assert seen["purpose"] == "mentor"
    assert seen["messages"][0]["role"] == "user"                     # greeting-first conversations still open with a user turn
    assert "WHERE THE STUDENT IS NOW" in seen["messages"][-1]["content"]


# ---------- debrief ----------

def test_run_facts_include_true_numbers_but_no_identity():
    run = played_run([{"measure": "replay"}, {"fog_service": "pause"}])
    run["plan"] = {"choice": "team", "why": "capacity"}
    text = debrief.run_facts(run)
    assert "Opening plan: team" in text and "true check rate" in text and "paused service" in text
    assert "tester" not in text and "45-884" not in text


def test_next_step_follows_the_plan_and_scores_at_the_verdict(monkeypatch):
    stages = []

    def fake(user, run, stage):
        stages.append(stage)
        if stage == "verdict":
            return {"text": "Solid year.", "question_type": "none", "verdict": "Solid year.",
                    "scores": [{"answer_index": 0, "evidence": 2, "tradeoff": 1, "change_mind": 1, "quote": "x"}]}
        return {"text": f"Q at {stage}", "question_type": "measurement", "scores": [], "verdict": ""}

    monkeypatch.setattr(debrief, "_call", fake)
    run = played_run([{}])
    for answer in ["", "a1", "a2", "a3", "a4", "a5"]:
        if answer:
            run["debrief"]["turns"].append({"role": "student", "text": answer})
        turn = debrief.next_step(run)
    assert stages == debrief.PLAN and turn["stage"] == "verdict"
    assert run["debrief"]["verdict"] == "Solid year." and debrief.rubric_average(run) == 4


def test_offline_debrief_asks_a_question_then_gives_an_offline_verdict():
    run = played_run([{}])
    first = debrief.next_step(run)
    assert first["stage"] == "summary_q1" and "Offline mode" in first["text"]
    assert debrief.rubric_average(run) is None


def test_debrief_falls_back_offline_when_the_model_declines(monkeypatch):
    def refuse(*a, **k):
        raise llm.Unavailable("refusal")
    monkeypatch.setattr(llm, "json_call", refuse)
    assert "Offline mode" in debrief.next_step(played_run([{}]))["text"]
