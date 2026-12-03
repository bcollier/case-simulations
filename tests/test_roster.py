"""Class codes (fogline/roster.py): signed, case-insensitive, and impossible to guess."""
import pytest

from fogline import config, roster


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    monkeypatch.setattr(config, "CODE_SECRET", "test-secret")


def test_course_slug():
    assert roster.course_slug("45-884") == "45884"
    assert roster.course_slug("AI for Biz Leaders") == "AIFORBIZ"


def test_codes_round_trip_and_are_unique():
    codes = roster.class_codes("45-884", 40)
    assert len(set(codes)) == 40
    assert all(roster.parse_code(c) == ("45884", i) for i, c in enumerate(codes, 1))
    assert roster.parse_code(codes[6].lower()) == ("45884", 7)


def test_codes_depend_on_the_secret(monkeypatch):
    code = roster.make_code("45-884", 3)
    monkeypatch.setattr(config, "CODE_SECRET", "another-secret")
    assert roster.parse_code(code) is None


@pytest.mark.parametrize("bad", ["", "45884", "45884-03", "45884-03-XXXX", "45884-3-ABCD", "TOO-LONG-COURSE-01-ABCD"])
def test_bad_codes_do_not_parse(bad):
    assert roster.parse_code(bad) is None


def test_class_size_and_course_are_checked():
    with pytest.raises(ValueError):
        roster.class_codes("45-884", 0)
    with pytest.raises(ValueError):
        roster.class_codes("45-884", roster.MAX_CLASS_SIZE + 1)
    with pytest.raises(ValueError):
        roster.make_code("--", 1)


@pytest.mark.parametrize("name,ok", [("Ana", True), ("José", True), ("O'Neill-Núñez", True), ("Mary Ann", True),
                                     ("", False), ("3vil", False), ("<script>", False), ("x" * 41, False)])
def test_names(name, ok):
    assert roster.valid_name(name) is ok
