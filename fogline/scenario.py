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
        {"id": "safety", "title": "Flag at least 95% of real hazards on fog nights",
         "why": "A hazard the car never flags is one only its default driving can handle."},
        {"id": "traffic", "title": "No more than 10 stalled cars a fog night",
         "why": "A flag nobody answers leaves the car stopped in its lane, blocking buses and ambulances."},
    ],
}

STACKS = {
    "vision": {"label": "Cameras only", "image": "car-vision.svg", "note": "Tesla's bet: cameras and neural nets, cheap to scale"},
    "hybrid": {"label": "Cameras + radar", "image": "car-hybrid.svg", "note": "Radar sees through fog that blinds cameras"},
    "fusion": {"label": "Cameras + radar + lidar", "image": "car-fusion.svg", "note": "Waymo's bet: every sensor, highest cost"},
}

# The five decisions each quarter, each tied to a Prediction Machines stage.
LEVERS = {
    "threshold": {"label": "Flag threshold", "stage": "Judgment", "icon": "icon-threshold.svg",
                  "help": "How sure the car must be that a shape is a hazard before it flags it to remote assist."},
    "team": {"label": "Remote-assist team", "stage": "Action", "icon": "icon-team.svg",
             "help": "Operators answer the car's flags on fog nights. A flag nobody answers becomes a stall."},
    "fog_service": {"label": "Fog-night service", "stage": "Judgment", "icon": "icon-fog.svg",
                    "help": "Run the fleet on fog nights, or pause and lose the fares."},
    "invest": {"label": "Upgrade", "stage": "Prediction", "icon": "icon-invest.svg",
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
    "incidents": {"label": "Incident reports only", "note": "Free. You see close calls, not the hazards the car never flagged."},
    "replay": {"label": "Review replays of every fog night", "note": f"${engine.REPLAY_COST // 1000}K. Shows every unflagged hazard, so you know your real catch rate."},
}

STAGES = ["Data", "Prediction", "Judgment", "Action", "Outcome"]

QUARTERS = [
    {"n": 1, "name": "Q1 Winter", "season": "Winter", "image": "q1.svg", "fog_nights": 9, "hazards_per_night": 40,
     "lidar_price_per_car": 15_000,
     "briefing": "Nine fog nights are forecast on the rivers. On cameras alone, flagging 95% of hazards means a low threshold, and that floods a four-person remote team.",
     "event": "The ice-storm week brought all nine fog nights, three of them back to back."},
    {"n": 2, "name": "Q2 Spring", "season": "Spring", "image": "q2.svg", "fog_nights": 4, "hazards_per_night": 40,
     "lidar_price_per_car": 6_000,
     "briefing": "Lidar prices fell about 60%: a retrofit now costs $6,000 a car instead of $15,000. Spring rain, but only four fog nights.",
     "event": "Rain most weeks and four fog nights. The lidar price cut held."},
    {"n": 3, "name": "Q3 Summer–fall", "season": "Summer–fall", "image": "q3.svg", "fog_nights": 3, "hazards_per_night": 60,
     "lidar_price_per_car": 6_000,
     "briefing": "Game nights and river festivals: about 50% more people walk near the rivers on fog nights. Your insurer asks how you know your real catch rate.",
     "event": "Three fog nights, two of them during the river festival."},
    {"n": 4, "name": "Q4 Winter", "season": "Winter", "image": "q4.svg", "fog_nights": 11, "hazards_per_night": 40,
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
     "who": "Your own remote-assist team, from system logs.",
     "counts": "Every flag the cars sent on 12 fog nights last winter, and whether an operator answered it in time.",
     "conditions": "Your cars, your city, real fog nights. Twelve nights is a small sample, but it's the right situation.",
     "note": "Measured on your own fog nights, with your own cars and people, by a system that logs every flag. Ask Marco what it means per operator before you size the team."},
    {"id": "vendor_99", "title": "\"Our camera model catches 99% of pedestrians\"",
     "source": "Camera vendor's sales deck", "key": "set_aside", "advisor": "dana",
     "who": "The company selling the camera model.",
     "counts": "Pedestrians the model detected in the vendor's own test videos.",
     "conditions": "Daytime highway video in clear weather.",
     "note": "Measured by the seller, in daylight, on highways. It says nothing about river fog at night, which is the only situation you need to decide about."},
    {"id": "incident_reports", "title": "Only 1 close call reported in 40 fog nights",
     "source": "Your safety team's incident log", "key": "caution", "advisor": "priya",
     "who": "Your safety team.",
     "counts": "Incidents someone reported: a close call or a contact. A hazard the car never flagged, that nobody happened to notice, isn't in the log.",
     "conditions": "40 fog nights in your winter pilot.",
     "note": "Incident reports only catch the misses that turned into a close call, roughly 1 in 12. The car may have missed many more people that nobody saw. A clean log isn't the same as a safe car."},
    {"id": "lidar_price", "title": "Lidar prices have fallen about 60% in three years",
     "source": "Industry market report", "key": "rely", "advisor": "kenji",
     "who": "An independent market research firm.",
     "counts": "The average price per lidar unit sold to carmakers, across many buyers.",
     "conditions": "Large orders over the last three years.",
     "note": "An independent firm tracking many real sales over several years. It's a solid trend, and it changes when buying sensors becomes cheaper than staffing around bad ones."},
]

OPENING_PLAN = {
    "prompt": "On cameras alone, flagging 95% of fog hazards takes about 210 flags a night. Your team of 4 can answer about 120. What will you try first?",
    "options": {
        "threshold": "Raise the threshold so the team can keep up",
        "team": "Hire more remote-assist operators",
        "invest": "Upgrade sensors or label fog footage",
        "fog_service": "Pause service on fog nights",
    },
}

# Interviewable characters. Voices: ElevenLabs Voice Library voices matched on gender and accent
# (scripts/pick_voices.py), chosen 2026-12-02: Ingrid=Nina (Swedish), Dana=Sally Ford (British),
# Marco=Mauricio (Latin American), Priya=Tripti (Indian), Kenji=Taro (Japanese); Sam=Joe Davis (American).
# "facts" the character shares freely; "secrets" only when the student asks
# about that topic specifically. Secret ids unlock numbers on the decision screen.
CHARACTERS = [
    {"id": "ingrid", "name": "Ingrid Larsen", "role": "Board chair, your boss", "org": "Confluence Mobility",
     "avatar": "avatar-ingrid.jpg", "gender": "female", "accent": "scandinavian", "origin": "Norwegian, former shipping-logistics CFO from Bergen",
     "voice_id": "othsitkiTCdLyCKCIC1P",
     "persona": "Direct, numbers-first, calm. Asks for the payback of every spend. Wants year-round service and sees pausing fog nights as a last resort.",
     "facts": [
         "You hired the student as Head of Autonomy after the Hot Metal Bridge near-miss.",
         "The company has $10M in cash and 140 cars. The city permit comes up for renewal after Q4.",
         "She expects the student to talk to Marco, Dana, Priya and Kenji before deciding anything.",
     ],
     "secrets": {
         "pause_cost": "Fog nights are peak demand. Pausing service costs about $600 in fares per car per fog night: roughly $756K in Q1 and $924K in Q4.",
         "board_criteria": "The board will judge the year on three things, in order: the permit outcome (all-weather renewal is the goal), cash at year end, and rider rating.",
     }},
    {"id": "marco", "name": "Marco Ruiz", "role": "Remote-assist operations lead", "org": "Confluence Mobility",
     "avatar": "avatar-marco.jpg", "gender": "male", "accent": "latin american", "origin": "Mexican, from Monterrey, in Pittsburgh for six years",
     "voice_id": "94zOad0g7T7K4oa7zhDq",
     "persona": "Practical, protective of his team, dry humor. Thinks in shifts and queues. Says plainly when a plan will burn his people out.",
     "facts": [
         "His team watches flags from the cars on fog nights and tells each car what to do.",
         "The team today is 4 operators.",
         "When flags come in faster than the team can answer, a car stops in its lane and waits. That is a stall.",
     ],
     "secrets": {
         "op_capacity": f"One operator can answer about {engine.FLAGS_PER_OPERATOR_NIGHT} flags on a fog night. With 4 operators that is about 120 flags a night.",
         "op_cost": f"Each operator costs about ${engine.OPERATOR_COST:,} a quarter (night shifts, standby pay, training). New hires can start the same quarter.",
         "stall_harm": "A stalled car strands its rider and can block buses and ambulances. Riders rate stalled trips badly and the city counts every stall.",
     }},
    {"id": "dana", "name": "Dana Osei", "role": "Head of perception", "org": "Confluence Mobility",
     "avatar": "avatar-dana.jpg", "gender": "female", "accent": "british", "origin": "Ghanaian-British, raised in London",
     "voice_id": "kBag1HOZlaVBH7ICPE8x",
     "persona": "Precise, warm, impatient with hype. Explains with examples from real fog nights. Pushes the student to ask what a number counts.",
     "facts": [
         "The detector gives every shape a hazard score. Above the threshold, the car slows and flags it to remote assist.",
         "In river fog there are about 12 harmless shapes (steam, signs, shadows, bags) for every real hazard.",
         "Lowering the threshold catches more hazards but flags many more harmless shapes. That is moving along the curve.",
     ],
     "secrets": {
         "sensor_effect": "To flag 95% of fog hazards: cameras alone need about 210 flags a night (only about 18% are real hazards); with radar about 108 (35% real); with lidar about 57 (67% real). Better sensors move the whole curve.",
         "label_data": "Labeling a quarter's fog footage improves the cameras a little each time, a few percent fewer false alarms, but only if the fleet drove on fog nights that quarter.",
         "stat_traps": "The vendor's 99% claim came from daytime highway video. Tesla's crash rate counts only airbag crashes over mostly supervised highway miles.",
     }},
    {"id": "priya", "name": "Priya Raman", "role": "Autonomous vehicle permit officer", "org": "City of Pittsburgh, Department of Mobility",
     "avatar": "avatar-priya.jpg", "gender": "female", "accent": "indian", "origin": "Indian-American, grew up in Chennai and Cleveland",
     "voice_id": "MwUMLXurEzSN7bIfIdXF",
     "persona": "Fair, firm, careful with words. Represents residents, not the company. Never tells the student what to choose, but explains exactly what the city checks.",
     "facts": [
         "Permit rule 1: on fog nights the car must flag at least 95% of real hazards.",
         "Permit rule 2: no more than 10 stalled cars a fog night.",
         "Close calls and stalls both lower the city's trust in the company.",
     ],
     "secrets": {
         "audit_method": "At the end of Q4 the city reviews replays of every fog night and counts every hazard the car never flagged, not just reported incidents.",
         "incident_undercount": "Incident reports catch only the misses that became a close call, roughly 1 in 12. A clean incident log can hide a catch rate below 95%.",
         "pause_rule": "If the company pauses fog-night service in Q4, the city can only renew the permit for clear weather.",
     }},
    {"id": "kenji", "name": "Kenji Watanabe", "role": "Sales engineer", "org": "Hikari Sensors (lidar and radar supplier)",
     "avatar": "avatar-kenji.jpg", "gender": "male", "accent": "japanese", "origin": "Japanese, based in Tokyo, often in Detroit",
     "voice_id": "UznIBkKIQe3ZG2tGydre",
     "persona": "Polite, enthusiastic about his products, honest when pressed. Steers toward lidar, which pays him commission; admits radar is the better value for some fleets if asked directly.",
     "facts": [
         "Hikari sells radar and lidar retrofits for robotaxi fleets.",
         "Upgrades take effect the quarter after purchase.",
     ],
     "secrets": {
         "radar_price": f"Radar retrofit: ${engine.RETROFIT_PER_CAR['radar']:,} per car, about $420K for 140 cars, installed overnight with no downtime.",
         "lidar_price_drop": "Lidar costs $15,000 per car this quarter ($2.1M for the fleet). The new unit ships in Q2 at about $6,000 per car ($840K).",
         "lidar_downtime": "A lidar retrofit puts a quarter of the fleet in the shop for the following quarter.",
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
    {"id": "prices", "quarter": 1, "to": "kenji", "informs": "invest",
     "ask": "Kenji sells radar and lidar. Before you buy anything, find out what it would really cost us. He's a salesman, so listen carefully.",
     "secrets": ["radar_price", "lidar_price_drop"]},
    {"id": "audit", "quarter": 2, "to": "priya", "informs": "measure",
     "ask": "Our insurer wants to know our real safety record in fog. Find out how the city is going to judge us.",
     "secrets": ["audit_method", "incident_undercount"]},
    {"id": "retrofit", "quarter": 2, "to": "kenji", "informs": "invest",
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
    "sensor_effect": "How sensors change false alarms", "label_data": "When labeling fog footage helps", "stat_traps": "Where the famous numbers come from",
    "audit_method": "How the city audits", "incident_undercount": "What incident reports miss", "pause_rule": "Pausing in Q4 and the permit",
    "radar_price": "Radar price", "lidar_price_drop": "Lidar price and timing", "lidar_downtime": "Lidar retrofit downtime",
    "pause_cost": "Cost of pausing fog nights", "board_criteria": "How the board judges your year",
}

# Pre/post check. Form A is the pre-check, Form B the post-check (same skills, new numbers).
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
        {"id": "q6", "lo": 5, "kind": "text",
         "prompt": "A city asks whether to let delivery robots on sidewalks at night. In 3–4 sentences: recommend yes, no, or yes-with-conditions; cite evidence; name who bears each kind of error; and say what result would change your mind."},
    ],
}

DEBRIEF_QUESTION_TYPES = {
    "reconstruct": "Pick the quarter where the student's note to the board and the outcome split furthest apart; ask what they believed then and what should have changed their mind sooner.",
    "measurement": "Use their measured vs. true unflagged hazards; ask them to design the monitoring they wish they had: what it counts, who collects it, what it costs, who would object.",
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
    "kenji": ["Hello, hello! So nice to finally meet you. I think we can do great things for your fleet. What are you looking for?",
              "Thank you for making time! I just flew in from Detroit, and I have lots to show you. What would be most useful?",
              "Ah, welcome! I hear the fog has been tough this season. How can Hikari help?"],
    "mentor": ["Hey there, it's Sam. No such thing as a dumb question in here. Where are you stuck?",
               "Good to see you. Tell me what you're looking at, and we'll figure out the next step together.",
               "Hi, it's Sam. Take a breath. What's the decision in front of you right now?"],
}

