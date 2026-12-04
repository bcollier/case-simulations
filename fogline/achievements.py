"""End-of-year badges based on the player's recorded decisions and discoveries."""

from . import game


def earned_investigator_badge(facts_found: int) -> bool:
    """Return True when the player found at least five facts, and False otherwise."""
    return facts_found >= 5


def for_run(run: dict) -> list[dict]:
    """Build the achievements shown below the completion certificate."""
    facts_found = len(run.get("notebook", []))
    replay_quarters = sum(1 for quarter in run["quarters"] if game.used_replay(quarter))
    return [
        {
            "title": "Curious Investigator",
            "description": "Uncover at least five facts in interviews.",
            "earned": earned_investigator_badge(facts_found),
        },
        {
            "title": "Replay Reviewer",
            "description": "Use replay review in at least two quarters with fog-night service.",
            "earned": replay_quarters >= 2,
        },
        {
            "title": "All-Weather Permit",
            "description": "Earn an all-weather permit at the year-end audit.",
            "earned": run["audit"]["outcome"] == "all_weather",
        },
    ]
