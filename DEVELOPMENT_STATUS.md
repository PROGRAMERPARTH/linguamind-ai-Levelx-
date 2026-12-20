# Development status

## Completed

- Repository foundation, architecture documents, Docker configuration, and environment template.
- FastAPI application with JWT authentication, role checks, SQLite/PostgreSQL-compatible persistence, seed content, core learning APIs, mistake memory, adaptive recommendations, SM-2 revision, learner-state adaptation, conversations, speech-evaluation fallback, knowledge graph, analytics, and admin summaries.
- React + TypeScript dashboard with all requested navigation surfaces and functional lesson, revision, conversation, pronunciation, mistake, graph, analytics, achievement, and settings flows.
- Backend integration/unit tests cover learning, personalization, document ownership and limits, password recovery, Redis throttling, and object-storage calls; `pytest -q` passes (10 tests). Frontend API-client tests pass (3 tests).
- Frontend production build passes. Vite still reports the known large initial graph/chart bundle warning. Playwright E2E tests cover registration/onboarding/document tutoring and password-recovery navigation (2 tests).
- Alembic revisions cover the initial schema, password-reset tokens, and optional document object-storage keys. Upgrade, downgrade, and metadata parity have been validated against SQLite, and PostgreSQL offline SQL rendering passes; Compose runs migrations before the API.
- Private `.txt`/`.md` tutor ingestion, owner-scoped document management, grounded local retrieval/citations, an optional configured OpenAI answer path, Redis-backed auth throttling, `/ready`, request IDs, security headers, and Compose health checks are implemented.
- Added SMTP-configurable password reset with hashed one-time tokens, expiration, session revocation, neutral unknown-account responses, and a reset page.
- Tutor documents can optionally persist source uploads in a configured S3-compatible bucket; text chunks remain in the database for retrieval.
- Render free-demo Blueprint and same-origin API proxy are prepared; the deployment itself still requires linking the repository to an authenticated Render workspace.

## Remaining before production deployment

- Validate the migration chain against a live PostgreSQL service; this environment's Docker daemon is unavailable, so only PostgreSQL offline SQL compilation has been verified.
- Configure and verify credentials for OpenAI-compatible generation and a speech provider; phoneme-level scoring is not implemented, and the local evaluator is only a transcription-overlap approximation.
- Configure and verify SMTP and S3-compatible storage, and add background processing, semantic vector retrieval, and speech scoring; add audit-log retention and deployment-specific monitoring/load/security verification.
- Authentication remains bearer-token based with no cookies (`allow_credentials=False`), so cookie CSRF protection is not currently applicable. Reassess if authentication moves to cookies.

## Commands

```powershell
cd linguamind-ai
docker compose up --build
# or see README.md for local frontend/backend commands
```
