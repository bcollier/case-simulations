"""Character interviews (fogline/characters.py): prompts, offline replies, the notebook and leads."""
from fogline import characters, llm
from fogline.scenario import FACT_LABELS, LEADS
from helpers import new_run

MARCO = characters.BY_ID["marco"]


def test_system_prompt_carries_persona_facts_secrets_and_rules():
    p = characters.system_prompt(MARCO)
    assert MARCO["name"] in p and MARCO["persona"] in p
    assert all(f in p for f in MARCO["facts"])
    assert all(f"[{k}]" in p for k in MARCO["secrets"])
    assert "at most ONE secret" in p and "Never invent numbers" in p


def test_offline_hello_reveals_nothing():
    run = new_run()
    out = characters.chat(run, "marco", "hello")
    assert out["revealed"] == [] and run["notebook"] == []
    assert [t["role"] for t in run["chats"]["marco"]] == ["student", "character"]


def test_offline_matching_question_reveals_one_fact_into_the_notebook():
    run = new_run()
    out = characters.chat(run, "marco", "How many flags can one operator answer on a fog night?")
    assert out["revealed"] == ["op_capacity"] and run["notebook"] == ["op_capacity"]
    assert out["revealed_labels"] == [FACT_LABELS["op_capacity"]]


def test_notebook_has_no_duplicates():
    run = new_run()
    for _ in range(2):
        characters.chat(run, "marco", "How many flags can one operator answer on a fog night?")
    assert run["notebook"] == ["op_capacity"]


def test_turn_limit_ends_the_interview(monkeypatch):
    monkeypatch.setattr(characters, "MAX_TURNS", 2)
    run = new_run()
    characters.chat(run, "marco", "a")
    characters.chat(run, "marco", "b")
    out = characters.chat(run, "marco", "c")
    assert out["turns_left"] == 0 and "get back to work" in out["reply"]


def test_model_reveals_are_filtered_to_this_character_and_capped_at_one(monkeypatch):
    seen = {}

    def fake(system, messages, schema, model, **kw):
        seen["messages"] = messages
        seen["purpose"] = kw.get("purpose")
        return {"reply": " Sure. ", "revealed": ["radar_price", "op_cost", "op_capacity"]}

    monkeypatch.setattr(llm, "json_call", fake)
    run = new_run()
    out = characters.chat(run, "marco", "capacity and cost?")
    assert out["reply"] == "Sure." and out["revealed"] == ["op_cost"]   # radar_price is Yuki's
    assert seen["purpose"] == "interview:marco"


def test_conversation_opened_by_a_greeting_starts_with_a_user_turn(monkeypatch):
    seen = {}
    monkeypatch.setattr(llm, "json_call", lambda s, m, *a, **k: seen.setdefault("m", m) and {"reply": "ok", "revealed": []})
    run = new_run(chats={"marco": [{"role": "character", "text": "Hey, welcome.", "revealed": [], "greeting": 0}]})
    characters.chat(run, "marco", "hi")
    roles = [m["role"] for m in seen["m"]]
    assert roles == ["user", "assistant", "user"]


def test_notebook_entries_carry_labels_and_who_said_it():
    run = new_run(notebook=["op_capacity", "radar_price"])
    entries = {e["id"]: e for e in characters.notebook_entries(run)}
    assert entries["op_capacity"]["who"] == "marco" and entries["radar_price"]["who"] == "yuki"
    assert entries["op_capacity"]["label"] == FACT_LABELS["op_capacity"]


def test_open_leads_filter_by_quarter_and_mark_done():
    before_q1 = characters.open_leads(new_run(), 0)
    assert {l["id"] for l in before_q1} == {l["id"] for l in LEADS if l["quarter"] == 0}
    run = new_run(notebook=["op_capacity", "op_cost"])
    done = {l["id"]: l["done"] for l in characters.open_leads(run, 4)}
    assert done["capacity"] is True and done["finale"] is False
    assert len(done) == len(LEADS)


def test_prompt_lists_what_the_student_learned_from_others_and_who_they_have_not_met():
    run = {"notebook": ["sensor_effect", "op_capacity"], "chats": {"dana": [{"role": "student", "text": "hi"}]}}
    p = characters.system_prompt(MARCO, run)
    assert "[sensor_effect] from Dana Osei" in p          # Dana's fact, visible to Marco
    assert "[op_capacity] from" not in p                  # Marco's own secret is not repeated as 'learned from others'
    assert "NOT talked to yet" in p and "Dana Osei" not in p.split("NOT talked to yet")[1].split("\n")[0]


def test_points_to_keeps_only_notes_the_student_has(monkeypatch):
    run = {"notebook": ["sensor_effect"], "chats": {}}
    monkeypatch.setattr(characters.llm, "json_call", lambda *a, **k: {
        "reply": "Dana's numbers are in your notes.", "revealed": [], "points_to": ["sensor_effect", "radar_price", "op_cost"]})
    out = characters.chat(run, "marco", "I have Dana's numbers")
    assert out["points_to"] == ["sensor_effect"]
    assert run["chats"]["marco"][-1]["points_to"] == ["sensor_effect"]


def test_wrap_up_records_the_goodbye_and_a_valid_next_person(monkeypatch):
    run = {"notebook": [], "chats": {}}
    monkeypatch.setattr(characters.llm, "json_call", lambda *a, **k: {
        "reply": "I've got to run. Go see Dana.", "revealed": [], "points_to": [], "wrap_up": True, "send_to": "dana"})
    out = characters.chat(run, "marco", "Thanks, that's all")
    assert out["ended"] is True and out["send_to"] == "dana"
    assert run["chats"]["marco"][-1]["ended"] is True


def test_wrap_up_ignores_unknown_or_self_referral(monkeypatch):
    run = {"notebook": [], "chats": {}}
    monkeypatch.setattr(characters.llm, "json_call", lambda *a, **k: {
        "reply": "Bye.", "revealed": [], "points_to": [], "wrap_up": True, "send_to": "marco"})
    assert characters.chat(run, "marco", "bye")["send_to"] is None


def test_prompt_lists_what_is_still_needed_from_others():
    p = characters.system_prompt(MARCO, {"notebook": [], "chats": {}})
    assert "still need to find out from others" in p and "(Dana Osei knows, id dana)" in p
