from uuid import uuid4
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import app


def create_user(client: TestClient) -> dict[str, str]:
    result = client.post("/api/v1/auth/register", json={"email": f"features-{uuid4().hex}@example.com", "password": "safe-password-123", "display_name": "Feature learner"})
    assert result.status_code == 201
    return {"Authorization": f"Bearer {result.json()['access_token']}"}


def test_personalisation_surfaces_persist_records():
    with TestClient(app) as client:
        headers = create_user(client)
        assert client.patch("/api/v1/users/me", headers=headers, json={"native_language": "es", "target_language": "en", "proficiency": "Beginner", "learning_goal": "travel"}).status_code == 200

        reviews = client.get("/api/v1/revision/today", headers=headers)
        assert reviews.status_code == 200 and reviews.json()["items"]
        word = reviews.json()["items"][0]
        assert client.post("/api/v1/revision/submit", headers=headers, json={"vocabulary_id": word["vocabulary_id"], "quality": 5}).status_code == 200

        speech = client.post("/api/v1/speech/evaluate", headers=headers, json={"target_sentence": "Nice to meet you", "recognized_sentence": "Nice meet you"})
        assert speech.status_code == 200 and speech.json()["approximation"] is True

        conversation = client.post("/api/v1/conversations", headers=headers, json={"scenario": "restaurant", "difficulty": "beginner", "correction_mode": "after_conversation"}).json()
        message = client.post(f"/api/v1/conversations/{conversation['id']}/messages", headers=headers, json={"content": "hello i want tea"})
        assert message.status_code == 200 and message.json()["provider"] == "local_rule_based"
        assert client.post(f"/api/v1/conversations/{conversation['id']}/finish", headers=headers).status_code == 200

        graph = client.get("/api/v1/knowledge-graph", headers=headers)
        assert graph.status_code == 200 and graph.json()["nodes"]
        adaptive = client.post("/api/v1/adaptive/recommend", headers=headers)
        assert adaptive.status_code == 200 and adaptive.json()["lesson_id"]
        checkin = client.post("/api/v1/learner-state/checkin", headers=headers, json={"state": "tired"})
        assert checkin.status_code == 200 and "short session" in checkin.json()["recommendation"]


def test_document_tutor_ingests_private_text_and_returns_grounded_sources():
    with TestClient(app) as client:
        owner_headers = create_user(client)
        upload = client.post(
            "/api/v1/tutor/documents",
            headers=owner_headers,
            files={"file": ("../../study-notes.txt", "Present simple describes habits and daily routines.".encode(), "text/plain")},
        )
        assert upload.status_code == 201
        document = upload.json()
        assert document["filename"] == "study-notes.txt"
        assert document["chunk_count"] == 1
        assert document["storage"] == "database"

        answer = client.post("/api/v1/tutor/ask", headers=owner_headers, json={"question": "How do I describe daily routines?"})
        assert answer.status_code == 200
        assert answer.json()["provider"] == "local_lexical_retrieval"
        assert answer.json()["sources"] == [{
            "document_id": document["id"],
            "filename": "study-notes.txt",
            "chunk_index": 0,
        }]

        other_headers = create_user(client)
        assert client.get("/api/v1/tutor/documents", headers=other_headers).json()["items"] == []
        assert client.delete(f"/api/v1/tutor/documents/{document['id']}", headers=other_headers).status_code == 404
        assert client.delete(f"/api/v1/tutor/documents/{document['id']}", headers=owner_headers).status_code == 204
        no_match = client.post("/api/v1/tutor/ask", headers=owner_headers, json={"question": "What is quantum mechanics?"})
        assert no_match.status_code == 200
        assert no_match.json()["sources"] == []
        assert "could not find support" in no_match.json()["answer"]


def test_document_tutor_rejects_unsupported_and_oversized_uploads():
    with TestClient(app) as client:
        headers = create_user(client)
        unsupported = client.post(
            "/api/v1/tutor/documents",
            headers=headers,
            files={"file": ("notes.pdf", b"not a text file", "application/pdf")},
        )
        assert unsupported.status_code == 415

        oversized = client.post(
            "/api/v1/tutor/documents",
            headers=headers,
            files={"file": ("notes.txt", b"a" * (2 * 1024 * 1024 + 1), "text/plain")},
        )
        assert oversized.status_code == 413
        excessive_request = client.post(
            "/api/v1/tutor/documents",
            headers=headers,
            files={"file": ("notes.txt", b"a" * (3 * 1024 * 1024), "text/plain")},
        )
        assert excessive_request.status_code == 413


def test_readiness_and_request_security_headers():
    with TestClient(app) as client:
        response = client.get("/ready", headers={"X-Request-ID": "not-a-uuid"})
        assert response.status_code == 200
        assert response.json() == {"status": "ready"}
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert len(response.headers["x-request-id"]) == 36


def test_render_postgres_urls_use_installed_psycopg_driver():
    assert Settings(database_url="postgresql://user:pass@db.example/linguamind").database_url == "postgresql+psycopg://user:pass@db.example/linguamind"
    assert Settings(database_url="postgres://user:pass@db.example/linguamind").database_url == "postgresql+psycopg://user:pass@db.example/linguamind"


def test_password_reset_is_single_use_and_revokes_refresh_sessions(monkeypatch):
    from importlib import import_module

    router_module = import_module("app.api.v1.router")
    delivered: list[str] = []
    monkeypatch.setattr(router_module.settings, "smtp_host", "mail.example.test")
    monkeypatch.setattr(router_module.settings, "smtp_sender", "no-reply@example.test")
    monkeypatch.setattr(router_module, "send_password_reset_email", lambda _settings, _recipient, token: delivered.append(token))

    with TestClient(app) as client:
        email = f"reset-{uuid4().hex}@example.com"
        registration = client.post("/api/v1/auth/register", json={"email": email, "password": "safe-password-123", "display_name": "Reset learner"})
        assert registration.status_code == 201
        refresh_token = registration.json()["refresh_token"]
        response = client.post("/api/v1/auth/forgot-password", json={"email": email})
        assert response.status_code == 202
        assert response.json() == client.post(
            "/api/v1/auth/forgot-password",
            json={"email": f"missing-{uuid4().hex}@example.com"},
        ).json()
        assert len(delivered) == 1

        reset = client.post("/api/v1/auth/reset-password", json={"token": delivered[0], "new_password": "updated-password-456"})
        assert reset.status_code == 204
        assert client.post("/api/v1/auth/reset-password", json={"token": delivered[0], "new_password": "another-password-789"}).status_code == 400
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "updated-password-456"}).status_code == 200


def test_ai_tutor_provider_receives_only_retrieved_source_context(monkeypatch):
    from importlib import import_module
    from app.models import LearningChunk, LearningDocument

    ai_service = import_module("app.services.ai")
    seen: list[str] = []
    monkeypatch.setattr(ai_service, "_provider_reply", lambda _system, prompt: seen.append(prompt) or "The excerpt says daily routines use the present simple.")
    chunk = LearningChunk(id="chunk-1", document_id="doc-1", chunk_index=0, content="Daily routines use the present simple.")
    document = LearningDocument(id="doc-1", user_id="owner", filename="grammar.txt", content_type="text/plain", character_count=38)

    answer = ai_service.answer_from_sources("How do I describe routines?", [(chunk, document, 2)])
    assert answer["provider"] == "openai_grounded"
    assert answer["sources"][0]["filename"] == "grammar.txt"
    assert "Daily routines use the present simple." in seen[0]
