# Case Simulations: The Fog Line (15-114 final project)

A single-player simulation built on my Tesla vs. Waymo teaching case. Design: [GAME_DESIGN.md](GAME_DESIGN.md) · assessment: [docs/assessment.md](docs/assessment.md) · prompts: [PROMPT_LOG.md](PROMPT_LOG.md).

**Stack** (same as Slide Finder and Faculty Twin): Python + FastAPI on Vercel, plain HTML/JS in `public/`, Supabase (REST) for runs, Claude via plain `httpx` for the AI board debrief.

**Versions:** v1.0 is built with Claude Code, including `fogline/engine.py` (detector precision-recall curves + quarter step function). Ben's hand-written contribution is a **v1.1 feature**, added after v1.0 works.

**Workflow:** changes reach `main` only through pull requests.

## Run locally

```bash
cp .env.example .env        # add ANTHROPIC_API_KEY for the live debrief (optional)
uv run --no-project --with-requirements requirements-dev.txt uvicorn main:app --reload
# open http://localhost:8000  (runs are stored in local/fogline.db)
```

## Test

```bash
uv run --no-project --with-requirements requirements-dev.txt python -m pytest -q tests
```

`tests/test_engine.py` checks the engine's contract (thresholds trade recall for precision, fog is harder than clear, fusion beats vision in fog, logging and cost rules).
