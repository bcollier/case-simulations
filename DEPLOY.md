# Deploying The Fog Line

Same setup as Faculty Twin and Slide Finder: Vercel imports the GitHub repo and redeploys on every merge to `main`; runs are stored in Supabase.

## 1. Supabase table (2 minutes)

1. Open your Supabase dashboard. Use the project Faculty Twin already uses, or create a new one.
2. Apply [`001_fog_runs.sql`](supabase/migrations/001_fog_runs.sql) and [`002_fog_usage.sql`](supabase/migrations/002_fog_usage.sql) in order in **SQL Editor → New query**. Existing deployments need the additive usage migration before the new app is deployed.
3. In **Integrations → Data API → Settings**, set **Max rows** to 2,000. The app reads in 500-row pages.
4. Copy the project URL and the service-role key into Vercel.

## 2. Vercel project (5 minutes)

1. Vercel dashboard → **Add New → Project** → import `bcollier/case-simulations`.
2. Framework preset: leave what Vercel detects (FastAPI / Other). Root directory: the repo root.
3. **Environment Variables** (Production), add:

| Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | your Anthropic key (board debrief, character interviews, mentor) |
| `SUPABASE_URL` | Project URL from step 1 |
| `SUPABASE_SERVICE_ROLE_KEY` | service_role key from step 1 |
| `FOG_CODE_SECRET` | random string of at least 32 characters for session and completion signatures. Keep it stable after deployment. |
| `FOG_ADMIN_KEY` | any long random string (unlocks the instructor dashboard and CSV) |
| `FOG_MODEL` | `claude-opus-5-5` |
| `ELEVENLABS_API_KEY` | your ElevenLabs key (character voices and speech-to-text) |
| `FOG_CHAT_MODEL` | optional, default `claude-sonnet-5-5` (interviews and mentor) |
| `ELEVENLABS_TTS_MODEL`, `ELEVENLABS_STT_MODEL` | optional, defaults `eleven_flash_v2_5` and `scribe_v2` |
| `ELEVENLABS_TTS_PER_1K_CHARS`, `ELEVENLABS_STT_PER_HOUR` | optional cost-log rates, defaults `0.10` and `0.40` |

   For the two random strings, run `openssl rand -hex 24` in a terminal twice.
4. Click **Deploy**.

For the upgrade from the deterministic class-code format, issue new invitations for unused seats. For existing class-code runs, open the run on the instructor dashboard and use **Replace this run’s class code**. Existing named runs can receive a one-time recovery link from the same dashboard. Share replacement credentials privately.

**Voices stay off** until `ELEVENLABS_API_KEY` is set in Vercel **and** each character's `voice_id` is filled in `fogline/scenario.py`. To pick voices, run `ELEVENLABS_API_KEY=... python3 scripts/pick_voices.py --add` locally and put the printed IDs in `scenario.py` through a pull request. Until then, students can still type with every character.

## 3. Check it

```bash
python3 scripts/smoke.py https://YOUR-DEPLOYMENT.vercel.app            # plays 4 quarters, no AI call
python3 scripts/smoke.py https://YOUR-DEPLOYMENT.vercel.app --ai       # also runs the AI debrief
```

Then play once yourself in a browser.

For an invite-only site, provide the admin key to the smoke script through the
`FOG_ADMIN_KEY` environment variable.

**Instructor dashboard:** `https://YOUR-DEPLOYMENT.vercel.app/instructor.html`. Sign in with `FOG_ADMIN_KEY` to see runs, every Anthropic and ElevenLabs call with estimated cost, and the class CSV download.
