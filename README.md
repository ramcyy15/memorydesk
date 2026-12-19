<div align="center">

# MemoryDesk

### An AI help desk that remembers — and asks before it contradicts itself.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Web-Next.js%2016-000000?logo=nextdotjs&logoColor=white)
![Gemini](https://img.shields.io/badge/LLM-Google%20Gemini-8E75B2?logo=googlegemini&logoColor=white)
![Supabase](https://img.shields.io/badge/DB-Supabase%20%2B%20pgvector-3FCF8E?logo=supabase&logoColor=white)
![Cost](https://img.shields.io/badge/cost-%240.00-brightgreen)

</div>

---

## What is MemoryDesk?

Most chatbots forget you the moment the conversation ends. **MemoryDesk doesn't.**

MemoryDesk is a production-ready support desk web app with **long-term customer memory**:

1. It answers customer questions using **RAG** over Markdown help docs stored in Supabase (`pgvector`), citing every source inline.
2. It extracts customer facts (company, plan, team size, reply style, language, timezone) from messages, with an evidence quote.
3. When a new fact contradicts active memory, it stops and asks the customer to confirm. Confirming supersedes the old fact; rejecting keeps the old one. Both outcomes stay in the ledger.
4. A monochrome editorial UI shows the conversation, the customer's memory ledger, retrieved sources, and the confirmation flow in one desk.

Everything runs on free tiers: **Next.js on Vercel**, **FastAPI on Render**, **Supabase (Postgres + pgvector)**, and **Google Gemini**.

> **Demo data only.** Free-tier Gemini inputs may be used by the provider to improve models. Do not enter real customer data. The app identifies customers by email without authentication, so add real auth before using it with PII (see [Production notes](#production-notes--limitations)).

---

## Architecture

```
┌──────────────────────────────┐        ┌────────────────────────────────┐
│  Next.js 16 (Vercel)         │  HTTPS │  FastAPI (Render, Docker-free) │
│  App Router · TypeScript     │ ─────► │  Python 3.12                   │
│  Plain CSS · B/W editorial UI│  CORS  │  app/services/{desk,rag,memory,│
└──────────────────────────────┘        │  ingest}.py                    │
                                        └───────────┬───────────┬────────┘
                                                    │           │
                                       ┌────────────▼──┐   ┌────▼─────────────────┐
                                       │  Google Gemini│   │  Supabase Postgres   │
                                       │  chat + embed │   │  customers, convos,  │
                                       │  + extraction │   │  messages, memories, │
                                       └───────────────┘   │  doc_chunks (vector) │
                                                           └──────────────────────┘
```

### Request flow

- **Start session**: `POST /api/sessions` finds or creates the customer by email, opens a conversation, and returns the full desk snapshot (customer, conversation, messages, active memories, pending conflicts).
- **Send message**: `POST /api/conversations/{id}/messages`
  1. Saves the customer message.
  2. Extracts facts with Gemini (`response_schema=list[Fact]`).
  3. Saves new facts; contradictions are inserted as `pending` memories.
  4. If conflicts exist, returns them and waits for confirmation; the composer locks until resolved.
  5. Otherwise retrieves top-3 doc chunks via `match_doc_chunks` RPC, generates a grounded answer, saves it with `sources` JSON, and returns the snapshot.
- **Resolve conflict**: `POST /api/conflicts/{memory_id}/resolve` with `{conversation_id, accepted}`. Confirming marks the new memory `active` and the old one `superseded`; rejecting marks the new one `rejected`. Once no pending conflicts remain, the waiting customer message is answered using the updated memory.
- **Retry**: `POST /api/conversations/{id}/answer` retries a reply after a transient Gemini/network failure without duplicating the customer message.
- A failed fact extraction never blocks a support answer; the response includes a notice and answers with existing memory only.

---

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | Next.js 16 (App Router, TypeScript), plain CSS with custom properties, `next/font` (Geist) |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic v2 |
| LLM | Google Gemini via `google-genai` — `gemini-3.5-flash` (answers), `gemini-3.5-flash-lite` (fact extraction) |
| Embeddings | `gemini-embedding-001` (768 dimensions) |
| Database | Supabase Postgres + `pgvector`, accessed with the server-side secret key |
| Config | `python-dotenv` on the backend; Vercel environment variables on the frontend |
| Hosting | Vercel (frontend, free Hobby tier) + Render free web service (backend) |

Model names are configurable via environment variables if your Google account exposes different ones.

---

## Repository layout

```
memorydesk/
├─ backend/
│  ├─ app/
│  │  ├─ main.py              FastAPI app, CORS, rate limiting, error handlers
│  │  ├─ config.py            Env settings
│  │  ├─ clients.py           Lazy Gemini + Supabase clients
│  │  ├─ schemas.py           API + structured output models
│  │  ├─ exceptions.py        Domain errors → HTTP 404/409/502
│  │  ├─ routes/              health, sessions, chat, admin ingest
│  │  └─ services/
│  │     ├─ desk.py           Sessions, turns, conflict workflow, snapshots
│  │     ├─ rag.py            Embedding, retrieval, grounded answer
│  │     ├─ memory.py         Fact extraction, save, conflict resolution
│  │     └─ ingest.py         Markdown chunking + embedding + upsert
│  ├─ docs/                   Help docs (Markdown, one chunk per `##` section)
│  ├─ scripts/ingest.py       CLI to embed help docs
│  ├─ sql/schema.sql          Fresh database schema + RPC + RLS
│  ├─ sql/migrate_existing.sql Migration from the original tables.md database
│  ├─ legacy/                 Original learning scripts (kept for reference)
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/
│  ├─ app/                    layout, page, globals.css (B/W design system)
│  ├─ assets/LOGO.png         Original logo artwork
│  ├─ public/logo.png         Web-optimized logo used in the navbar
│  ├─ components/             DeskApp, Onboarding, HelpDialog, Transcript,
│  │                          Composer, MemoryPanel, SourcesPanel, MessageBody
│  ├─ lib/                    Typed API client, formatting helpers
│  └─ .env.example
├─ render.yaml                Render Blueprint for the backend
├─ DEPLOYMENT.md              Step-by-step deployment + every env variable
└─ DESIGN.md                  Research on "AI slop" UI and how this UI avoids it
```

---

## Local development

### 1. Database (Supabase)

1. Create a project at [supabase.com](https://supabase.com).
2. Open **SQL Editor** and run `backend/sql/schema.sql` (fresh project) **or** `backend/sql/migrate_existing.sql` (if your database was created from the original `tables.md`).
3. Copy **Project URL** and a **Secret key / service_role key** from Project Settings → API.

### 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env with GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SECRET_KEY
python scripts\ingest.py
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/health

### 3. Frontend

```powershell
cd frontend
copy .env.example .env.local
# .env.local already points at http://localhost:8000
npm install
npm run dev
```

Open http://localhost:3000. Use any fake email, or the demo customer `ana@brightbakery.test`.

---

## API reference

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Liveness + Supabase probe |
| `POST` | `/api/sessions` | `{email, name?}` → find/create customer + new conversation snapshot |
| `GET` | `/api/conversations/{id}` | Full snapshot (messages, active + pending memories, pending conflicts) |
| `POST` | `/api/conversations/{id}/messages` | `{content}` → snapshot with answer or pending conflicts |
| `POST` | `/api/conversations/{id}/answer` | Retry a pending reply after a transient failure |
| `POST` | `/api/conversations/{id}/memories` | `{key, value}` → add/update a memory manually |
| `PATCH` | `/api/conversations/{id}/memories/{memory_id}` | `{value}` → edit an active memory |
| `DELETE` | `/api/conversations/{id}/memories/{memory_id}` | Delete an active memory |
| `POST` | `/api/conflicts/{memory_id}/resolve` | `{conversation_id, accepted}` → updated snapshot |
| `POST` | `/api/admin/ingest` | Re-index help docs; requires `X-Admin-Key: $ADMIN_API_KEY` |

A **snapshot** has the shape:

```json
{
  "customer": { "id": 1, "email": "ana@brightbakery.test", "name": "Ana" },
  "conversation": { "id": 12, "customer_id": 1, "pending_turn_message_id": null },
  "messages": [{ "id": 5, "role": "agent", "content": "...", "sources": [] }],
  "memories": [{ "id": 3, "key": "plan", "value": "Pro", "status": "active" }],
  "pending_memories": [],
  "pending_conflicts": [],
  "notice": null
}
```

Operational protections: CORS allow-list, per-IP in-memory rate limiting (40 req/min default, 429 + `Retry-After`), input validation (email format allowing `.test` demo domains, 4,000-char message cap), fail-fast startup when required env vars are missing, admin-key-protected ingest, and no secrets in the frontend.

---

## Deployment (free tier)

Full instructions, env-var tables, verification steps, and troubleshooting are in [`DEPLOYMENT.md`](./DEPLOYMENT.md). Short version:

1. Run `backend/sql/migrate_existing.sql` in Supabase.
2. Deploy `backend/` to **Render** using `render.yaml`; set `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `ADMIN_API_KEY`, and later `CORS_ORIGINS`.
3. Deploy `frontend/` to **Vercel** with `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com`.
4. Put the Vercel URL into Render's `CORS_ORIGINS` and redeploy the backend.
5. Hit `POST /api/admin/ingest` with `X-Admin-Key` to index docs (already done locally if you ran `scripts/ingest.py`).

---

## Design

The UI is a quiet **black-and-white** workspace with a cool gray canvas (`#f3f4f6`), crisp white panels with hairline borders (`#e5e7eb`) and soft shadows, a single sans-serif typeface, and solid black primary buttons. Memory cards support inline add/edit/delete, full-width aligned cards with compact inline values for short facts, category icons, and an amber "Needs review" state for pending changes. Customer messages sit in right-aligned bubbles, agent messages in left-aligned bubbles, with a skeleton loader while replies are drafted and a send-icon composer. The sources panel shows cited docs plus the indexed knowledge base. The navbar keeps only actions (New conversation, Leave desk, `?`). There are no gradients, italics, monospace fonts, or emoji.

A `?` button at the end of the navbar opens an accessible help modal (native `<dialog>`, focus trap, Escape/backdrop/button dismissal, focus restored to the trigger) with a short explanation and "Try it" steps.

The checklist of 20 AI-slop indicators that were removed, the help-modal UX decisions, and the reference-driven direction are documented in [`DESIGN.md`](./DESIGN.md).

---

## Production notes & limitations

- **No authentication**: a customer is just an email string. Suitable for a fake-data demo/portfolio deployment, not real PII. Add Supabase Auth (or magic links) and derive the customer from the session before real use.
- **Render free tier**: spins down after 15 minutes idle (cold start ≈ 1 minute), 750 instance hours/month, ephemeral filesystem (all state is in Supabase, so this is safe), and Render explicitly labels free instances as not for production workloads. The first requests after idle may take up to ~90s; the frontend has a 120s timeout and a Retry action.
- **In-memory rate limiting** resets on restart and assumes one instance; use Upstash/Redis for multi-instance limits.
- **Answers are non-streaming**; the client shows a working indicator and supports retrying a failed reply without losing the message.
- **Gemini free tier** inputs may be used by the provider; keep the fake-data rule.
- **Docs changes** require re-running ingest (`python scripts/ingest.py` or the admin endpoint).
- **Supabase free projects** can pause after a week of inactivity; restore from the dashboard if the API reports database errors.

---

## Original learning scripts

The phase-by-phase scripts (`hello_gemini.py`, `ingest.py`, `ask.py`, `memory.py`, `chat.py`) are preserved in [`backend/legacy/`](./backend/legacy) for reference.
