# Prompt Log: 15-114 Final Project

## Tools and models

| Tool | Model | Used for |
|---|---|---|
| Claude (claude.ai, with web search and browser access) | Claude Opus 5.5 | Brainstorming project ideas, reading the Project 3 spec, surveying existing tools |

This log starts at the idea stage. Build prompts (Claude Code) will be added below as development starts.

## Process so far

1. Started on Sunday 2026-11-22 with a first round of ideas. The AI's top pick, a scene partner for memorizing lines, became an app I built that weekend (Places, Please), so it is not a candidate for this project.
2. Brainstormed final project ideas from three starting ideas of my own: a teaching sidecar iPad app, a home improvement app with computer vision, and a class simulation built on my Tesla vs Waymo case.
3. Mined the Spring 2026 15-113 student project gallery for more ideas.
4. Caught the AI re-proposing a project I had already built, and had it read my portfolio first.
5. Narrowed toward a teaching coach that watches me teach and gives notes on posture and delivery, prompted by a note from my acting coach.
6. Checked what software already exists for video-based posture and speaking feedback.
7. Added a before-and-after idea for our remodeled house and checked which apps already exist.

## Prompts (verbatim) and what came back

## Session 1: Sun 2026-11-22, Claude chat "Project 3 ideas"

The chat does not record when it started; it was last active at 4:11 PM.

### 1. Sun 2026-11-22, afternoon: first ask

```
help me come up with ideas for project 3
```

**What came back:** Claude checked which course this was, then started pulling the course schedule.

### 2. Sun 2026-11-22, afternoon: the spec

```
https://www.cs.cmu.edu/~113/project3.html
```

**What came back:** A summary of the spec (about 8 hours, at least two technical features, code I wrote myself and can defend without notes) and four ideas: a scene partner for memorizing lines (its pick, with a hand-written grader using word-level edit distance and contraction handling), a live anonymous exit-ticket board, a second version of my Project 2 repair app, and a Daily Examen companion app. It flagged that the project page still showed spring dates and that I should confirm the project applies to me.

### 3. Sun 2026-11-22, by 4:11 PM: a wrong menu path

```
I don't see this on my iphone Download Enhanced voices in iOS Settings › Accessibility › Spoken Content › Voices for more natural partners.
```

**Where the AI got it wrong:** The app hint it suggested used an iOS menu path that no longer exists.

**What came back:** After searching, Claude found that iOS 26 renamed Spoken Content to Read & Speak (Settings > Accessibility > Read & Speak > Voices), and flagged a reported iOS 26 bug where asking for a voice by language can ignore the voice the user installed, so the app should list installed voices and request one by name.

**Outcome:** I built the scene partner that weekend as Places, Please, a separate project. That moved the search for Project 3 to a new session.

## Session 2: Mon 2026-11-23, Claude chat

### 4. Mon 2026-11-23, 5:31 PM: initial brainstorm

```
help me come up with ideas for this final project for this course. so far my ideas are

* teaching sidecar -> an ipad app that is sitting on the podium while you teach, suggesting helpful things based on the audio it is hearing. for example, connections to other
* home improvement app of some kind, incorporate vision
* build a class simulation with my Tesla vs Waymo case


give me some good ideas, and then play around with my existing ideas
```

**What came back:** Claude read the Project 3 page and listed the requirements (at least two technical components, an oral exam where I explain the code without notes, a demo video on the target device). It flagged that the project page shows April dates while the course homepage says Wed 12/2. It offered five new ideas (an acting scene partner, a calibration trainer for my AI course, a receipt scanner, a moving-box inventory, a fair cold-call picker) and expanded my three:

- Teaching sidecar: a pacing coach against the run sheet, callbacks to earlier sessions, a question parking lot, live fact checks, debrief prompts. Suggested a "replay mode" that streams an old Zoom transcript as if live, so the app can be built and demoed without a live class.
- Home improvement: phone-as-level from motion sensors, "show me where it goes" markup on job photos, a before-the-drywall photo record.
- Tesla vs Waymo: a policy sandbox with a Monte Carlo model, a classroom voting edition, a 2D sensor toy.

It ranked the Tesla vs Waymo sandbox first for a short timeline.

### 5. Mon 2026-11-23, 5:33 PM: ideas from the spring gallery

```
more ideas from the spring https://www.cs.cmu.edu/~mdtaylor/113/S26/students.html
```

**What came back:** The gallery loads with JavaScript, so Claude opened it in the browser and pulled about 80 project titles and descriptions. It mapped several onto my situation: the Expert Debate Simulator became a Tesla vs Waymo hearing with two grounded AI agents, the Auction Strategy Game became an AV permit game, the AI Posture Coach became a presence coach, the Crowdsourced AI Mosaic became a live class answer mosaic, Thumbnail Connections became review puzzles built from my own slides, and the Research Paper Visualizer became a teaching-case claim map.

### 6. Mon 2026-11-23, 5:34 PM: correcting the AI

```
omg do you know nothing? Run Lines (an acting scene partner) -> I already build that this past weekend. take a moment to update your memory and the obsidian memory about the projects on this page https://ben.collier.phd/projects/
```

**Where the AI got it wrong:** Its first idea, an acting scene partner, was an app I had already built and shipped (Places, Please), and the same idea Claude itself had recommended in Session 1. It had worked from an older brainstorm document and never checked my portfolio. It also claimed I had not built a phone app yet, which was wrong.

**What came back:** Claude read my projects page, saved the full list of my existing projects to its memory and to my notes system so future suggestions check against it, and revised the ideas. The teaching sidecar moved to the top, because two of its hardest parts already exist in my own earlier projects: Expo audio and speech recognition (Places, Please) and a slide index keyed to what I said in class (Slide Finder).

### 7. Mon 2026-11-23, 5:42 PM: the teaching coach idea

```
what about a teaching coach that watches you teach your class and gives notes, I just had my acting coach say I need to stick my chest out more when I speak rather than slump. lead with your chest as a sign of strength and power

some version of this AI Posture Coach (webcam scores posture live and tracks it across sessions) → a presence coach. Point the phone at yourself while rehearsing a monologue or a 70-445 final presentation. It scores posture and stillness, and counts filler words and pace from the transcript. This builds on the Places, Please speech stack and adds the vision box. Your students present Dec 1 and Dec 3, so you'd have real testers.
```

**What came back:** A design for the coach:

- Measuring slump from 2D pose landmarks (ear-to-shoulder gap, apparent shoulder width, torso length, head tilt), all normalized by shoulder width.
- A calibration step: record a "chest up" pose and a slumped pose, then score every frame by where it falls between them (nearest centroid or a small logistic regression). This is the piece I would write by hand and explain in the oral exam.
- A hypothesis to test: as a tall person, I may slump mainly at a low podium laptop, so the score should be split by where I am standing.
- Handling the podium hiding my hips: score from ears, nose and shoulders when hips are not visible.
- Other notes: facing the room vs the screen, a stage heat map, hand position, stillness, pace and filler words over time, and wait time after questions (Mary Budd Rowe's research).
- Output as a director-style notes session: one thing to keep, two to work on, each with a timestamp and a still frame. The LLM writes notes only from metrics my code computes.
- Two modes: live rehearsal with a chest meter, and after-the-fact class mode from an uploaded recording.
- Stack: MediaPipe Pose Landmarker in the browser (`@mediapipe/tasks-vision`), VIDEO mode for uploaded recordings at about 2 frames per second, landmarks stored instead of video, multiple poses detected with only the one in a marked "stage zone" kept.
- A tangent for my AI course: the power posing study and its failed replication.

### 8. Mon 2026-11-23, 5:46 PM: does this already exist?

```
is there already software that will take a video of you speaking and give you posture tips
```

**What came back:** Yes, in two groups. Public speaking coaches with posture or body language feedback (Yoodli, SpeakVibe, EPIC AI, MirrorAI, Virtual Sapiens) are built for short practice clips facing a webcam. Teaching observation tools (Edthena AI Coach, Stanford's M-Powering Teachers, the Teacher Talk Tool, MIT's open-source ClassMind) analyze full class recordings but focus on talk and pedagogy, not the body. Gaps my version could fill: calibration to one person's body, full-length classes filmed from across the room, notes tied to the slide on screen, and body plus teaching in one tool. Suggested trying Yoodli's free tier on a short clip as a baseline.

### 9. Mon 2026-11-23, 9:35 PM: this repo

```
Create a new repo on GitHub that has this prompt history the repo is final project 15114
```

**What came back:** This repository and this log.

### 10. Mon 2026-11-23, 9:41 PM: README and brainstorm file

```
Create a blank readme that just says - brainstorming ideas for the final project. I'm going to go through ideas so I will need a new file brainstorm
```

**What came back:** A one-line README.md and BRAINSTORM.md, which lists every idea from this session grouped into front-runners and others, with the spec boxes each would hit, a notes line per idea, and an empty decision section to fill in.

### 11. Mon 2026-11-23, 10:12 PM: pushing to GitHub

```
try again on chrome I reset everything im on the laptop now
```

**What came back:** Claude created this private repository through the GitHub website in my browser and committed README.md, BRAINSTORM.md and this log.

### 12. Mon 2026-11-23, 10:17 PM: a before-and-after idea

```
other ideas, before and after: an app that goes through your apple photos by location inside a house and then finds the current picture (or have you take a picture inside the app) and show augmented reality of some kind what this used to look like from the old picture.

we did extensive remodeling inside our house, it would be cool to be able to walk around from wall to wall and see the old wallpaper in the kitchen. the old countertops, the old fireplace with a giant heater, etc. I think we have enough photos to reconstruct before and after with location photos.

check if that app exists

yesterday I started with the prompt

help me come up with ideas for project 3

so that should be the initial timestamp if possible of the first prompt entered beginning yesterday (its called Project 3 Ideas in claude chat)
```

**What came back:** Many apps do part of it. Ghost-overlay rephotography cameras show an old photo over the live camera so you can line up the same shot (ReShoot finds the last photo taken at a spot by GPS and compass; Déjà Vu Photos guides you to where an old photo was taken; SameSpot, Baftr, FrameApart, TimeLayer and others). AR remodel apps (Houzz, Magicplan, Renova AI) show a future design, not the past. Claude found nothing that searches your own photo library for the room you are standing in and aligns the old view automatically. It pointed out that GPS cannot tell rooms apart indoors, so finding the room is a visual matching problem across a remodel, where changed surfaces will not match and windows, door frames and ceiling lines must carry the match. Claude also found the Session 1 chat and rebuilt this log to start there.

### 13. Mon 2026-11-23, 10:17 PM: retry

```
try again
```

**What came back:** The browser connection came back, and Claude committed the updated BRAINSTORM.md and this log.

## Code I wrote or substantially modified

None yet. Planned: the posture calibration and scoring code (feature extraction from landmarks, the classifier between my two calibration poses), which I will write by hand.
