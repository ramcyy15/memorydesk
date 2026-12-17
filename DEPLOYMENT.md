# MemoryDesk — Deployment Guide (Free Tier)

This guide deploys:

- **Frontend** (Next.js 16) → **Vercel** Hobby (free)
- **Backend** (FastAPI) → **Render** Free web service
- **Database** → **Supabase** Free (Postgres + pgvector)
- **LLM / Embeddings** → **Google AI Studio / Gemini** free tier

---

## 1. Why these hosts?

| Piece | Preferred host | Why |
|---|---|---|
| Frontend | **Vercel** | Native Next.js support, global CDN, zero config, Hobby tier is free. |
| Backend | **Render** (free web service) | The backend is Python/FastAPI with existing Gemini + Supabase logic. Render runs Python natively without a credit card, supports a `render.yaml` blueprint, and is the lowest-friction free host for this stack. |
| Database | **Supabase** | Already used by the project: Postgres + pgvector + REST/RPC, 500 MB free. |

**Trade-offs to know about Render's free tier** (verified in Render's "Deploy for Free" docs):

- Spins down after **15 minutes without traffic**; next request cold-starts in about **1 minute** (sometimes up to ~90s).
- **750 free instance hours/month** per workspace.
- **Ephemeral filesystem** — safe here because conversations, memories, and doc chunks all live in Supabase.
- Free instances can restart at any time and Render says not to use them for production workloads. For a portfolio/demo with free-tier constraints this is the right compromise. If you later need no cold starts, move the same `backend/` folder to a paid Render instance, Fly.io, or Google Cloud Run.

Other free backend options if Render is unavailable: Hugging Face Spaces (Docker SDK, also sleeps) or Vercel Serverless Functions (would require porting to TypeScript or adapting FastAPI to a single handler). Render keeps the existing Python logic intact.

---

## 2. Prepare Supabase

1. Create a project at https://supabase.com (free).
2. Open **SQL Editor → New query**.
3. Run **one** of the SQL files:
   - **Existing project** (created from the original `tables.md`): paste `backend/sql/migrate_existing.sql`.
     This adds `rejected` to the memory status constraint, `conversations.pending_turn_message_id`, `messages.sources`, the `doc_chunks` table, the `match_doc_chunks` RPC, and enables RLS.
   - **Brand-new project**: paste `backend/sql/schema.sql`.
4. From **Project Settings → API**, copy:
   - **Project URL** → `SUPABASE_URL`
   - **Secret key** (Service role / `service_role` key; newer dashboards call it the secret key) → `SUPABASE_SECRET_KEY`

> Security: the backend uses the secret key server-side only and bypasses RLS. RLS is enabled with no public policies, so the anon key cannot read customer tables. Never put the secret key in Vercel or any `NEXT_PUBLIC_*` variable.

Verify the migration succeeded (optional, SQL Editor):

```sql
select column_name from information_schema.columns
where table_name = 'conversations' and column_name = 'pending_turn_message_id';

select column_name from information_schema.columns
where table_name = 'messages' and column_name = 'sources';

select proname from pg_proc where proname = 'match_doc_chunks';
```

---

## 3. Get a Gemini API key

1. Go to https://aistudio.google.com/ and create an API key.
2. Copy it → `GEMINI_API_KEY`.

Default models (override only if your account doesn't expose them):

- `GEMINI_CHAT_MODEL=gemini-3.5-flash`
- `GEMINI_EXTRACT_MODEL=gemini-3.5-flash-lite`
- `GEMINI_EMBED_MODEL=gemini-embedding-001`
- `EMBEDDING_DIM=768`

> If Gemini returns a "model not found" error, set the model env vars to a model available in your account/region. Keep `EMBEDDING_DIM=768` to match the SQL `vector(768)` column, and re-run ingest after changing the embedding model.

---

## 4. Deploy the backend on Render

### Option A — Blueprint (recommended)

1. Push this repository to GitHub (do **not** commit `.env`).
2. In Render: **New → Blueprint** → connect the repo → Render reads `render.yaml`.
3. Apply. Render creates the web service `memorydesk-api` with:
   - Root directory: `backend`
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `/api/health`
   - Plan: Free
4. Fill the environment variables Render prompts for (`sync: false`):

| Variable | Required | Value |
|---|---|---|
| `GEMINI_API_KEY` | Yes | Google AI Studio key |
| `SUPABASE_URL` | Yes | `https://<project-ref>.supabase.co` |
| `SUPABASE_SECRET_KEY` | Yes | Supabase secret / service_role key |
| `CORS_ORIGINS` | Yes (after Vercel deploy) | `https://<your-app>.vercel.app` |
| `CORS_ORIGIN_REGEX` | No | e.g. `https://memorydesk-.*\.vercel\.app` for preview deployments |
| `ADMIN_API_KEY` | Recommended | Long random string protecting the ingest endpoint |

Generate an admin key locally:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

If you don't know the Vercel URL yet, enter `http://localhost:3000` for now, finish the Vercel deploy, then update `CORS_ORIGINS` and redeploy (Render redeploys automatically on env save).

Model vars are already set in `render.yaml`: `GEMINI_CHAT_MODEL=gemini-3.5-flash`, `GEMINI_EXTRACT_MODEL=gemini-3.5-flash-lite`, `GEMINI_EMBED_MODEL=gemini-embedding-001`, `EMBEDDING_DIM=768`, `MATCH_COUNT=3`, `RATE_LIMIT_PER_MINUTE=40`.

### Option B — Manual web service

1. Render: **New → Web Service** → connect the repo.
2. Settings:
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/api/health`
   - **Instance Type**: Free
3. Add the same environment variables as the table above. Add `PYTHON_VERSION=3.12.10` as well (Render reads this to pick the Python patch version).

### Verify the backend

Open `https://<your-service>.onrender.com/api/health`. Expected:

```json
{ "status": "ok", "database": "ok", "version": "1.0.0" }
```

The first request may take ~60s while the free instance wakes up. If missing required env vars, the deploy logs show the exact missing names and the service fails fast instead of running half-configured.

### Index the help docs

Either:

- **Locally** (with `backend/.env` filled in):
  ```powershell
  cd backend
  python scripts\ingest.py
  ```
- **Remotely** (works from any machine; no shell on Render free tier):
  ```powershell
  $headers = @{ "X-Admin-Key" = "<your ADMIN_API_KEY>" }
  Invoke-RestMethod -Method Post -Uri "https://<your-service>.onrender.com/api/admin/ingest" -Headers $headers
  ```
  Expected response: `{ "chunks": 22, "sources": [ ... 4 files ... ] }`.

Re-run this whenever you edit a Markdown file in `backend/docs/`.

---

## 5. Deploy the frontend on Vercel

1. Push the repo to GitHub.
2. Vercel: **Add New → Project** → import the repository.
3. Project settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: Next.js (auto-detected)
   - **Build Command**: `npm run build` (default)
   - **Install Command**: `npm install` (default)
   - **Output Directory**: `.next` (default)
   - **Node.js Version**: 20.9+ (22.x is a good default for Next.js 16)
4. Environment variable (Production **and** Preview):

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | `https://<your-render-service>.onrender.com` |

Rules:

- No trailing slash.
- It is a `NEXT_PUBLIC_*` variable, so it is baked in at build time. If you change it, trigger a **Redeploy** — saving alone does not update the built bundle.
- Do not put any secret here; only the backend base URL belongs in the frontend.

5. Click **Deploy**. Vercel gives you `https://<project>.vercel.app`.

### Allow the Vercel origin on Render

Return to Render → service `memorydesk-api` → Environment:

```text
CORS_ORIGINS=https://<project>.vercel.app
# Optional, if you use preview deployments (each preview has a unique URL):
CORS_ORIGIN_REGEX=https://<project>-.*\.vercel\.app
```

Multiple exact origins are comma-separated: `https://app.example.com,http://localhost:3000`.

Save; Render redeploys. Open the Vercel URL and start a session with `ana@brightbakery.test` or any fake email.

---

## 6. Complete environment variable reference

### Backend (`backend/.env` locally; Render Environment in production)

| Variable | Required | Default | Notes |
|---|---|---|---|
| `GEMINI_API_KEY` | Yes | — | Google AI Studio key. Server-side only. |
| `SUPABASE_URL` | Yes | — | `https://<ref>.supabase.co` |
| `SUPABASE_SECRET_KEY` | Yes | — | Supabase secret / service_role key. Bypasses RLS; never expose. |
| `CORS_ORIGINS` | Recommended | `http://localhost:3000` | Comma-separated exact frontend origins. In production set the Vercel URL, otherwise browsers block requests. |
| `CORS_ORIGIN_REGEX` | No | unset | Regex for Vercel preview URLs, e.g. `https://memorydesk-.*\.vercel\.app`. Escape dots in JSON/`.env`: `\.vercel\.app`. |
| `ADMIN_API_KEY` | Recommended | unset (route disabled) | Shared secret for `POST /api/admin/ingest`, sent as `X-Admin-Key`. |
| `GEMINI_CHAT_MODEL` | No | `gemini-3.5-flash` | Answer generation model. |
| `GEMINI_EXTRACT_MODEL` | No | `gemini-3.5-flash-lite` | Fact extraction model. |
| `GEMINI_EMBED_MODEL` | No | `gemini-embedding-001` | Must produce `EMBEDDING_DIM` values. |
| `EMBEDDING_DIM` | No | `768` | Must match `vector(768)` in SQL and existing doc_chunks. |
| `MATCH_COUNT` | No | `3` | Number of help-doc chunks retrieved per answer. |
| `CHAT_CONFIDENCE` | No | `0.7` | Confidence stored with facts extracted from chat. |
| `RATE_LIMIT_PER_MINUTE` | No | `40` | Per-IP limit (in-memory) for `/api/*` except health/admin. |
| `DOCS_DIR` | No | `backend/docs` | Override only if you relocate the Markdown docs. |

### Frontend (`frontend/.env.local` locally; Vercel Environment in production)

| Variable | Required | Default if unset | Notes |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | Yes in production | `http://localhost:8000` | Backend base URL, no trailing slash. Rebuild/redeploy after changes. |

### Never commit

- `backend/.env`, root `.env`, `frontend/.env.local`
- Supabase secret keys, Gemini keys, admin key

All are listed in `.gitignore`. If a key leaks, rotate it in Supabase / AI Studio and update Render.

---

## 7. Local development checklist

```powershell
# Backend
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # fill GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SECRET_KEY
python scripts\ingest.py
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

- `backend/app/config.py` uses `load_dotenv()`, which finds `backend/.env` (or a repo-root `.env`) automatically.
- Local CORS default is `http://localhost:3000`.
- Backend tests/checks: `python -m compileall app scripts`.

---

## 8. Post-deploy verification

1. `GET https://<render>/api/health` → `{"status":"ok","database":"ok",...}`.
2. Open the Vercel URL; the onboarding screen should render in black and white.
3. Start a session with `ana@brightbakery.test` → desk opens with customer + memory ledger.
4. Ask "What is your refund policy?" → answer cites `[refund-policy.md #1]`; Sources panel lists 3 chunks; Memory ledger stays unchanged.
5. Send: `I run Bright Bakery. We're on the Pro plan and we have 4 people on the team. Please always reply in short bullet points.` → memories appear for company, plan, team_size, reply_style.
6. Send: `Actually we downgraded to Starter.` → a memory conflict card appears; composer locks. Click **Yes — use Starter** → Pro becomes superseded, Starter active, and the reply generates. Repeat with a conflicting value and click **No** to verify rejection.
7. Reload the page → session restores from `localStorage` via `GET /api/conversations/{id}`.
8. Browser devtools network: no Supabase or Gemini keys appear in frontend requests; only the Render API URL is called.

---

## 9. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Backend deploy exits immediately | Missing required env vars — logs list `GEMINI_API_KEY`, `SUPABASE_URL`, or `SUPABASE_SECRET_KEY`. Add them in Render and redeploy. |
| Browser console CORS error | `CORS_ORIGINS` does not exactly match the frontend origin (scheme + host, no trailing slash). Add the Vercel domain, or a regex for previews, and redeploy. |
| First message takes ~60–90s or fails with timeout | Render free instance was asleep; the next request is fast. The client timeout is 120s and failed sends keep your draft. |
| `Could not find the table/column ...` from Supabase | Migration not applied. Run `backend/sql/migrate_existing.sql` (or `schema.sql`) in the SQL Editor. |
| `/api/health` returns 503 `degraded` | Supabase unreachable or paused. Open the Supabase dashboard and restore the project; verify `SUPABASE_URL`/`SUPABASE_SECRET_KEY`. |
| `match_doc_chunks` not found / answers "I don't know" with 0 sources | Help docs not indexed or function missing. Run the SQL file, then run ingest locally or call `/api/admin/ingest`. |
| Gemini error 404 model not found | Override `GEMINI_CHAT_MODEL` / `GEMINI_EXTRACT_MODEL` / `GEMINI_EMBED_MODEL` with models available to your key. After changing the embedding model, re-run ingest. |
| Ingest returns 401 | `X-Admin-Key` doesn't match `ADMIN_API_KEY`. Returns 503 if `ADMIN_API_KEY` is unset. |
| Ingest returns 502 | Gemini embedding or Supabase upsert failed; check backend logs and key/quota. |
| 409 on send message | A memory conflict is awaiting confirmation; use the Yes/No buttons first (the UI disables the composer automatically). |
| Rate limit 429 | Default 40 requests/min per IP. Wait for `Retry-After` or raise `RATE_LIMIT_PER_MINUTE`. |
| Session won't restore after refresh | The stored conversation was deleted or backend unreachable; click Leave desk and start a new session. |
| Frontend still calls localhost after setting Vercel env | `NEXT_PUBLIC_API_URL` is build-time; trigger a new deployment. |
