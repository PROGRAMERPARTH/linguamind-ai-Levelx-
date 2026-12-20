# LINGUAMIND AI architecture

LINGUAMIND is a modular React/FastAPI application. The browser uses an HTTP API only; credentials and AI-provider keys stay server-side.

```text
React + TypeScript UI
        | REST / JWT bearer token
FastAPI routers -> service layer -> SQLAlchemy repositories -> PostgreSQL
        |                         |                     \
        |                         |                      Redis-backed auth rate limits
        |                         |                      S3-compatible document storage (optional)
        |                         +-> OpenAI-compatible provider (optional)
        +-> browser media upload -> validated speech adapter (optional)
```

`services/learning.py` owns answer validation, XP, progress, mistake persistence, and the rule-based difficulty explanation in one database transaction. This prevents a double submission from producing duplicate rewards. `services/spaced_repetition.py` implements deterministic SM-2 scheduling, while learner state remains opt-in and is based only on self-report plus learning behaviour.

The local fallback uses SQLite so the application can be started without infrastructure. Deployments must set `DATABASE_URL` to PostgreSQL and use Alembic migrations. OpenAI and speech services are optional integrations: their absence never masquerades as an AI result.

## Security boundaries

- Passwords are hashed with bcrypt through Passlib; never stored or returned.
- Short-lived access tokens and rotating refresh session identifiers are verified on the server.
- Role checks protect content-management and admin routes.
- API models validate request shapes; object ownership is checked for learning records.
- Password-reset tokens are hashed, expire, are one-time use, and revoke outstanding refresh sessions.
- Auth rate limits use Redis in Docker Compose and fail closed when the configured rate-limit store is unavailable.
- Audio upload endpoints must enforce type and size limits before provider forwarding (provider connection remains disabled until configured).
- CORS is restricted to `FRONTEND_URL`.
