import logging
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.api.v1 import router
from app.core.config import get_settings
from app.database import Base, SessionLocal, engine
from app.database.seed import seed_reference_content
from app.services.retrieval import MAX_DOCUMENT_BYTES
import app.models  # noqa: F401 - registers metadata

settings = get_settings()
logger = logging.getLogger("linguamind.requests")


class RequestBodyTooLarge(Exception):
    pass


class DocumentUploadLimitMiddleware:
    def __init__(self, app, max_body_bytes: int):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] != "/api/v1/tutor/documents":
            await self.app(scope, receive, send)
            return

        content_length = next(
            (value for key, value in scope["headers"] if key.lower() == b"content-length"),
            None,
        )
        if content_length:
            try:
                if int(content_length) > self.max_body_bytes:
                    await JSONResponse(status_code=413, content={"detail": "Document upload request is too large"})(scope, receive, send)
                    return
            except ValueError:
                pass

        received_bytes = 0

        async def receive_with_limit():
            nonlocal received_bytes
            message = await receive()
            if message["type"] == "http.request":
                received_bytes += len(message.get("body", b""))
                if received_bytes > self.max_body_bytes:
                    raise RequestBodyTooLarge
            return message

        try:
            await self.app(scope, receive_with_limit, send)
        except RequestBodyTooLarge:
            await JSONResponse(status_code=413, content={"detail": "Document upload request is too large"})(scope, receive, send)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_reference_content(db)
    yield


app = FastAPI(title="LINGUAMIND AI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(DocumentUploadLimitMiddleware, max_body_bytes=MAX_DOCUMENT_BYTES + 65_536)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url], allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
app.include_router(router, prefix="/api/v1")


@app.middleware("http")
async def request_context(request: Request, call_next):
    supplied_id = request.headers.get("X-Request-ID", "")
    try:
        request_id = str(uuid.UUID(supplied_id))
    except ValueError:
        request_id = str(uuid.uuid4())
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Request failed", extra={"request_id": request_id, "method": request.method, "path": request.url.path})
        raise
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    logger.info(
        "Request completed",
        extra={"request_id": request_id, "method": request.method, "path": request.url.path, "status_code": response.status_code, "duration_ms": duration_ms},
    )
    return response


@app.get("/health")
def health():
    return {"status": "ok", "ai_provider_configured": bool(settings.openai_api_key), "speech_provider_configured": bool(settings.speech_api_key)}


@app.get("/ready")
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Readiness check failed")
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    return {"status": "ready"}
