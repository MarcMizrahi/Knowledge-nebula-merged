# 🌌 Knowledge Nebula

A self-hosted, AI-powered personal knowledge base. Upload documents, import URLs, save notes — then **search by meaning** and **chat with your knowledge** using RAG.

Live at → **[knowledgecould.lovable.app](https://knowledgecould.lovable.app)**

---

## Stack

| Layer | Technology |
|---|---|
| Frontend | Vite · React 19 · TypeScript · TanStack Router · shadcn/ui · Tailwind v4 |
| Backend | Supabase (PostgreSQL + pgvector + pg_cron + Storage) |
| Edge Functions | Deno — `chat`, `search`, `ingest-feeds` |
| AI | Lovable AI Gateway → Gemini (chat & semantic re-ranking) |
| FT Sync | Python · Playwright (runs locally, posts to Supabase) |
| Deploy | Cloudflare Workers / Lovable |

---

## Features

| Feature | How it works |
|---|---|
| File upload | PDF, TXT, Markdown, DOCX → chunked into Supabase |
| URL import | Stores URL as a document record |
| Notes | Write directly, saved as chunks |
| Semantic search | Keyword search + AI re-ranking via Gemini |
| AI Chat (RAG) | Retrieves top chunks → Gemini answers |
| RSS Feeds | Add any RSS URL in Sources → ingested hourly via pg_cron |
| FT personal feed | Daily Playwright agent → scrapes your myFT topics → Supabase |
| Tags | Organize docs with custom tags |

---

## Getting started (local dev)

```bash
# 1. Install dependencies
bun install          # or: npm install

# 2. Copy env and fill in your Supabase keys
cp .env.example .env

# 3. Run the frontend
bun dev              # → http://localhost:5173
```

The Supabase project is already live — no local database needed.
To run Edge Functions locally: `supabase functions serve`

---

## FT Personal Feed Sync (daily agent)

Supabase handles general RSS feeds automatically (hourly via pg_cron).
The FT personal feed requires a logged-in session and runs on your Mac.

```bash
# One-time setup — installs deps, saves your FT cookies, registers daily job
bash quick_setup.sh

# Or step by step:
pip install playwright supabase browser-cookie3
playwright install chromium
python scripts/get_ft_cookies.py        # grab session from Chrome
bash scripts/install_daily_sync.sh      # register 07:00 daily launchd job
```

Runs every morning at **07:00** via macOS launchd.
Logs: `scripts/ft_sync.log`

---

## Project structure

```
├── src/                  React frontend (TanStack Router)
│   ├── components/       UI components (Chat, Search, Upload, Sources…)
│   ├── routes/           Pages: / /chat /search /upload /sources
│   ├── integrations/     Supabase client
│   └── lib/              API helpers + utils
│
├── supabase/
│   ├── functions/        Edge Functions (chat · search · ingest-feeds)
│   └── migrations/       DB schema + pgvector + feeds seed
│
├── scripts/              Local FT sync agent (runs on your Mac)
│   ├── ft_nebula_sync.py     Daily FT → Supabase ingestion
│   ├── get_ft_cookies.py     Extract FT session from Chrome
│   ├── setup_ft_auth.py      Interactive FT login + session save
│   ├── daily_sync.sh         Shell entry-point for launchd
│   └── install_daily_sync.sh Register macOS daily job
│
└── docs/                 Architecture & planning docs
```

---

## Repos merged

This repository is the canonical merge of:
- [`MarcMizrahi/claude-coder-club`](https://github.com/MarcMizrahi/claude-coder-club) — Lovable frontend + Supabase backend (production)
- [`MarcMizrahi/knowledge-nebula`](https://github.com/MarcMizrahi/knowledge-nebula) — original FastAPI prototype + FT sync scripts
