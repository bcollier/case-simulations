"""Golden-year snapshot: four fixed strategies must produce exactly the recorded results.

The engine, audit and scoring are deterministic, so any change to a single number, label
or note shows up here. If a change is intended (say, re-balancing a price), regenerate the
snapshot and explain the difference in the pull request:

    uv run --no-project --with-requirements requirements-dev.txt python tests/test_golden.py --update
"""
import json
import sys
from pathlib import Path

import golden_years

SNAPSHOT = Path(__file__).parent / "golden" / "years.json"


def _played() -> dict:
    """Play the strategies and normalize through JSON, the same way the snapshot was written."""
    return json.loads(json.dumps(golden_years.play(), sort_keys=True, default=str))


def test_every_strategy_matches_the_snapshot():
    expected, actual = json.loads(SNAPSHOT.read_text()), _played()
    assert actual.keys() == expected.keys()
    for name in expected:
        assert actual[name] == expected[name], f"strategy {name!r} no longer matches tests/golden/years.json"


def test_the_strategies_cover_every_kind_of_ending():
    outcomes = {s["audit"]["outcome"] for s in json.loads(SNAPSHOT.read_text()).values()}
    assert outcomes == {"all_weather", "conditions", "clear_only", "suspended"}


if __name__ == "__main__" and "--update" in sys.argv:
    sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]   # tests/ and the project root
    SNAPSHOT.write_text(json.dumps(golden_years.play(), indent=1, sort_keys=True, default=str) + "\n")
    print(f"wrote {SNAPSHOT}")
