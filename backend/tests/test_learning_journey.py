import os
from uuid import uuid4
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from app.main import app


def test_registration_to_first_lesson():
    with TestClient(app) as client:
        registration = client.post("/api/v1/auth/register", json={"email": f"student-{uuid4().hex}@example.com", "password": "safe-password-123", "display_name": "Student"})
        assert registration.status_code == 201
        token = registration.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        onboarding = client.patch("/api/v1/users/me", headers=headers, json={"native_language": "es", "target_language": "en", "proficiency": "Beginner", "learning_goal": "travel", "daily_goal_minutes": 10})
        assert onboarding.status_code == 200
        course = client.get("/api/v1/courses", headers=headers).json()["items"][0]
        assert client.post(f"/api/v1/courses/{course['id']}/enroll", headers=headers).status_code == 201
        lesson_id = client.get(f"/api/v1/courses/{course['id']}", headers=headers).json()["units"][0]["lessons"][0]["id"]
        lesson = client.get(f"/api/v1/lessons/{lesson_id}", headers=headers).json()
        wrong = client.post(f"/api/v1/exercises/{lesson['exercises'][0]['id']}/attempt", headers=headers, json={"submitted_answer": "Goodbye"})
        assert wrong.status_code == 200 and not wrong.json()["correct"]
        saved = client.get("/api/v1/mistakes", headers=headers).json()["items"]
        assert len(saved) == 1
        for exercise, answer in zip(lesson["exercises"], ["Hello", "meet"]):
            result = client.post(f"/api/v1/exercises/{exercise['id']}/attempt", headers=headers, json={"submitted_answer": answer})
            assert result.json()["correct"]
