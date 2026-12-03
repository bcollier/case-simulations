# Deploying The Fog Line

Same setup as Faculty Twin and Slide Finder: Vercel imports the GitHub repo and redeploys on every merge to `main`; runs are stored in Supabase.

## 1. Supabase table (2 minutes)

1. Open your Supabase dashboard. Use the project Faculty Twin already uses, or create a new one.
2. **SQL Editor → New query**, paste the contents of [`supabase/migrations/001_fog_runs.sql`](supabase/migrations/001_fog_runs.sql), and click **Run**.
3. **Project Settings → API**: copy the **Project URL** and the **service_role** key. You'll paste both into Vercel in step 2.

## 2. Vercel project (5 minutes)

1. Vercel dashboard → **Add New → Project** → import `bcollier/case-simulations`.
2. Framework preset: leave what Vercel detects (FastAPI / Other). Root directory: the repo root.
3. **Environment Variables** (Production), add:

| Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | your Anthropic key (board debrief, character interviews, mentor) |
| `SUPABASE_URL` | Project URL from step 1 |
| `SUPABASE_SERVICE_ROLE_KEY` | service_role key from step 1 |
| `FOG_CODE_SECRET` | any long random string (signs completion codes and class codes; keep it stable, because changing it invalidates codes you've handed out) |
| `FOG_ADMIN_KEY` | any long random string (unlocks the instructor dashboard and CSV) |
| `FOG_MODEL` | `claude-opus-5-5` |
| `ELEVENLABS_API_KEY` | your ElevenLabs key (character voices and speech-to-text) |
| `FOG_CHAT_MODEL` | optional, default `claude-sonnet-5-5` (interviews and mentor) |
| `ELEVENLABS_TTS_MODEL`, `ELEVENLABS_STT_MODEL` | optional, defaults `eleven_flash_v2_5` and `scribe_v2` |
| `ELEVENLABS_TTS_PER_1K_CHARS`, `ELEVENLABS_STT_PER_HOUR` | optional cost-log rates, defaults `0.10` and `0.40` |

   For the two random strings, run `openssl rand -hex 24` in a terminal twice.
4. Click **Deploy**.

**Voices stay off** until `ELEVENLABS_API_KEY` is set in Vercel **and** each character's `voice_id` is filled in `fogline/scenario.py`. To pick voices, run `ELEVENLABS_API_KEY=... python3 scripts/pick_voices.py --add` locally and put the printed IDs in `scenario.py` through a pull request. Until then, students can still type with every character.

## 3. Check it

```bash
python3 scripts/smoke.py https://YOUR-DEPLOYMENT.vercel.app            # plays 4 quarters, no AI call
python3 scripts/smoke.py https://YOUR-DEPLOYMENT.vercel.app --debrief  # also runs the AI debrief (~$0.30)
```

Then play once yourself in a browser.

**Instructor dashboard:** `https://YOUR-DEPLOYMENT.vercel.app/instructor.html`. Sign in with `FOG_ADMIN_KEY` to see runs, every Anthropic and ElevenLabs call with estimated cost, and the class CSV download.
