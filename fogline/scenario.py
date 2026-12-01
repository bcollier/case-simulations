"""Scenario content for The Fog Line: start state, quarters, costs, evidence
cards, expert briefings and the pre/post check. Numbers are illustrative and
anchored loosely on the case exhibits (sensor costs, ~18% airbag-only capture).
"""

START_STATE = {
    "stack": "vision",
    "cars": 140,
    "cash": 20_000_000,
    "trust": 80.0,
    "rider_rating": 4.6,
    "fog_data": 0,
    "offline_quarters": 0,
}

STACKS = {
    "vision": {"label": "A · Vision", "sensor_cost": 500, "note": "Tesla's bet: cameras + neural nets"},
    "hybrid": {"label": "C · Hybrid", "sensor_cost": 3_000, "note": "cameras + radar"},
    "fusion": {"label": "B · Fusion", "sensor_cost": 15_000, "note": "Waymo's bet: + lidar + maps"},
}

INVESTMENTS = {
    "none": {"label": "Nothing", "note": "keep the cash"},
    "fog_data": {"label": "Rare-case fog data", "note": "$300K · fog curve up a little"},
    "radar": {"label": "Add radar → hybrid", "note": "$3K per car · fog curve up"},
    "lidar": {"label": "Add lidar → fusion", "note": "per-car price varies by quarter · 1 quarter offline"},
}

STAGES = ["Data", "Prediction", "Judgment", "Action", "Outcome"]

QUARTERS = [
    {"n": 1, "name": "Q1 Winter", "fog_nights": 9,
     "briefing": "Winter in Pittsburgh: 11 snow days and 6 fog nights forecast. Rider complaints about phantom braking are up 20% across the industry.",
     "event": "Feb 11–13 ice storm + river fog: 9 fog nights, 3 more than forecast.",
     "clear_miles_per_car": 14_000, "fog_miles_per_car": 2_600,
     "hazards_per_100k": {"clear": 10, "fog": 18}, "lidar_price_per_car": 15_000, "seed": 1101},
    {"n": 2, "name": "Q2 Spring", "fog_nights": 4,
     "briefing": "Lidar unit prices just fell about 60%. Your camera-stack vendor offers a new model that is better in fog, but cannot explain why.",
     "event": "Spring rain; fewer fog nights. The lidar price drop holds.",
     "clear_miles_per_car": 15_500, "fog_miles_per_car": 1_400,
     "hazards_per_100k": {"clear": 10, "fog": 18}, "lidar_price_per_car": 6_000, "seed": 1102},
    {"n": 3, "name": "Q3 Summer–fall", "fog_nights": 3,
     "briefing": "Sun-glare season on the Parkway. Your insurer asks what you measure before it renews.",
     "event": "Glare at sunrise and sunset; low fog. The insurer wants your logging policy in writing.",
     "clear_miles_per_car": 16_000, "fog_miles_per_car": 1_100,
     "hazards_per_100k": {"clear": 10, "fog": 18}, "lidar_price_per_car": 6_000, "seed": 1103},
    {"n": 4, "name": "Q4 Winter", "fog_nights": 11,
     "briefing": "Dense river-fog season. This is the last quarter before the board reviews your plan.",
     "event": "11 fog nights along the rivers, the most of the year.",
     "clear_miles_per_car": 13_500, "fog_miles_per_car": 3_000,
     "hazards_per_100k": {"clear": 10, "fog": 18}, "lidar_price_per_car": 6_000, "seed": 1104},
]

EVIDENCE_CARDS = [
    {"id": "tesla_rate", "title": "Autopilot: 1 crash per 7.44M miles vs. 1 per 1.51M without", "source": "Tesla report",
     "key": "discount", "why": "Airbag-only numerator (~18% of crashes) over supervised, mostly highway miles."},
    {"id": "waymo_92", "title": "92% fewer pedestrian-injury crashes than human drivers", "source": "Waymo · peer-reviewed",
     "key": "discount", "why": "Real, but from geofenced Sun Belt cities, not Pittsburgh in February."},
    {"id": "camera_drop", "title": "Camera performance drops 40–60% in rain and snow", "source": "Industry estimate",
     "key": "trust", "why": "The direction is well established even if the exact number is soft."},
    {"id": "more_miles", "title": "\"More fleet miles will fix fog on their own\"", "source": "Vendor sales deck",
     "key": "reject", "why": "Ordinary highway miles add very few fog-at-night pedestrians."},
    {"id": "pilot_40", "title": "Winter pilot: 3 disengagements in 40 fog miles", "source": "Your pilot",
     "key": "discount", "why": "40 miles is far too small a sample to estimate a rate."},
    {"id": "lidar_price", "title": "Lidar unit prices fell to $150–4,000", "source": "Market report",
     "key": "trust", "why": "A documented price trend; it changes the cost of raising the curve."},
]

EXPERTS = [
    {"id": "dana", "name": "Dana Osei", "role": "Safety validation engineer", "card": "tesla_rate",
     "dialogue": [
         ("you", "Tesla says 1 crash per 7.44M miles on Autopilot, and humans are about 1 per 1.5M. Isn't vision already 5x safer?"),
         ("them", "Before you compare, ask what each number counts. What triggers a crash report in that dataset?"),
         ("you", "Is it every crash, or only some?"),
         ("them", "Only crashes where an airbag fires: about 18% of police-reported crashes. The miles count everything, so the top and bottom of the ratio come from different populations."),
     ]},
    {"id": "marco", "name": "Marco Ruiz", "role": "Fleet operations manager", "card": "camera_drop",
     "dialogue": [
         ("you", "What actually goes wrong for the cars in winter?"),
         ("them", "Salt spray and fog. On a clear night the cameras are great. On the rivers in February the detector is guessing, so you either brake for shadows or miss people."),
         ("you", "Can't we just tune it to brake more?"),
         ("them", "You can. Then riders get thrown forward for nothing and the rating drops. Every threshold trades one kind of mistake for the other. Better sensors change the trade; a threshold only picks a point on it."),
     ]},
]

# Pre/post check. Form A is the pre-check, Form B the post-check (same skills, new numbers).
CHECK_ITEMS = {
    "A": [
        {"id": "q1", "lo": 1, "kind": "numbers",
         "prompt": "In one week a robotaxi's school-zone detector triggered 100 hard brakes: 40 for real children and 60 for shadows, bags or signs. It also failed to brake for 10 children (a safety driver took over). What are its precision and recall?",
         "fields": ["precision", "recall"], "answer": {"precision": 0.40, "recall": 0.80}},
        {"id": "q2", "lo": 1, "kind": "choice",
         "prompt": "Missing a fraudulent charge costs a bank 50x more than wrongly blocking a card. Compared with the default 0.5 threshold, what should the bank do?",
         "options": ["Raise the threshold; precision falls", "Raise the threshold; precision rises",
                     "Lower the threshold; precision falls", "Lower the threshold; precision rises"],
         "answer": 2},
        {"id": "q3", "lo": 2, "kind": "sort",
         "prompt": "A car's \"camera degraded\" warning. Match each statement to its stage.",
         "statements": ["Visibility score 0.31: the cameras are probably impaired by glare",
                        "We warn the driver whenever the score is below 0.40",
                        "Add a heated, glare-shielded camera housing",
                        "The car slows down and chimes"],
         "stages": ["Data", "Prediction", "Judgment", "Action"],
         "answer": ["Prediction", "Judgment", "Data", "Action"]},
        {"id": "q4", "lo": 3, "kind": "choice",
         "prompt": "A sidewalk delivery robot must catch at least 95% of pedestrians at night. At that recall its precision is 0.20, so robots stop constantly for nothing. What helps?",
         "options": ["Retune the threshold: raise it until false stops fall",
                     "Retune the threshold: lower it to catch more pedestrians",
                     "Buy a better perception model, because retuning only moves along the same curve",
                     "Nothing: at 95% recall, 0.20 precision is unavoidable"],
         "answer": 2},
        {"id": "q5", "lo": 4, "kind": "choice",
         "prompt": "A chatbot vendor reports \"complaints fell 80%\" after a redesign that also moved the feedback button into a hidden menu. What is the main problem?",
         "options": ["The sample of chats is too small",
                     "The numerator changed: fewer people can complain, so before and after count different populations",
                     "Complaints are not a business metric",
                     "Nothing: an 80% drop is large enough to be real"],
         "answer": 1},
    ],
    "B": [
        {"id": "q1", "lo": 1, "kind": "numbers",
         "prompt": "A bus-lane camera flagged 120 cars in a month: 90 were really in the bus lane and 30 were not. It missed 30 other cars that were in the lane. What are its precision and recall?",
         "fields": ["precision", "recall"], "answer": {"precision": 0.75, "recall": 0.75}},
        {"id": "q2", "lo": 1, "kind": "choice",
         "prompt": "A lender's default model: wrongly rejecting a good borrower costs 5x more than approving one who later defaults. Compared with the default 0.5 threshold for \"reject\", what should the lender do?",
         "options": ["Raise the reject threshold; precision of rejections rises", "Raise the reject threshold; precision falls",
                     "Lower the reject threshold; precision rises", "Lower the reject threshold; precision falls"],
         "answer": 0},
        {"id": "q3", "lo": 2, "kind": "sort",
         "prompt": "A lane-keeping assistant. Match each statement to its stage.",
         "statements": ["Add a second camera behind the windshield",
                        "72% chance the car is drifting out of its lane",
                        "The steering wheel nudges the car back",
                        "We nudge the wheel whenever the chance is above 60%"],
         "stages": ["Data", "Prediction", "Judgment", "Action"],
         "answer": ["Data", "Prediction", "Action", "Judgment"]},
        {"id": "q4", "lo": 3, "kind": "choice",
         "prompt": "A warehouse robot's collision detector catches 99% of people, but at that setting it stops every few minutes for boxes. Managers want both: catch people and stop less. What helps?",
         "options": ["Raise the threshold", "Lower the threshold",
                     "A better sensor or more training data on boxes vs. people, because the threshold alone only trades one error for the other",
                     "Turn the detector off during busy shifts"],
         "answer": 2},
        {"id": "q5", "lo": 4, "kind": "choice",
         "prompt": "A city reports that robotaxi crashes per million miles fell 60% the year it switched from police reports to counting only crashes where an airbag deployed. What is the main problem?",
         "options": ["Robotaxis improved by about 60%", "The numerator now counts a different, smaller set of crashes, so the rates are not comparable",
                     "Police reports are always wrong", "Miles driven should not be in the denominator"],
         "answer": 1},
        {"id": "q6", "lo": 5, "kind": "text",
         "prompt": "A city asks whether to let delivery robots on sidewalks at night. In 3–4 sentences: recommend yes, no, or yes-with-conditions; cite evidence; name who bears each kind of error; and say what result would change your mind."},
    ],
}

DEBRIEF_QUESTION_TYPES = {
    "reconstruct": "Pick the quarter where the student's 'we expect' line and the outcome split furthest apart; ask what they believed then and what should have changed their mind sooner.",
    "measurement": "Use their reported vs. true missed pedestrians; ask them to design the report they wish they had: what it counts, who collects it, who would object.",
    "stakeholder": "Ask them to write the first sentences of a reply to a rider or city council member affected by a specific quarter's errors.",
    "counterfactual": "Ask them to replay a specific quarter with a different investment or threshold: what gets better, what gets worse, who notices first.",
    "judgment": "Quote their implied fog ratio (1 missed pedestrian = N phantom brakes) and ask them to defend that number to a city council member, then to a rider.",
    "transfer": "Ask them to name an AI product where errors are probably undercounted the same way (its version of airbag-only logging).",
}
