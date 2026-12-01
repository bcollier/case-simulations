# Deploying The Fog Line

Same setup as Faculty Twin and Slide Finder: Vercel imports the GitHub repo and redeploys on every merge to `main`; runs are stored in Supabase.

## 1. Supabase table (2 minutes)

1. Open your Supabase dashboard. Use the project Faculty Twin already uses, or create a new one.
2. **SQL Editor → New query**, paste the contents of [`supabase/migrations/001_fog_runs.sql`](supabase/migrations/001_fog_runs.sql), and click **Run**.
3. **Project Settings → API**: copy the **Project URL** and the **service_role** key. You'll paste both into Vercel in step 2.

## 2. Vercel project (5 minutes)

1. Vercel dashboard → **Add New → Project** → import `bcollier/final-project-15114`.
2. Framework preset: leave what Vercel detects (FastAPI / Other). Root directory: the repo root.
3. **Environment Variables** (Production), add:

| Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | your Anthropic key (the AI board debrief) |
| `SUPABASE_URL` | Project URL from step 1 |
| `SUPABASE_SERVICE_ROLE_KEY` | service_role key from step 1 |
| `FOG_CODE_SECRET` | any long random string (signs completion codes) |
| `FOG_ADMIN_KEY` | any long random string (unlocks the CSV export) |
| `FOG_MODEL` | `claude-opus-5-5` |

   For the two random strings, run `openssl rand -hex 24` in a terminal twice.
4. Click **Deploy**.

## 3. Check it

```bash
python3 scripts/smoke.py https://YOUR-DEPLOYMENT.vercel.app            # plays 4 quarters, no AI call
python3 scripts/smoke.py https://YOUR-DEPLOYMENT.vercel.app --debrief  # also runs the AI debrief (~$0.30)
```

Then play once yourself in a browser. The CSV export for your class is at
`https://YOUR-DEPLOYMENT.vercel.app/api/admin/export.csv?key=FOG_ADMIN_KEY`.
