# LINGUAMIND AI

**Learn smarter. Speak better. Remember forever.**

LINGUAMIND AI is an original, adaptive language-learning platform. It centres the learner’s own answer history: mistakes become targeted practice, vocabulary follows a transparent review schedule, and every difficulty adjustment has an explanation.

## What runs today

- Secure registration/login, password hashing, short-lived access tokens, and refresh-token rotation.
- Editable onboarding and user-controlled learning preferences.
- Persisted courses, lessons, exercise validation, XP, streaks, non-blocking hearts, and progress.
- Mistake memory, weak-concept analytics, personalised practice, and a prerequisite knowledge graph.
- Rule-based adaptive difficulty with a plain-language reason.
- SM-2-style vocabulary reviews with transparent prioritisation language.
- Browser-local audio recording, persisted transcription-overlap pronunciation reports, and an explicit limitation label.
- Scenario conversations, persisted history, and a local fallback that labels itself when no AI provider is configured.
- Private text/Markdown document ingestion, learner-owned lexical retrieval, a document tutor, and citations to retrieved source excerpts.
- Configurable SMTP password recovery with short-lived, single-use reset links and refresh-session revocation.
- Student analytics, achievement view, leaderboard, teacher/admin-protected APIs, Redis-backed auth rate limiting in Compose, readiness checks, request IDs, and security response headers.

Provider-dependent features are deliberately not faked: password-reset email requires SMTP settings; original document files use an optional S3-compatible bucket; speech transcription and phoneme-level scoring still require a configured speech adapter. The AI tutor uses cited local excerpts when no OpenAI-compatible provider is configured; when configured, only the question and retrieved excerpts are sent to it.

## Quick start (local)

Requirements: Node 22+, Python 3.13+, and optionally PostgreSQL/Redis for deployment parity.

```powershell
cd linguamind-ai
Copy-Item .env.example .env

cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd linguamind-ai\frontend
npm install
npm run dev
```

Open `http://localhost:5173`; API docs are at `http://localhost:8000/docs`. The local default is SQLite and seeds a small, curated English foundation course. Do not use the default development `SECRET_KEY` outside local development.

## Docker

Set a long random `SECRET_KEY` and non-default `POSTGRES_PASSWORD` in `.env`, then:

```powershell
cd linguamind-ai
docker compose up --build
```

Docker runs PostgreSQL, Redis, a one-shot Alembic migration service, the FastAPI service, and the static frontend. Compose waits for migrations and service health checks before starting dependent services. Redis-backed request limits are enabled in Compose; standalone local development leaves them disabled unless Redis is running.

## Render demo deployment

The root `render.yaml` defines a free demo stack for the FastAPI API, reverse-proxied frontend, Redis-compatible Key Value, and PostgreSQL. Deploy the Blueprint from the Render Dashboard using the GitHub repository. The frontend and API share one public origin; the Blueprint generates the API signing key automatically.

**Free-tier limitation:** Render's free PostgreSQL expires after 30 days and is deleted after its upgrade grace period; free web services can sleep when idle and free Key Value has no persistence. Use only demo data and upgrade PostgreSQL before relying on saved learner records. SMTP, AI, speech, and object-storage providers remain optional and are not configured by this Blueprint.

## Verification

```powershell
cd backend
.\.venv\Scripts\python -m pytest -q

cd ..\frontend
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

The current build has a Vite warning about a sizeable client bundle (React Flow and chart libraries); code-split feature routes before a bandwidth-sensitive launch.

## Project layout

```text
frontend/     React, TypeScript, React Router, Zustand, Query, charts, graph UI
backend/      FastAPI, SQLAlchemy 2, JWT security, services, models, tests
docs/         architecture, workflow analysis, API, database, ML and user guides
```

Read [the implementation plan](docs/implementation-plan.md), [architecture](docs/architecture.md), and [original workflow analysis](docs/reverse-engineering-analysis.md) before extending provider-backed features.
