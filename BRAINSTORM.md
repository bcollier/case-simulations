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

### Before and after (see the house as it was, from my own photos)
Point the phone at a wall in the remodeled house and see what it looked like before: the old kitchen wallpaper, the old countertops, the fireplace with the giant heater. The app finds the old photo of that same spot in my Apple Photos and lines it up with the current view, with a wipe slider or crossfade.
- How it could work: a Mac script (reusing the Reels pipeline: osxphotos, Apple Vision, OpenCLIP) pulls interior photos taken at the house before the remodel and embeds them into a vector database (as in Slide Finder). A new photo taken in the app finds the closest old photos, local feature matching (e.g. SuperPoint + LightGlue, or ORB in OpenCV) estimates a homography, and the old photo gets warped onto the new one.
- The hard part: GPS cannot tell rooms apart indoors, so finding the room is a visual problem, and the surfaces that changed in the remodel (wallpaper, counters) will not match. Matching has to lean on what stayed: windows, door frames, ceiling lines, the fireplace opening. Research calls this room re-identification (see the AirRoom paper).
- "AR" for 8 hours: an aligned overlay on a new photo, plus a live ghost overlay that guides me to stand where the old photo was taken. True walk-around 3D AR (rebuilding the old room in 3D) is a "with more time" item.
- Boxes: CV/ML, database (vectors), backend, phone or web app
- Hand-written core: match filtering and the homography warp, or the ranking that combines CLIP similarity with match counts
- Existing apps: ghost-overlay rephotography cameras (ReShoot finds the last photo taken at a spot by GPS and compass; Déjà Vu Photos guides you to where an old photo was taken; SameSpot, Baftr, FrameApart, TimeLayer). AR remodel apps (Houzz, Magicplan, Renova AI) show a future design, not the past. None found that searches my own library for the room I'm standing in and aligns the old view automatically.
- Privacy: filter out photos with people in them before anything leaves the Mac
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
- Notes: full game flow (orientation, data collection, strategy, decide and defend) is in [GAME_DESIGN.md](GAME_DESIGN.md): "The Fog Line," a Pittsburgh robotaxi startup choosing between the Tesla and Waymo bets.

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
