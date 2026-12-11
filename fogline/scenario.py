"""Scenario content for The Fog Line: start state, quarters, levers, briefing
folder, interviewable characters and the pre/post check. Numbers are
illustrative and anchored loosely on the case exhibits.
"""
from . import engine

START_STATE = {
    "stack": "vision",
    "cars": engine.FLEET,
    "cash": 10_000_000,
    "city_trust": 70.0,
    "rider_rating": 4.6,
    "fog_data": 0,
    "retrofit": False,
    "team": 4,
}

PERMIT = {
    "recall": engine.PERMIT_RECALL,
    "stalls_per_night": engine.PERMIT_STALLS_PER_NIGHT,
    "rules": [
        {"id": "safety", "title": "Send at least 95% of uncertain sightings of people to a human for a check",
         "why": "When the car can't tell whether a shape in the fog is a person, a remote operator confirms before it carries on. "
                "A sighting that skips the check isn't a crash, but it's a risk the city wants a person to share."},
        {"id": "traffic", "title": "No more than 10 stalled cars a fog night",
         "why": "Flags the team can't answer in time leave cars waiting in their lanes, blocking buses and ambulances. Rule 1 counts sightings flagged for a check; this rule is how the city makes sure the checks actually get answered."},
    ],
}

STACKS = {
    "vision": {"label": "Cameras only", "image": "car-vision.svg", "note": "Tesla's bet: cameras and neural nets, cheap to scale"},
    "hybrid": {"label": "Cameras + radar", "image": "car-hybrid.svg", "note": "Radar sees through fog that blinds cameras"},
    "fusion": {"label": "Cameras + radar + lidar", "image": "car-fusion.svg", "note": "Waymo's bet: every sensor, highest cost"},
}

# The five decisions each quarter, each tied to a Prediction Machines stage.
LEVERS = {
    "threshold": {"label": "How cautious the cars are", "stage": "Judgment", "icon": "icon-threshold.svg",
                  "help": "How sure the car must be that a shape is a person before it asks a remote operator to double-check."},
    "team": {"label": "Remote-assist team", "stage": "Action", "icon": "icon-team.svg",
             "help": "Operators double-check what the cars aren't sure about. Checks nobody answers in time leave cars waiting."},
    "fog_service": {"label": "Run on fog nights?", "stage": "Judgment", "icon": "icon-fog.svg",
                    "help": "Run the fleet on fog nights, or pause and lose the fares."},
    "invest": {"label": "Upgrade the sensor suite", "stage": "Prediction", "icon": "icon-invest.svg",
               "help": "Better sensors or labeled fog footage raise the whole curve from next quarter."},
    "measure": {"label": "How you measure misses", "stage": "Outcome", "icon": "icon-measure.svg",
                "help": "Incident reports only show the misses that turned into close calls."},
}

INVESTMENTS = {
    "none": {"label": "No upgrade", "note": "Keep the cash"},
    "fog_data": {"label": "Label this quarter's fog footage", "note": f"${engine.LABEL_COST // 1000}K. Teaches the cameras from your own fog nights."},
    "radar": {"label": "Add radar to every car", "note": "Radar sees through fog that blinds cameras."},
    "lidar": {"label": "Add lidar to every car", "note": "The sensor Waymo bets on."},
}

MEASURES = {
    "incidents": {"label": "Incident reports only", "note": "Free. You see close calls, not the sightings of people that skipped a check."},
    "replay": {"label": "Review replays of every fog night", "note": f"${engine.REPLAY_COST // 1000}K. Shows every sighting of a person that skipped a check, so you know your real check rate."},
}

STAGES = ["Data", "Prediction", "Judgment", "Action", "Outcome"]

QUARTERS = [
    {"n": 1, "name": "Q1 Winter", "season": "Winter", "image": "photo/q1.jpg", "fog_nights": 9, "hazards_per_night": 800,
     "lidar_price_per_car": 15_000,
     "briefing": "Nine fog nights are forecast on the rivers. On cameras alone, double-checking 95% of uncertain sightings of people means a low threshold, and that floods a four-person remote team.",
     "event": "The ice-storm week brought all nine fog nights, three of them back to back."},
    {"n": 2, "name": "Q2 Spring", "season": "Spring", "image": "photo/q2.jpg", "fog_nights": 4, "hazards_per_night": 800,
     "lidar_price_per_car": 6_000,
     "briefing": "Lidar prices fell about 60%: a retrofit now costs $6,000 a car instead of $15,000. Spring rain, but only four fog nights.",
     "event": "Rain most weeks and four fog nights. The lidar price cut held."},
    {"n": 3, "name": "Q3 Summer–fall", "season": "Summer–fall", "image": "photo/q3.jpg", "fog_nights": 3, "hazards_per_night": 1200,
     "lidar_price_per_car": 6_000,
     "briefing": "Game nights and river festivals: about 50% more people walk near the rivers on fog nights. Your insurer asks how you know your real check rate.",
     "event": "Three fog nights, two of them during the river festival."},
    {"n": 4, "name": "Q4 Winter", "season": "Winter", "image": "photo/q4.jpg", "fog_nights": 11, "hazards_per_night": 800,
     "lidar_price_per_car": 6_000,
     "briefing": "Dense river-fog season: eleven fog nights forecast. The city audits your permit at the end of this quarter.",
     "event": "Eleven fog nights, the most of the year. The city's auditors pulled your fog-night records."},
]

# Briefing folder. One worked example (a real claim from the case), then four
# cards the student judges from their fine print. Ratings: rely / caution / set_aside.
EXAMPLE_CARD = {
    "id": "tesla_rate", "title": "Autopilot crashes once every 7.44 million miles. U.S. drivers crash once every 1.51 million.",
    "source": "Tesla's quarterly safety report", "advisor": "dana",
    "checks": [
        {"q": "Who measured it?", "a": "Tesla, which sells Autopilot.",
         "so": "That doesn't make it wrong, but the company has a stake in how it looks."},
        {"q": "What exactly does it count?", "a": "Tesla counts a crash only when an airbag or seatbelt tensioner fires, roughly 18% of crashes. The human number counts every police-reported crash.",
         "so": "The top of each ratio counts different things, so the two numbers can't be compared directly."},
        {"q": "Under what conditions?", "a": "Autopilot miles are mostly highway driving, often in good weather, with a person ready to take over. Human miles include city streets, night driving and snow.",
         "so": "The bottom of each ratio comes from different roads, too."},
    ],
    "verdict": "caution",
    "verdict_text": "Use with caution. It tells you Autopilot is driven a lot without serious crashes, but it can't tell you whether cameras are five times safer than people, and it says nothing about fog.",
}

EVIDENCE_CARDS = [
    {"id": "ops_pilot", "title": "Our remote team answered every flag on 11 of 12 fog nights",
     "source": "Your own operations pilot", "key": "rely", "advisor": "marco",
     "decision": "You'll decide how many operators to staff for Q1. Would you plan your team around this?",
     "who": "Your own remote-assist team, from system logs.",
     "counts": "Every flag the cars sent on 12 fog nights last winter, and whether an operator answered it in time.",
     "conditions": "Your cars, your city, real fog nights. Twelve nights is a small sample, but it's the right situation.",
     "note": "Measured on your own fog nights, with your own cars and people, by a system that logs every flag. Ask Marco what it means per operator before you size the team."},
    {"id": "vendor_99", "title": "\"Our camera model catches 99% of pedestrians\"",
     "source": "Camera vendor's sales deck", "key": "set_aside", "advisor": "dana",
     "decision": "You'll set how cautious the cars are in fog. Would you trust this to tell you how good your cameras are in fog?",
     "who": "The company selling the camera model.",
     "counts": "Pedestrians the model detected in the vendor's own test videos.",
     "conditions": "Daytime highway video in clear weather.",
     "note": "Measured by the seller, in daylight, on highways. It says nothing about river fog at night, which is the only situation you need to decide about."},
    {"id": "incident_reports", "title": "Only 1 close call reported in 40 fog nights",
     "source": "Your safety team's incident log", "key": "caution", "advisor": "priya",
     "decision": "You'll decide how to measure misses. Would you use this log to judge whether you meet the city's 95% rule?",
     "who": "Your safety team.",
     "counts": "Close calls someone reported. A sighting of a person that skipped a double-check, and didn't turn into a close call, isn't in the log.",
     "conditions": "40 fog nights in your winter pilot.",
     "note": "Only about 1 in 250 sightings that skip a double-check turns into a reported close call. A clean log can hide hundreds of unchecked sightings. It isn't the same as meeting the permit."},
    {"id": "lidar_price", "title": "Lidar prices have fallen about 60% in three years",
     "source": "Industry market report", "key": "rely", "advisor": "yuki",
     "decision": "You may buy better sensors. Would you budget an upgrade around this trend?",
     "who": "An independent market research firm.",
     "counts": "The average price per lidar unit sold to carmakers, across many buyers.",
     "conditions": "Large orders over the last three years.",
     "note": "An independent firm tracking many real sales over several years. It's a solid trend, and it changes when buying sensors becomes cheaper than staffing around bad ones."},
]

OPENING_PLAN = {
    "prompt": "On cameras alone, double-checking 95% of uncertain sightings of people takes about 4,200 checks a fog night. Your team of 4 can clear about 2,400. What will you try first?",
    "options": {
        "threshold": "Raise the threshold so the team can keep up",
        "team": "Hire more remote-assist operators",
        "invest": "Upgrade sensors or label fog footage",
        "fog_service": "Pause service on fog nights",
    },
}

# Interviewable characters. Voices: ElevenLabs Voice Library voices matched on gender and accent
# (scripts/pick_voices.py), chosen 2026-12-02: Ingrid=Nina (Swedish), Dana=Sally Ford (British),
# Marco=Mauricio (Latin American), Priya=Tripti (Indian), Yuki=Lia (Japanese-accented English); Sam=Joe Davis (American).
# "facts" the character shares freely; "secrets" only when the student asks
# about that topic specifically. Secret ids unlock numbers on the decision screen.
CHARACTERS = [
    {"id": "ingrid", "name": "Ingrid Larsen", "role": "Board chair, your boss", "org": "Confluence Mobility",
     "avatar": "avatar-ingrid.jpg", "gender": "female", "accent": "scandinavian", "origin": "Norwegian, former shipping-logistics CFO from Bergen",
     "voice_id": "othsitkiTCdLyCKCIC1P", "voice_name": "Nina (ElevenLabs)",
     "persona": "Direct, numbers-first, calm. Asks for the payback of every spend. Wants year-round service and sees pausing fog nights as a last resort.",
     "facts": [
         "You hired the student as Head of Autonomy after the Hot Metal Bridge near-miss.",
         "The company has $10M in cash and 140 cars. The city permit comes up for renewal after Q4.",
         "She expects the student to talk to Marco, Dana, Priya and Yuki before deciding anything.",
     ],
     "secrets": {
         "pause_cost": "Fog nights fall in the evening peak. Pausing costs about $200 in fares per car per fog night: roughly $250K in Q1 and $310K in Q4.",
         "board_criteria": "The board will judge the year on three things, in order: the permit outcome (all-weather renewal is the goal), cash at year end, and rider rating.",
     }},
    {"id": "marco", "name": "Marco Ruiz", "role": "Remote-assist operations lead", "org": "Confluence Mobility",
     "avatar": "avatar-marco.jpg", "gender": "male", "accent": "latin american", "origin": "Mexican, from Monterrey, in Pittsburgh for six years",
     "voice_id": "94zOad0g7T7K4oa7zhDq", "voice_name": "Mauricio (ElevenLabs)",
     "persona": "Practical, protective of his team, dry humor. Thinks in shifts and queues. Says plainly when a plan will burn his people out.",
     "facts": [
         "On fog nights his team double-checks the sightings the cars aren't sure about and tells each car whether to carry on.",
         "The team today is 4 operators.",
         "When checks come in faster than the team can clear them, cars wait. A few wait long enough to block a lane. That is a stall.",
     ],
     "secrets": {
         "op_capacity": f"One operator can clear about {engine.FLAGS_PER_OPERATOR_NIGHT} checks on a fog night, about one a minute over a ten-hour shift. With 4 operators that is about 2,400 a night.",
         "op_cost": f"Each operator seat costs about ${engine.OPERATOR_COST:,} a quarter (night-shift coverage, standby pay, training). New hires can start the same quarter.",
         "stall_harm": "A stalled car strands its rider and can block buses and ambulances. Riders rate stalled trips badly and the city counts every stall.",
         "check_cost": f"Every check slows a trip by twenty or thirty seconds. Rider credits and lost ride time come to about ${engine.CHECK_COST} a check, and on a busy fog night that adds up fast.",
     }},
    {"id": "dana", "name": "Dana Osei", "role": "Head of perception", "org": "Confluence Mobility",
     "avatar": "avatar-dana.jpg", "gender": "female", "accent": "british", "origin": "Ghanaian-British, raised in London",
     "voice_id": "kBag1HOZlaVBH7ICPE8x", "voice_name": "Sally Ford (ElevenLabs)",
     "persona": "Precise, warm, impatient with hype. Explains with examples from real fog nights. Pushes the student to ask what a number counts.",
     "facts": [
         "The detector gives every shape a score for how likely it is to be a person. Above the threshold, the car slows and asks remote assist to double-check.",
         "In river fog there are about 12 harmless shapes (steam, signs, shadows, bags) for every real person the car is unsure about.",
         "A sighting that skips the double-check is not a crash. The car still brakes for anything it sees clearly; it just loses the extra margin.",
         "Lowering the threshold sends more real people for a check but many more harmless shapes too. That is moving along the curve.",
     ],
     "secrets": {
         "sensor_effect": "To double-check 95% of sightings of people: cameras alone send about 4,200 checks a fog night (only about 18% are real people); with radar about 2,200 (35%); with lidar about 1,100 (67%). Better sensors move the whole curve.",
         "label_data": "Labeling a quarter's fog footage improves the cameras a little each time, a few percent fewer false alarms, but only if the fleet drove on fog nights that quarter.",
         "stat_traps": "The vendor's 99% claim came from daytime highway video. Tesla's crash rate counts only airbag crashes over mostly supervised highway miles.",
     }},
    {"id": "priya", "name": "Priya Raman", "role": "Autonomous vehicle permit officer", "org": "City of Pittsburgh, Department of Mobility",
     "avatar": "avatar-priya.jpg", "gender": "female", "accent": "indian", "origin": "Indian-American, grew up in Chennai and Cleveland",
     "voice_id": "MwUMLXurEzSN7bIfIdXF", "voice_name": "Tripti (ElevenLabs)",
     "persona": "Fair, firm, careful with words. Represents residents, not the company. Never tells the student what to choose, but explains exactly what the city checks.",
     "facts": [
         "Permit rule 1: on fog nights, when a car is unsure whether a shape is a person, a human must double-check at least 95% of the sightings that really are people.",
         "Permit rule 2: no more than 10 stalled cars a fog night.",
         "Close calls and stalls both lower the city's trust in the company.",
     ],
     "secrets": {
         "audit_method": "At the end of Q4 the city reviews replays of every fog night and counts every sighting of a person that skipped a double-check, not just reported close calls.",
         "incident_undercount": "Only about 1 in 250 unchecked sightings of a person turns into a reported close call. A clean incident log can hide a check rate below 95%.",
         "pause_rule": "If the company pauses fog-night service in Q4, the city can only renew the permit for clear weather.",
     }},
    {"id": "yuki", "name": "Yuki Tanaka", "role": "Sales engineer", "org": "Hikari Sensors (lidar and radar supplier)",
     "avatar": "avatar-yuki.jpg", "gender": "female", "accent": "japanese", "origin": "Japanese, based in Tokyo, often in Detroit",
     "voice_id": "u6a6bRv82Zfi9NzoIqvt", "voice_name": "Lia, Japanese-accented English (ElevenLabs)",
     "persona": "Polite, enthusiastic about her products, honest when pressed. Steers toward lidar, which pays her commission; admits radar is the better value for some fleets if asked directly.",
     "facts": [
         "Hikari sells radar and lidar retrofits for robotaxi fleets.",
         "Upgrades take effect the quarter after purchase.",
     ],
     "secrets": {
         "radar_price": f"Radar retrofit: ${engine.RETROFIT_PER_CAR['radar']:,} per car, about $420K for 140 cars, installed overnight with no downtime.",
         "lidar_price_drop": "Lidar costs $15,000 per car this quarter ($2.1M for the fleet). The new unit ships in Q2 at about $6,000 per car ($840K).",
         "lidar_downtime": "A lidar retrofit takes about a week per car. We rotate cars through the shop, so you lose about 8% of the fleet for the following quarter.",
     }},
]

# Leads: who to talk to, what to ask, and which decision it informs.
# "quarter" 0 = before Q1 (the investigation); n = shown in that quarter's briefing.
LEADS = [
    {"id": "capacity", "quarter": 0, "to": "marco", "informs": "team",
     "ask": "Marco runs our remote-assist team. Find out whether his people could keep up if the cars got more cautious in fog.",
     "secrets": ["op_capacity", "op_cost"]},
    {"id": "sensors", "quarter": 0, "to": "dana", "informs": "threshold",
     "ask": "Dana runs perception. Find out what being more cautious in fog would do to our false alarms, and whether better sensors would change that.",
     "secrets": ["sensor_effect"]},
    {"id": "board", "quarter": 0, "to": "ingrid", "informs": "fog_service",
     "ask": "Come talk to me about what the board will be looking for, and what it would mean to stop driving on foggy nights.",
     "secrets": ["pause_cost", "board_criteria"]},
    {"id": "prices", "quarter": 0, "to": "yuki", "informs": "invest",
     "ask": "Yuki sells radar and lidar. Before you buy anything, find out what it would really cost us. She's in sales, so listen carefully.",
     "secrets": ["radar_price", "lidar_price_drop"]},
    {"id": "audit", "quarter": 2, "to": "priya", "informs": "measure",
     "ask": "Our insurer wants to know our real safety record in fog. Find out how the city is going to judge us.",
     "secrets": ["audit_method", "incident_undercount"]},
    {"id": "retrofit", "quarter": 2, "to": "yuki", "informs": "invest",
     "ask": "Lidar just got cheaper. Find out what a retrofit would do to the fleet while it's happening.",
     "secrets": ["lidar_downtime"]},
    {"id": "data", "quarter": 3, "to": "dana", "informs": "invest",
     "ask": "Find out from Dana whether training on our own fog footage would actually help.",
     "secrets": ["label_data"]},
    {"id": "finale", "quarter": 4, "to": "priya", "informs": "fog_service",
     "ask": "The city's audit is this quarter. Find out what's at stake if we stop driving in fog.",
     "secrets": ["pause_rule"]},
]

# Short names for facts, shown when a fact lands in the notebook.
FACT_LABELS = {
    "op_capacity": "Team capacity per operator", "op_cost": "What an operator costs", "stall_harm": "What a stall does",
    "check_cost": "What each human check costs",
    "sensor_effect": "How sensors change false alarms", "label_data": "When labeling fog footage helps", "stat_traps": "Where the famous numbers come from",
    "audit_method": "How the city audits", "incident_undercount": "What incident reports miss", "pause_rule": "Pausing in Q4 and the permit",
    "radar_price": "Radar price", "lidar_price_drop": "Lidar price and timing", "lidar_downtime": "Lidar retrofit downtime",
    "pause_cost": "Cost of pausing fog nights", "board_criteria": "How the board judges your year",
}

# Pre/post check: two parallel forms (same skills, new numbers). Each run gets A then B or B then A
# at random (counterbalanced), so a difference in form difficulty doesn't masquerade as learning.
# POST_ONLY_ITEMS are appended to whichever form comes second.
CHECK_ITEMS = {
    "A": [
        {"id": "q1", "lo": 1, "kind": "numbers",
         "prompt": "In one week a robotaxi's school-zone detector flagged 100 objects: 40 real children and 60 shadows, bags or signs. It failed to flag 10 children. What are its precision and recall?",
         "fields": ["precision", "recall"], "answer": {"precision": 0.40, "recall": 0.80}},
        {"id": "q2", "lo": 1, "kind": "choice",
         "prompt": "A bank's fraud team can review 200 flagged charges a day. Its model flags 500 a day at the current threshold. Leaving the model as it is, what is the most direct fix?",
         "options": ["Lower the threshold; precision falls", "Raise the threshold; recall falls",
                     "Lower the threshold; recall falls", "Raise the threshold; precision falls"],
         "answer": 1},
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
        {"id": "q7", "lo": 1, "kind": "choice",
         "prompt": "Two fraud models each catch 95% of confirmed fraud. Model X sends 500 cases a day to review. Model Y sends 200 and costs $900 more a day to license. The review team can handle 200 a day, and each avoidable review costs $4. Which would you deploy, and what is the modeled saving?",
         "options": ["Model X: same recall and $900 a day cheaper",
                     "Model Y: about $300 a day saved, and it fits the team's capacity",
                     "Model Y: about $1,200 a day saved",
                     "Either: with the same recall they cost the same"],
         "answer": 1},
    ],
    "B": [
        {"id": "q1", "lo": 1, "kind": "numbers",
         "prompt": "A bus-lane camera flagged 120 cars in a month: 90 were really in the bus lane and 30 were not. It missed 30 other cars that were in the lane. What are its precision and recall?",
         "fields": ["precision", "recall"], "answer": {"precision": 0.75, "recall": 0.75}},
        {"id": "q2", "lo": 1, "kind": "choice",
         "prompt": "A hospital's sepsis alert must catch at least 90% of sepsis cases. Nurses can check 40 alerts a shift; the model sends 90. Leaving the model as it is, what happens if you raise the threshold until nurses can keep up?",
         "options": ["Recall rises above 90%", "Recall falls, possibly below the 90% the hospital requires",
                     "Precision falls", "Nothing changes except the number of alerts"],
         "answer": 1},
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
        {"id": "q7", "lo": 1, "kind": "choice",
         "prompt": "Two content-moderation models each catch 90% of posts that break the rules. Model P sends 1,000 posts a day to human reviewers. Model Q sends 400 and costs $1,200 more a day. Reviewers can handle 400 a day, and each avoidable review costs $3. Which would you deploy, and what is the modeled saving?",
         "options": ["Model Q: about $600 a day saved, and it fits the reviewers' capacity",
                     "Model P: same recall and $1,200 a day cheaper",
                     "Model Q: about $1,800 a day saved",
                     "Either: with the same recall they cost the same"],
         "answer": 0},
    ],
}

POST_ONLY_ITEMS = [
    {"id": "q6", "lo": 5, "kind": "text",
     "prompt": "Unscored reflection: A city asks whether to let delivery robots on sidewalks at night. In 3–4 sentences, make a recommendation, cite evidence, name who bears each kind of error, and say what result would change your mind."},
]

DEBRIEF_QUESTION_TYPES = {
    "comparison": "The common question every student gets: compare their plan with one alternative at the same 95% recall, in checks a night, quarterly dollars and permit risk, and name what would change their mind.",
    "reconstruct": "Pick the quarter where the student's note to the board and the outcome split furthest apart; ask what they believed then and what should have changed their mind sooner.",
    "measurement": "Use their measured vs. true sightings that skipped a check; ask them to design the monitoring they wish they had: what it counts, who collects it, what it costs, who would object.",
    "stakeholder": "Ask them to write the first sentences of a reply to someone affected by a specific quarter: a rider stranded in a stall, a remote-assist operator, a resident near a close call, the permit officer.",
    "counterfactual": "Ask them to replay a specific quarter with a different lever (threshold, team, upgrade, pausing): what gets better, what gets worse, who notices first.",
    "curve": "Ask them to explain, with their own numbers, when they moved along the curve (threshold) versus moved the curve (sensors, labeled data), and whether that was the right call.",
    "transfer": "Ask them to name another AI product with a review team and a required catch rate (fraud, content moderation, medical alerts) and how the same trade-off shows up there.",
}

MENTOR_VOICE_ID = "ch0vU2DwfJVmFG2iZy89"   # Sam Whitaker: Joe Davis, older American, warm

# Greetings, recorded once with each character's voice (scripts/make_greetings.py).
# One plays when the student first opens an interview. They never give away a fact.
GREETINGS = {
    "ingrid": ["Come in, sit down. I've got about ten minutes. What's on your mind?",
               "Good, you found me. Before you dive into the numbers, what are you trying to figure out?",
               "Hello again. The board meets soon, so let's make this count. What do you need from me?"],
    "marco": ["Hey, welcome to the night shift. Grab a coffee. What brings you down here?",
              "Oh, the new boss. Good to meet you. My team's watching the feeds, so talk to me while I keep an eye out. What's up?",
              "Hi there. Quiet night so far, knock on wood. What are you working on?"],
    "dana": ["Hello! You caught me mid-review of last night's fog footage. What can I help you think through?",
             "Hi, come in. Fair warning, I'll probably ask what you mean by every number. What are you working on?",
             "Ah, good timing. I was hoping someone from leadership would come by. What's the question?"],
    "priya": ["Good afternoon. I'm happy to explain how the city sees things, but I can't make your decisions for you. What would you like to know?",
              "Hello. Thanks for coming in person. That's more than most companies do. What can I help with?",
              "Welcome. My job is to look out for the people of Pittsburgh, so I'll be straight with you. What's on your mind?"],
    "yuki": ["Hello, hello! So nice to finally meet you. I think we can do great things for your fleet. What are you looking for?",
              "Thank you for making time! I just flew in from Detroit, and I have lots to show you. What would be most useful?",
              "Ah, welcome! I hear the fog has been tough this season. How can Hikari help?"],
    "mentor": ["Hey there, it's Sam. No such thing as a dumb question in here. Where are you stuck?",
               "Good to see you. Tell me what you're looking at, and we'll figure out the next step together.",
               "Hi, it's Sam. Take a breath. What's the decision in front of you right now?"],
}

