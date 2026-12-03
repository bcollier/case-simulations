# Case Simulations: The Fog Line (15-114 final project)

**The Fog Line: An AI Strategy Simulation.** A single-player simulation built on my Tesla vs. Waymo teaching case. Design: [GAME_DESIGN.md](GAME_DESIGN.md) · assessment: [docs/assessment.md](docs/assessment.md) · prompts: [PROMPT_LOG.md](PROMPT_LOG.md).

**Stack** (same as Slide Finder and Faculty Twin): Python + FastAPI on Vercel, plain HTML/JS in `public/`, Supabase (REST) for runs, Claude via plain `httpx` for the board debrief, character interviews and the mentor, and ElevenLabs for voices.

**Versions:** v1.0 is built with Claude Code, including `fogline/engine.py` (detector precision-recall curves + quarter step function). Ben's hand-written contribution is a **v1.1 feature**, added after v1.0 works.

**Workflow:** changes reach `main` only through pull requests.

## Run locally

```bash
cp .env.example .env        # add ANTHROPIC_API_KEY for the live debrief (optional)
uv run --no-project --with-requirements requirements-dev.txt uvicorn main:app --reload
# open http://localhost:8000  (runs are stored in local/fogline.db)
```

## Environment variables

| Name | Needed for |
|---|---|
| `ANTHROPIC_API_KEY` | Board debrief, character interviews, mentor (offline fallbacks without it) |
| `FOG_MODEL` | Debrief model, default `claude-opus-5-5` |
| `FOG_CHAT_MODEL` | Interviews and mentor, default `claude-sonnet-5-5` (faster replies for voice) |
| `ELEVENLABS_API_KEY` | Character voices and speech-to-text. Voices stay off without it |
| `ELEVENLABS_TTS_MODEL` / `ELEVENLABS_STT_MODEL` | Defaults `eleven_flash_v2_5` and `scribe_v2` |
| `ELEVENLABS_TTS_PER_1K_CHARS` / `ELEVENLABS_STT_PER_HOUR` | Cost estimates for the log, defaults `0.10` and `0.40` (US dollars) |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Run storage (local SQLite without them) |
| `FOG_CODE_SECRET`, `FOG_ADMIN_KEY` | Completion codes; instructor dashboard and CSV |

**Class analytics:** the top of the instructor screen charts learning gains (pre/post by section, with 95% confidence intervals), time and completion, permit outcomes, decisions, investigation, the debrief rubric and AI cost. "Your classes" uses real runs; "Sample data" shows about 470 made-up students, generated in memory from the real game engine (`fogline/analytics.py`). They are never stored, never in the CSV and never in cost totals.

**AI models:** the instructor screen's "AI models" card picks the model for character interviews, Sam, the board debrief, and live character voices (Haiku 5.5, Sonnet 5.5, Opus 5.5 or Fable 5.2; ElevenLabs Flash or Multilingual). Choices are saved in the database and apply to every student within about 15 seconds. `FOG_MODEL`, `FOG_CHAT_MODEL` and `ELEVENLABS_TTS_MODEL` only set the defaults.

## Sign-in, class codes and invitations

- **Name:** students enter first name, last name and course. Names are stored with the run for your report and never sent to the AI.
- **Class code (no names):** on the instructor screen, enter a course and class size to get one code and invite link per student (CSV for a mail merge). The link fills in the code and course; the same code resumes that student's game. Codes are signed with `FOG_CODE_SECRET`, so keep that value stable: changing it invalidates every code already handed out. You keep the list of who has which code; the app never learns it.
- **Invitation requests:** anyone can ask to play at `/request.html` (email, optional name, role, organization). Requests appear on the instructor screen; "Approve and email" creates a personal GUEST code and opens a drafted invitation in your own email program. The app never sends email itself.

## Instructor dashboard

Open `/instructor.html` and sign in with `FOG_ADMIN_KEY`. It shows every run (Andrew ID, phase, permit outcome, facts found), every Anthropic and ElevenLabs call with tokens, time and estimated cost, totals by purpose, and a class CSV download.

## Asset scripts

```bash
python3 scripts/make_avatars.py            # character portraits via OpenAI (OPENAI_API_KEY, model gpt-image-2)
python3 scripts/pick_voices.py             # list matching ElevenLabs voices (ELEVENLABS_API_KEY)
python3 scripts/pick_voices.py --add       # add the best match per character to your ElevenLabs library
```

Put the voice IDs it prints into `voice_id` for each character in `fogline/scenario.py`.

## Test

```bash
# Python: engine, game rules, scoring, interviews, mentor, debrief, API, cost logging (no network calls)
uv run --no-project --with-requirements requirements-dev.txt python -m pytest -q tests

# JavaScript: the practice round's detector math (public/js/sim.js)
node --test tests/js/*.test.mjs

# Play 20 complete games through a running server and check every results screen adds up
python3 scripts/playtest.py http://localhost:8000 --games 20
```

The Python tests never call Anthropic, ElevenLabs or Supabase; those calls are mocked. `scripts/playtest.py` plays varied strategies (thresholds above and below the permit line, team sizes, upgrades, pausing, incident reports vs. replay review) and checks the final screen against the quarter records: hazards missed and seen, stalls, cash, audit counts, objectives, completion code.
