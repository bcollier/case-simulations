# Brainstorm: 15-114 Final Project

Every idea so far, grouped, so I can go through them one at a time. Each one lists the spec boxes it would hit and my notes.

**Spec reminders:** at least two of frontend-backend communication, keyed third-party API, database, phone app (Expo/React Native), substantial data analysis or visualization, rich interactivity (e.g. WebGL), computer vision or ML. About 8 hours of new work. Oral exam: explain every part of the code without notes. Demo video on the target device.

**Already built (don't re-propose):** Places, Please; Monday, 8:55; Slide Finder; Faculty Twin; Reels: Me, Over the Years; Ignatius at Home; Rink Rivals; Charlie Road; Can a computer pass an IQ test?; Connections About You.

---

## Front-runners

### Teaching coach (watches me teach and gives notes)
Pose landmarks from video score posture ("lead with the chest" vs slump), using a calibration step: record my chest-up pose and my slumped pose, then score each frame by where it falls between them. Also: facing the room vs the screen, a stage heat map, hand position, stillness, pace and filler words, wait time after questions. Output is a notes session: one thing to keep, two to work on, each with a timestamp and a still frame. Live rehearsal mode plus after-the-fact class mode from an uploaded recording.
- Boxes: CV/ML, data viz, database, keyed API (LLM writes notes from computed metrics)
- Hand-written core: landmark features and the calibration classifier
- Stack idea: MediaPipe Pose Landmarker in the browser, VIDEO mode at about 2 fps
- Open questions: does the classroom camera capture me? How fast is it on an iPad?
- Existing tools to compare: Yoodli, SpeakVibe, EPIC AI, MirrorAI, Virtual Sapiens (speaking coaches); Edthena, M-Powering Teachers, Teacher Talk Tool, ClassMind (teaching observation)
- Notes:

### Teaching sidecar (iPad on the podium, listening live)
Rolling transcript, then one glanceable card at a time: pacing against the run sheet, callbacks to earlier sessions via Slide Finder, a question parking lot, fact checks against the case, debrief prompts near the end. Replay mode streams an old Zoom .vtt transcript as if it were live, for building and demoing.
- Boxes: phone app, backend, keyed API, ML (speech)
- Hand-written core: the pacing coach (transcript vs run sheet, no LLM)
- Reuses: Places, Please (Expo audio and speech), Slide Finder (slide index)
- Notes:

### Tesla vs Waymo simulation
- **Policy sandbox:** sliders for the rule, crash-rate threshold, weather, degradation rates, fleet growth. A Monte Carlo model projects ten years for each company. Every parameter is a labeled assumption.
- **Classroom edition:** teams take NHTSA roles on their phones, vote on scenario cards, and see results on a projector dashboard.
- **Debate hearing:** two AI agents argue the performance-based vs technology-based standard, grounded in the case with citations. Students interrupt and vote before and after.
- **AV permit game:** students run Tesla or Waymo and bid for city permits with hidden weather and complexity profiles.
- **Sensor toy:** top-down 2D street with a camera cone and lidar rays, rain and glare toggles.
- Boxes: data analysis and viz, backend, database (votes), keyed API (debate)
- Hand-written core: the simulation model
- Notes:

---

## Other ideas

### Calibration trainer (for my AI course)
Students bet how sure they are that an AI answer is right; they get a calibration curve and Brier score next to the class's.
- Boxes: backend, database, data viz
- Notes:

### Receipt Snap
Photograph a receipt, a vision model extracts vendor, date, amount and category, confirm, save to the reimbursement tracker.
- Boxes: phone app, keyed vision API, database
- Notes:

### What's in the box
Photograph a box or shelf, a vision model lists the contents, search later ("where's the stud finder?").
- Boxes: phone app, CV, database
- Notes:

### Fair cold call
iPad roster that picks who to call on, weighted toward people who haven't spoken lately, with a participation chart. Fake roster for the public repo.
- Boxes: phone app, database, data viz
- Notes:

### Live class mosaic
In-class answers become tiles on the projector, clustered by theme as they arrive.
- Boxes: backend, database, data viz, keyed API
- Notes:

### Connections from my slides
Review puzzles generated from the Slide Finder index: four groups of four slides from the course.
- Boxes: backend, database (existing index), keyed API
- Notes:

### Case claim map
Turn a teaching case into an interactive map of stakeholders, claims and evidence, colored by fact-check rating.
- Boxes: data viz, keyed API
- Notes:

### Home improvement helper
- Phone as a level from motion sensors, readings logged per job step
- "Show me where it goes": marks parts on a photo of the job, tap for the product, what it's for, and the aisle
- Before-the-drywall photo record by room and wall
- Boxes: phone app, CV, database
- Notes:

---

## Spring 2026 gallery projects that sparked ideas
Expert Debate Simulator, AI Auction Strategy Game, AI Posture Coach, Crowdsourced AI Mosaic, Thumbnail Connections, Research Paper Visualizer, Negotiation Practice Simulator, GPS Photo Journal.
Source: https://www.cs.cmu.edu/~mdtaylor/113/S26/students.html

---

## Decision
- Leaning toward:
- Why:
- Cut list if time runs short:
