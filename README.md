<div align="center">

<img src="docs/screenshots/01-title.jpg" alt="The Fog Line title screen: a robotaxi on a foggy Pittsburgh bridge" width="100%">

# The Fog Line: An AI Strategy Simulation

**Run a robotaxi company through a foggy Pittsburgh winter, and decide how cautious your cars should be when they can't see.**

A 40-minute, single-player business simulation that teaches the hardest idea in applied AI strategy: a model's threshold is a business decision, and someone always pays for its mistakes.

[![Tests](https://github.com/bcollier/case-simulations/actions/workflows/tests.yml/badge.svg)](https://github.com/bcollier/case-simulations/actions/workflows/tests.yml)

[Play (invite-only)](https://case-simulations.vercel.app) · [Instructor screen](https://case-simulations.vercel.app/instructor.html) · [Game design](GAME_DESIGN.md) · [Assessment](docs/assessment.md) · [Prompt log](PROMPT_LOG.md)

</div>

---

## Human Written text

I have run written and run a case on the Tesla "vision only" approach to self driving vs. the Waymo multli-sensor approach to self driving. Inspired by that case, I wanted to create an AI driven simiulation that got across the core learning objectives in a more interactive way.

The first piece was going to be data collection, so I built a series of characters with their own private information, voice, and background. After gathering information students run through 4 quarters of the business, managing the technology investments and operations.

The game begins with a pre-simulation set of questions as well as one after so we can better measure learning. 

The app is hosted on Vercel and Supabase, voices are from Elevenlabs, and the models are largely Anthropic Haiku.

At the end students are given a certificate with their scores and I can see all of the runs on an instructor screen that can then also be used in class for a debrief of the experience.

---

## AI assisted documentation

## Why this game exists

Students in AI strategy courses can recite precision and recall. Far fewer can tell you what a 95% recall target costs a company, who absorbs the false alarms, or whether to retune a model or pay to make it better. Those are judgment calls, and lectures don't build judgment.

The Fog Line is built on my Tesla vs. Waymo teaching case. Students take over as Head of Autonomy at Confluence Mobility, a Pittsburgh robotaxi startup whose camera-only cars struggle in fog. The city will renew the company's permit only if a human double-checks at least 95% of the uncertain sightings that turn out to be real people, with no more than 10 stalled cars on a fog night. Every number in the game comes from one consistent model of a detector, so every choice has a real, traceable consequence.

They can't succeed by guessing. The numbers they need are held by five colleagues with private information, and the claims their board keeps quoting are each misleading in a different way. By the end of the year the city audits what really happened, and an AI-played board asks them to defend it.

<p align="center"><img src="docs/screenshots/practice.gif" alt="The practice round: dragging the slider to 95% recall triggers a celebration" width="80%"></p>

---

## Learning objectives

By the end of the game, students will be able to:

1. **Translate** AI evaluation metrics into business impact: compare two deployment plans that meet the same required recall (the city's 95% rule), turn their false alarms and missed detections into review workload, staffing cost, service disruption and permit risk, and **recommend** one, naming what would change the recommendation.
2. **Apply** the Prediction Machines framework (data, prediction, judgment, action, outcome) to separate what the model predicts from the judgment the company must own.
3. **Decide** when to pay to improve the model (better sensors, labeled fog footage) instead of retuning the threshold, using cost, accuracy and scalability trade-offs.
4. **Evaluate** a reported safety metric by checking what its numerator and denominator count, and **design** monitoring that would catch drift when conditions change.
5. **Recommend and defend** an AI deployment decision to non-technical executives, citing evidence and naming who bears the cost of each type of error.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/slide-framework.jpg" alt="Every decision maps to the Prediction Machines framework"></td>
<td width="50%"><img src="docs/screenshots/slide-curves.jpg" alt="Move along the curve, or pay to move the curve"></td>
</tr>
<tr>
<td><b>Every lever touches one part of the AI system.</b> Students see which part they're changing each time they decide.</td>
<td><b>The core trade-off, drawn from the game's own engine.</b> On cameras alone, meeting 95% takes about 4,228 checks a fog night. Radar cuts that to 2,159, and lidar to 1,140.</td>
</tr>
</table>

### How learning is measured

| Measure | What it tells us |
|---|---|
| Pre/post check (5 transfer items plus 1 written) | Did the concept transfer outside cars? Learning gain per objective. |
| In-game measures G1–G5 | Did the student use the concept while deciding? Scored automatically from the game log. |
| Board debrief rubric (evidence, trade-off, what would change my mind) | Can they defend a recommendation? Scored by Claude, with instructor spot checks. |

Full items, answer keys, the rubric and the alignment audit are in [docs/assessment.md](docs/assessment.md).

---

## How a game plays

### 1. Take the job

Ingrid Larsen, the board chair, introduces the company, the fog problem and what's at stake, in her own voice with live captions. Students can pause, go back, or switch the sound off and read instead. Sam Whitaker, a retired safety director, then coaches them through a practice night: drag the slider until 95% of real people get a human check, then add operators until no car is left waiting. Each step they complete gets a jingle and confetti.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/03-intro.jpg" alt="Ingrid's narrated introduction"></td>
<td width="50%"><img src="docs/screenshots/04-practice.jpg" alt="The practice round with Sam"></td>
</tr>
</table>

### 2. Investigate

The Q1 plan needs four numbers, and nobody hands them over. Students interview the people who know them by typing, by talking, or hands-free (the game listens and sends when they pause). Each character is played by Claude, has a distinct voice from ElevenLabs, and reveals a private fact only when the student explains what they're trying to decide. Ask a lazy question and you get a general answer and a question back.

Everything learned lands in **What I know**, which sits beside the conversation. It lists the facts, the conclusions they support (for example, "on cameras alone you'd need about 8 operators"), and what's still missing. When a character mentions something already in the notes, that fact glows. When someone is out of time, they say goodbye and point the student to the next person to see.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/05-mission.jpg" alt="The Q1 mission and readiness checklist"></td>
<td width="50%"><img src="docs/screenshots/07-interview.jpg" alt="Interviewing Dana with the notes open beside the chat"></td>
</tr>
<tr>
<td>Each decision is explained in plain words, with a checklist of the numbers still missing.</td>
<td>Interviews run beside the notes, so students can work with numbers while they talk.</td>
</tr>
</table>

Students also judge four claims their board keeps quoting ("Autopilot crashes once every 7.44 million miles", "Lidar prices have fallen 60%"). They ask who measured it, what it counts and under what conditions, then decide whether to rely on it, use it with caution, or set it aside. An advisor then tells them whether they called it right.

### 3. Run four quarters

Each quarter, students set five levers: how cautious the cars are, how many remote operators to staff, whether to run on fog nights, whether to upgrade the sensor suite, and how to measure misses. A live forecast shows recall and workload as they drag the slider. Before running the quarter, they write the board a note naming their main move and the part of the AI system it changes.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/08-decision.jpg" alt="The quarter decision screen"></td>
<td width="50%"><img src="docs/screenshots/09-results.jpg" alt="A quarter's results: the confusion matrix, money and permit check"></td>
</tr>
<tr>
<td>The threshold slider moves the cut line across both distributions while the forecast updates.</td>
<td>Results arrive as a confusion matrix students can read: people checked, people missed, false alarms.</td>
</tr>
</table>

There's a trap built in. Incident reports are free, but only about 1 in 250 unchecked sightings turns into a reported close call, so a clean incident log says almost nothing about the 95% rule. Replay review costs $80,000 a quarter and shows the true rate.

### 4. Face the audit and the board

At year end the city audits the true check rate quarter by quarter, and students see what they measured beside what really happened. Then the board, played by Claude, asks two questions grounded in that student's actual numbers and pushes back once on each answer. In the run below, the board noticed the team size swung from 8 to 4 to 6 to 4, and asked the student to write the first three sentences of a reply to the operator who was let go.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/10-debrief.jpg" alt="The city's audit and the board debrief"></td>
<td width="50%"><img src="docs/screenshots/11-certificate.jpg" alt="The completion certificate"></td>
</tr>
<tr>
<td>Audit results next to a live board debrief.</td>
<td>A certificate for Canvas: permit outcome, cash, rider rating, facts found and progress on each objective.</td>
</tr>
</table>

---

## Demo video

A 2:18 trailer walks through the beginning, middle and end of a game, with Ingrid's, Sam's and Yuki's voices. It was recorded and edited entirely by a script. [How the demo video was made](docs/demo-video.md) explains each step, the tools, what went wrong and how to rebuild it.

---

## Built for instructors

### Class analytics

The instructor screen opens with a full analytics dashboard: learning gains by section with 95% confidence intervals, time to complete and where students drop off, permit outcomes, the decisions students actually made against the 95% line, interview behavior, debrief rubric scores and AI cost. Every chart title states its finding, every chart has hover details and a table view, and filters narrow it to one course or semester.

Until real students have played, a **Sample data** switch shows about 470 simulated students across ten sections, generated by playing the real game engine. Sample data is created in memory and labeled on screen. It's never stored, and it never appears in the class CSV or the cost totals.

<table>
<tr>
<td colspan="2"><img src="docs/screenshots/21-analytics-learning.jpg" alt="Learning gains by section and by objective"></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/24-analytics-decisions.jpg" alt="Decisions: threshold vs true recall, sensor choices, team sizes"></td>
<td width="50%"><img src="docs/screenshots/27-analytics-cost.jpg" alt="Cost: daily spend, spend by service, cost per student"></td>
</tr>
</table>

More views: [overview](docs/screenshots/20-analytics-top.jpg) · [time and completion](docs/screenshots/22-analytics-time-and-completion.jpg) · [outcomes](docs/screenshots/23-analytics-outcomes.jpg) · [investigation](docs/screenshots/25-analytics-investigation.jpg) · [board debrief](docs/screenshots/26-analytics-the-board-debrief.jpg)

### Running a class

<table>
<tr>
<td colspan="2"><img src="docs/screenshots/20-analytics-top.jpg" alt="The top of the instructor screen: six headline numbers over the class analytics"></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/31-instructor-codes.jpg" alt="Class codes made for a section, with invite links"></td>
<td width="50%"><img src="docs/screenshots/34-instructor-transcript.jpg" alt="One student's interviews, with the fact each answer unlocked"></td>
</tr>
<tr>
<td><b>Class codes.</b> One personal link per student. The same link brings them back to their game, and no names ever reach the app.</td>
<td><b>Every conversation.</b> Click a student to read their interviews, with the fact each answer unlocked, their questions to Sam and the board debrief.</td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/33-instructor-runs.jpg" alt="The runs table with each student's progress, permit outcome, time and AI cost"></td>
<td width="50%"><img src="docs/screenshots/32-instructor-invites.jpg" alt="Invitation requests with Approve and email"></td>
</tr>
<tr>
<td><b>Every run.</b> Phase, facts found, permit outcome, time and AI cost, plus a class CSV for grading.</td>
<td><b>Invitation requests.</b> Approving one creates a guest code and drafts the email in your own mail program.</td>
</tr>
</table>

The [instructor guide](docs/instructor-guide.md) walks through every card, with a before-class checklist. (These screenshots come from a local copy with 20 automated playtest games, which is why times and costs read zero.)

### Control and transparency

- **Invite-only by default.** Only class codes can start a game. Make one code per student, and its link signs that student in and brings them back to the same game later. Anyone else can request an invitation at `/request.html`.
- **A daily spending limit.** If the day's AI spending reaches the limit, characters, Sam and the board switch to scripted replies and voices pause until midnight. The game keeps working.
- **Choose the AI models.** Pick the model for interviews, the mentor and the debrief (Haiku, Sonnet, Opus or Fable) and the voice model, with prices shown. Changes apply to everyone within seconds.
- **Every prompt is visible.** A read-only card shows each character's background, what they share freely, what they share only when asked, their recorded greetings and the full prompt sent to the model.
- **Every conversation and every API call is logged** with tokens, time and estimated cost, and the class CSV downloads in one click.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/30-instructor-access.jpg" alt="Who can play, and the daily spending limit"></td>
<td width="50%"><img src="docs/screenshots/30-instructor-models.jpg" alt="Choosing the AI model for each job"></td>
</tr>
</table>

### Privacy

By default, students sign in with a class code. The instructor keeps the student-to-seat list. The app omits stored names and class codes from prompts to the AI. The hosted assessment response includes only questions and choices. The public clustering data is for practice. Generate private graded releases using the [segmentation instructions](segments/generator/VALIDATION.md#reproduce).

---

## The model under the hood

The game runs on a small, fully tested engine ([`fogline/engine.py`](fogline/engine.py)):

- **The detector** is a binormal model. Real people and look-alikes (steam, signs, shadows, a dozen of them for every real person) get confidence scores from two overlapping distributions. Better sensors pull those distributions apart: cameras alone, cameras plus radar, cameras plus lidar. Labeling fog footage pulls them apart a little more each quarter.
- **The threshold** decides which sightings get sent to a remote operator. Recall, precision, false alarms and the checks per night all follow from it.
- **Capacity** turns checks into stalls: one operator clears about 600 checks on a fog night, and checks beyond the team's capacity leave cars waiting.
- **Money, trust and rider ratings** follow from operators, upgrades, slower trips, stalls and paused service.
- **The audit** compares the true recall with what the student chose to measure.

Because the briefing, the forecasts, the "What I know" conclusions, the results and the analytics all read the same engine, nothing a character says can contradict what the game later does.

---

## Engineering

| | |
|---|---|
| **Stack** | Python and FastAPI on Vercel. Plain HTML, CSS and JavaScript with no build step. Supabase for storage (SQLite locally). |
| **AI** | Claude through the Messages API with structured JSON output, for interviews, the mentor and the board. ElevenLabs for each character's voice and for speech-to-text. |
| **Art** | Character portraits and scene photos made with OpenAI image generation. Tepper School colors and type. |
| **Tests** | 248 Python tests (unit tests, property-based tests of the engine with Hypothesis, a golden-year snapshot, fuzzing of every API route, and privacy checks that no student name reaches the AI), 10 JavaScript tests, and 5 browser tests in which a real Chromium plays through Q1 and opens the instructor screen with zero console errors and no unlabeled controls. `scripts/playtest.py` plays 20 complete games and checks every results screen. GitHub Actions runs all of it on every push. |
| **Cost logging** | Every Anthropic and ElevenLabs call is logged on its run with tokens or characters, latency and estimated cost. |
| **Workflow** | Every change reached `main` through a pull request (38 so far). Every prompt is logged verbatim in [PROMPT_LOG.md](PROMPT_LOG.md). |

```mermaid
flowchart LR
  S[Student browser<br>plain HTML/JS] -->|JSON API| A[FastAPI on Vercel]
  I[Instructor screen] -->|admin key| A
  A --> E[Game engine<br>fogline/engine.py]
  A --> C[Claude<br>characters, mentor, board]
  A --> V[ElevenLabs<br>voices, speech-to-text]
  A --> D[(Supabase<br>runs, settings, invites)]
```

### Repository layout

```
fogline/            engine, game rules, scenario content, characters, mentor, debrief,
                    scoring, analytics, settings, spending limit, API routes
public/             the game (index.html), instructor screen, request page, art, audio
scripts/            playtests, asset generation (portraits, scenes, voices), demo video, screenshots
tests/              pytest suite and node tests
docs/               assessment, design notes, diagrams, screenshots
GAME_DESIGN.md      the full design: objectives, structure, characters, scoring
PROMPT_LOG.md       every prompt used to build it
```

---

## Run it locally

```bash
cp .env.example .env        # add keys for live AI and voices (optional; offline fallbacks without them)
uv run --no-project --with-requirements requirements-dev.txt uvicorn main:app --reload
# open http://localhost:8000  (runs are stored in local/fogline.db)
```

Deployment steps are in [DEPLOY.md](DEPLOY.md).

### Environment variables

| Name | Needed for |
|---|---|
| `ANTHROPIC_API_KEY` | Board debrief, character interviews, mentor (offline fallbacks without it) |
| `FOG_MODEL` / `FOG_CHAT_MODEL` | Default models for the debrief (`claude-opus-5-5`) and for interviews and the mentor (`claude-sonnet-5-5`). The instructor screen can override both. |
| `ELEVENLABS_API_KEY` | Character voices and speech-to-text. Voices stay off without it. |
| `ELEVENLABS_TTS_MODEL` / `ELEVENLABS_STT_MODEL` | Defaults `eleven_flash_v2_5` and `scribe_v2` |
| `ELEVENLABS_TTS_PER_1K_CHARS` / `ELEVENLABS_STT_PER_HOUR` | Cost estimates for the log, defaults `0.10` and `0.40` (US dollars) |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Run storage (local SQLite without them) |
| `FOG_ADMIN_KEY` | Instructor screen and CSV |
| `FOG_CODE_SECRET` | Signs browser sessions and completion codes. Hosted deployments require a strong value of at least 32 characters. |
| `FOG_CODES_ONLY`, `FOG_DAILY_BUDGET` | Defaults for invite-only (`1`) and the daily AI spending limit (`50` dollars). Both can be changed on the instructor screen. |

### Test

```bash
# Python: engine, game rules, scoring, interviews, mentor, debrief, analytics, API, cost logging, plus
# property-based tests, the golden-year snapshot, API fuzzing and privacy checks (no network calls)
uv run --no-project --with-requirements requirements-dev.txt python -m pytest -q tests --ignore=tests/e2e

# Browser: a real Chromium plays the game and opens the instructor screen
uv run --no-project --with-requirements requirements-dev.txt --with playwright python -m playwright install chromium
uv run --no-project --with-requirements requirements-dev.txt --with playwright python -m pytest -q tests/e2e

# JavaScript: the practice round's detector math and the chart helpers
node --test tests/js/*.test.mjs

# Play 20 complete games against a running server and check every results screen
FOG_ADMIN_KEY=... python3 scripts/playtest.py http://localhost:8000 --games 20
```

### Continuous integration

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs on every push and pull request, with no AI keys and a throwaway database:

| Job | What it checks |
|---|---|
| Python tests | Every Python file compiles, then the full pytest suite: unit tests, engine properties over thousands of random inputs, the golden-year snapshot, API fuzzing (no route may crash on bad input) and privacy checks |
| JavaScript tests | Every browser script parses, then the node tests |
| End-to-end playtest | Starts the game server, runs the smoke test and 20 complete games, then checks the security rules on the live server: name sign-in is refused, instructor endpoints need the admin key, and the evidence answer key never reaches the browser |
| Browser tests | A real Chromium signs in with a class code and plays through Q1 (intro, practice, an interview with notes, the claims, the decision, results, sign-out and recovery), requests an invitation, checks phone layouts, and opens the instructor screen and a transcript. Fails on any JavaScript error or accessibility problem |
| Repository hygiene | No instructor-only material, `.env` files, databases or API keys are committed |

### Asset and media scripts

```bash
python3 scripts/make_avatars.py              # character portraits (OPENAI_API_KEY, gpt-image-2)
python3 scripts/make_scenes.py               # scene photos for the intro and quarters
python3 scripts/pick_voices.py --add         # find and add a matching ElevenLabs voice per character
python3 scripts/make_narration.py            # Ingrid's intro narration and word timings
python3 scripts/make_tour_audio.py           # Sam's tour narration
python3 scripts/make_greetings.py            # recorded greetings for each character
uv run --no-project --with playwright --with imageio-ffmpeg python scripts/make_demo.py --run <live test run>   # demo video
uv run --no-project --with playwright python scripts/make_screenshots.py --finished <run> --planning <run>      # these screenshots
```

---

## How it was built

Version 1.0 was built with Claude Code as a final project for 15-114, through 38 pull requests and over 120 logged prompts, starting from a design document and iterated through rounds of playtesting. The prompt log records every request verbatim alongside what came back, including the redesign after the first playtest ("this is AI slop") that produced the characters, the narrated onboarding and the investigation. My own hand-written contribution is planned as a v1.1 feature, added on top of a working v1.0.

The Fog Line is part of Case Simulations, a series of interactive teaching cases for business-school AI strategy courses at Carnegie Mellon's Tepper School of Business.
