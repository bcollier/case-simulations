"""Class codes are random credentials and are matched case-insensitively."""
import pytest

from fogline import roster


def test_course_slug():
    assert roster.course_slug("45-884") == "45884"
    assert roster.course_slug("AI for Biz Leaders") == "AIFORBIZ"


def test_codes_round_trip_and_are_unique():
    codes = roster.class_codes("45-884", 40)
    assert len(set(codes)) == 40
    records = [roster.find_code(code) for code in codes]
    assert all(r["course"] == "45-884" and r["seat"] == i for i, r in enumerate(records, 1))
    assert len({r["offering"] for r in records}) == 1
    assert roster.find_code(codes[6].lower()) == records[6]


def test_batches_for_the_same_course_use_distinct_offerings_and_run_ids():
    first, second = (roster.find_code(roster.class_codes("45-884", 1)[0]) for _ in range(2))
    assert first["offering"] != second["offering"]
    assert first["run_id"] != second["run_id"]


@pytest.mark.parametrize("bad", ["", "45884", "45884-03", "45884-03-XXXX", "45884-3-ABCD", "TOO-LONG-COURSE-01-ABCD"])
def test_bad_codes_do_not_parse(bad):
    assert roster.find_code(bad) is None


def test_class_size_and_course_are_checked():
    with pytest.raises(ValueError):
        roster.class_codes("45-884", 0)
    with pytest.raises(ValueError):
        roster.class_codes("45-884", roster.MAX_CLASS_SIZE + 1)
    with pytest.raises(ValueError):
        roster.class_codes("--", 1)


@pytest.mark.parametrize("name,ok", [("Ana", True), ("José", True), ("O'Neill-Núñez", True), ("Mary Ann", True),
                                     ("", False), ("3vil", False), ("<script>", False), ("x" * 41, False)])
def test_names(name, ok):
    assert roster.valid_name(name) is ok
