# Instructor guide

Everything an instructor does in The Fog Line happens on one page: https://case-simulations.vercel.app/instructor.html. Sign in with the admin key (`FOG_ADMIN_KEY`, in the Vercel project's environment variables). The key stays in that browser tab only and is never saved to disk.

The screenshots below come from a local copy of the game. The class analytics show the built-in sample data. The runs, codes, invitations and transcript come from 20 automated playtest games, which is why the times and AI costs read zero and the students are named "Player Tester".

## Before class: a checklist

1. **Make class codes** for the section (Class codes card), and send each student their link.
2. **Check who can play.** Leave "Invite-only" on, so only class codes can start a game. Set a daily AI spending limit above what one class session needs.
3. **Pick the AI models** for interviews, the mentor and the debrief (AI models card).
4. **Play it once yourself** with a spare code. The secret cheat sheet in `instructor-only/` (not on GitHub) lists the question that unlocks each fact.
5. **After class**, open Class analytics with "Your classes" selected, and download the class CSV for grading.

## Class analytics

<img src="screenshots/20-analytics-top.jpg" alt="The top of the instructor screen: class analytics with six headline numbers" width="100%">

The page opens with six headline numbers: students, completion, median time, learning gain with its 95% confidence interval, the share who earned the all-weather permit, and AI cost per finished student. Seven chapters of charts follow, and each chart's title states its finding.

- **Your classes / Sample data:** "Your classes" uses only real runs. "Sample data" shows about 470 simulated students across ten sections, generated in memory by playing the real game engine. Sample data is labeled on screen, never stored, and never counted in the CSV or the cost totals.
- **Course and semester filters** narrow every chart at once.
- **Hover** over any mark for its details. Open **Table** under any chart for the numbers behind it.

| Chapter | What it answers |
|---|---|
| [Learning](screenshots/21-analytics-learning.jpg) | Did students improve from the pre-check to the post-check, by section and by objective? How many showed each objective in the game? |
| [Time and completion](screenshots/22-analytics-time-and-completion.jpg) | How long does a game take, and where do students stop? |
| [Outcomes](screenshots/23-analytics-outcomes.jpg) | Permit outcomes by section, final cash, rider ratings |
| [Decisions](screenshots/24-analytics-decisions.jpg) | Thresholds against true recall and the 95% line, sensor choices, team sizes, replay review and its payoff |
| [Investigation](screenshots/25-analytics-investigation.jpg) | Facts found, who students interviewed, and how both relate to outcomes and learning |
| [Board debrief](screenshots/26-analytics-the-board-debrief.jpg) | Rubric scores (evidence, trade-off, what would change my mind) by section |
| [Cost](screenshots/27-analytics-cost.jpg) | Daily spend against the limit, spend by service and model, cost per student, and a class-size cost estimate |

<img src="screenshots/21-analytics-learning.jpg" alt="Learning gains by section with confidence intervals, and by objective" width="100%">

## Who can play, and spending

<img src="screenshots/30-instructor-access.jpg" alt="The invite-only switch and the daily AI spending limit" width="100%">

- **Invite-only** (on by default) turns off name sign-in, so only someone with a class code can start a game.
- **Daily AI spending limit:** once the day's logged AI cost reaches it, the characters, Sam and the board switch to short scripted replies, and voices pause until midnight (Pittsburgh time). The game keeps working. Set it to 0 for no limit.

Also set a monthly limit at Anthropic (https://console.anthropic.com/settings/limits) as a backstop.

## AI models

<img src="screenshots/30-instructor-models.jpg" alt="A model dropdown for each AI job, with prices" width="100%">

Each job has its own model, with list prices shown. A change applies to every student within about 15 seconds, with no redeploy. The cost chapter then shows what each model actually spends.

## Characters and prompts

<img src="screenshots/30-instructor-prompts.jpg" alt="Read-only view of one character: background, facts, gated facts and the full prompt" width="100%">

A read-only card shows everything each AI is told:

- each character's background, personality and voice
- what they share freely, and what they share only when asked about the topic (these become facts in the student's notes)
- their recorded greetings
- the full prompt sent to the model

Sam's and the board's prompts are here too.

## Class codes

<img src="screenshots/31-instructor-codes.jpg" alt="Forty class codes made for a section, with invite links" width="100%">

1. Enter the course and the number of students, then click **Make codes**.
2. Click **Copy all**, or **Download CSV for mail merge**, and send one link to each student.
3. The link fills in the code. Submitting it starts or resumes that student's run. Each **Make codes** batch creates fresh invitations.

Keep the seat-to-student list private. To disable an invitation, use **Revoke code**. To restore an existing run, open it and issue a replacement class code or a one-time recovery link for a named run.

## Invitation requests

<img src="screenshots/32-instructor-invites.jpg" alt="Invitation requests with Approve and email buttons" width="100%">

Anyone can ask to play at https://case-simulations.vercel.app/request.html. **Approve and email** creates a personal guest code and opens a drafted invitation in your own email program. The app never sends email itself.

## Runs and conversations

<img src="screenshots/33-instructor-runs.jpg" alt="The runs table: each student's phase, quarters, facts found, permit outcome, time and AI cost" width="100%">

Every game appears in the runs table with its phase, quarters played, facts found, permit outcome, minutes, AI calls and cost. Click a student to read the run.

<img src="screenshots/34-instructor-transcript.jpg" alt="One student's interviews, with the fact each answer unlocked" width="100%">

The run view shows the student's opening plan, their notes to the board, the facts they found, every interview (with the fact each answer unlocked), their questions to Sam, and the board debrief. Below the runs, **Recent API calls** lists each Anthropic and ElevenLabs call with tokens, time and estimated cost. **Download class CSV** exports one row per run for grading.

Click any call (or tab to it and press Enter) to open it in a popup, in plain text:

- **Sent:** the model, the full system prompt, the conversation so far and the answer format. For a voice call, the text that was spoken. For a transcription, how long the recording was (the audio itself is never kept).
- **Returned:** the model's answer, its stop reason and token counts, or the error if the call failed.

Each block has a Copy button. API keys are never saved. Calls made before this feature was added (Dec 4, 2026) show only their cost and tokens.

The screenshot shows a sample call seeded on a local server, so the prompt is shortened.

<img src="screenshots/35-instructor-api-call.jpg" alt="A popup showing one interview call: the system prompt and conversation sent to Claude, and the answer it returned" width="100%">

## In-class debrief: back to Tesla vs. Waymo

Every student runs the same geofenced robotaxi fleet, and better sensors have a built-in advantage in fog, so the architecture question from the original case needs the classroom. Put three strategies on screen (staffed cameras, radar in Q1, pausing every fog night) using the **Same 95% recall, different sensors** table from the audit screen, then ask:

- Which of the game's assumptions would change for a consumer driver-assistance product, as opposed to a geofenced robotaxi fleet?
- Who handles an uncertain sighting in each model (a remote operator, the driver, nobody), and what does that do to the cost of a false alarm?
- What evidence would you need about a failure before you'd trust a reported safety rate?

A good first assignment is the board's common comparison question: students explain why radar paid off in their run, when it would stop paying off, and what evidence would justify changing the plan.

**On the scoreboard.** The audit screen shows what each permit outcome costs next year (`game.permit_stakes`): clear weather only gives up about 27 fog nights of fares, conditions mean a year of replay audits, and a suspension parks the fleet for a quarter. With expected values, that adjustment brings pausing every fog night ($10.24M, worth $9.49M after next year's terms) level with buying radar in Q1 ($9.48M). Running lean with incident reports only (threshold 0.30, four operators) still comes out ahead at $10.26M, or $9.94M after the $320K of conditions. That is a teaching point (the lean company is shifting risk onto pedestrians and the city) and a calibration choice: raise the "conditions" stakes in `game.permit_stakes`, or `FOG_NIGHT_REVENUE_PER_CAR` in `fogline/engine.py`, if you want the scoreboard to punish it harder.
