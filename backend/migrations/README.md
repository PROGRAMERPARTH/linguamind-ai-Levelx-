# Alembic migrations

The Alembic revision chain creates and evolves the tables and indexes defined in `app.models`. PostgreSQL deployments apply reviewed revisions before the API starts; the SQLite developer fallback continues to create its schema directly.

Run these commands from `backend` when changing the schema:

```powershell
.\.venv\Scripts\alembic revision --autogenerate -m "describe schema change"
.\.venv\Scripts\alembic upgrade head
```

Review every generated revision before applying it to production. Autogeneration is not a substitute for checking data migrations, defaults, constraints, and compatibility with the production PostgreSQL version. Docker Compose runs `alembic upgrade head` in a one-shot migration service and waits for it to complete before starting the API.
