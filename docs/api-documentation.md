# API documentation

Interactive OpenAPI documentation is available at `/docs` while the backend is running. The versioned API is under `/api/v1`.

Core journey endpoints: `POST /auth/register`, `POST /auth/login`, `PATCH /users/me`, `GET /courses`, `POST /courses/{id}/enroll`, `GET /lessons/{id}`, `POST /exercises/{id}/attempt`, `GET /mistakes`, `GET /revision/today`, and `POST /revision/submit`.

Protected endpoints use `Authorization: Bearer <access_token>`. Paginated list endpoints return `items`, `total`, `limit`, and `offset` where relevant. Errors follow FastAPI’s `detail` field.

Document tutor endpoints: `POST /tutor/documents` accepts a UTF-8 `.txt` or `.md` multipart upload up to 2 MiB; `GET /tutor/documents` lists the authenticated learner's files; `DELETE /tutor/documents/{id}` removes only that learner's document; and `POST /tutor/ask` accepts `{"question":"..."}`. Answers cite only matched learner-owned excerpts or curated concepts. When an OpenAI-compatible key is configured, the question and retrieved excerpts are sent to that provider; otherwise the local lexical excerpt fallback is used. Original files are stored in the database-derived chunks unless an S3-compatible object-storage bucket is configured.

Operational endpoints: `/health` is a liveness check and `/ready` checks database connectivity. Requests return an `X-Request-ID` and log method, path, status, and elapsed time. Docker Compose enables Redis-backed rate limits for registration, login, and token refresh; if the Redis rate-limit store is unavailable, those endpoints fail closed with `503`.

Password recovery: `POST /auth/forgot-password` accepts `{"email":"..."}` and returns a neutral response when SMTP is configured; it does not reveal whether the account exists. `POST /auth/reset-password` accepts `{"token":"...","new_password":"..."}`. Reset tokens are stored hashed, expire after 30 minutes, can be used once, and revoke outstanding refresh sessions. Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_SENDER`, optional SMTP credentials, and either STARTTLS (`SMTP_USE_TLS=true`) or implicit TLS (`SMTP_USE_SSL=true`) in the deployment environment.
