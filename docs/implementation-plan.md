# Implementation plan

## Phase 1 — foundation

Set up the React/Vite client, FastAPI API, SQLAlchemy schema, JWT login/session rotation, local SQLite fallback, Docker services, and onboarding. **Implemented.**

## Phase 2 — learning loop

Ship curated courses, ordered units/lessons, safe answer checking, transactional rewards, streaks, hearts that do not block access, persisted attempts, and course progress. **Implemented for the starter curriculum.**

## Phases 3–10 — personalisation

Mistake memory, targeted practice, rule-based adaptive selection, SM-2 revision, learner check-ins, graph visualisation, browser-local recording plus transcription-overlap evaluation, and a clearly labelled local conversation fallback are **implemented**. Provider-backed phonetic speech scoring, LLM/RAG ingestion, background jobs, and a trained adaptive model require production credentials/data and remain intentionally unclaimed.

## Phases 11–12 — operations

Teacher/admin API guards, analytics queries, Docker, OpenAPI, Alembic schema revisions, SMTP-backed single-use password recovery, Redis-backed authentication rate limits, readiness/request diagnostics, learner-owned text document ingestion with grounded tutor retrieval, optional S3-compatible source-file storage, and a browser E2E journey are **implemented**. Before production, validate migrations against a live PostgreSQL version; configure and verify SMTP, object storage, speech scoring, AI/vector retrieval and background processing; add an audit-log retention policy; and run deployment-specific monitoring and load/security checks.
