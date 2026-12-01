"""The Fog Line: detector model and quarter step function.

HAND-WRITTEN CORE. Ben writes this file by hand (15-114 requirement).
Everything else in the app calls only the two functions below, so the rest of
the game works as soon as they are filled in. Until then the app runs on
`engine_placeholder.py`, which returns crude made-up numbers.

Run the contract tests with:  python -m pytest tests/test_engine.py
"""


def operating_point(stack: str, condition: str, threshold: float, fog_data: int) -> dict:
    """Where the pedestrian detector sits on its precision-recall curve.

    Args:
        stack: "vision", "hybrid" or "fusion".
        condition: "clear" or "fog".
        threshold: 0.0 to 1.0. 0 = brake for anything, 1 = brake only when sure.
        fog_data: how many quarters of rare-case fog data the company has bought (0-4).

    Returns:
        {"recall": float, "precision": float}, both between 0 and 1.

    Contract (checked by tests/test_engine.py):
        - Raising the threshold never raises recall and never lowers precision.
        - In fog, fusion >= hybrid >= vision on recall at the same precision.
        - Fog is never better than clear for the same stack and threshold.
        - Each quarter of fog data raises the fog curve a little, never the clear one.
    """
    raise NotImplementedError("Ben: write the detector curves here")


def step(state: dict, decision: dict, quarter: dict) -> tuple:
    """Advance the company one quarter.

    Args:
        state: the company before the quarter. Keys: "stack", "cars", "cash",
            "trust", "rider_rating", "fog_data", "offline_quarters".
        decision: what the student chose. Keys: "clear_threshold", "fog_threshold"
            (0-1), "invest" ("none", "fog_data", "radar", "lidar"), "telemetry"
            ("airbag" or "full").
        quarter: the scenario for this quarter from scenario.QUARTERS. Keys include
            "fog_nights", "clear_miles_per_car", "fog_miles_per_car",
            "hazards_per_100k" ({"clear": .., "fog": ..}), "event".

    Returns:
        (new_state, results), where results has:
            "clear" and "fog": {"tp", "fp", "fn_true", "fn_logged"} (ints)
            "cash_change", "trust_change", "rider_rating" (floats)
            "notes": list of short strings explaining what happened

    Contract (checked by tests/test_engine.py):
        - fn_logged <= fn_true; with telemetry "full", fn_logged == fn_true.
        - With telemetry "airbag", fn_logged is about 18% of fn_true (airbag-only numerator).
        - Investments cost money this quarter; "lidar" also takes the fleet offline
          for one quarter (offline_quarters).
        - More phantom brakes (fp) lowers rider_rating; more missed pedestrians
          (fn_true) lowers trust more than an equal number of phantom brakes.
        - The step is deterministic for the same inputs (use the quarter's seed if
          you add randomness).
    """
    raise NotImplementedError("Ben: write the quarter step function here")
