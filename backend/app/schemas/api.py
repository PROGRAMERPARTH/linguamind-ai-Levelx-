from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(APIModel):
    id: str
    email: EmailStr
    display_name: str
    role: str
    onboarding_complete: bool
    native_language: str | None
    target_language: str | None
    proficiency: str | None
    learning_goal: str | None
    daily_goal_minutes: int
    xp: int
    streak: int
    hearts: int


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=100)
    native_language: str | None = None
    target_language: str | None = None
    proficiency: str | None = None
    learning_goal: str | None = None
    daily_goal_minutes: int | None = Field(default=None, ge=5, le=180)
    onboarding_complete: bool | None = None


class PreferencesUpdate(BaseModel):
    dark_mode: bool | None = None
    learner_state_enabled: bool | None = None
    correction_mode: str | None = Field(default=None, pattern="^(immediate|after_conversation|none)$")


class CourseCreate(BaseModel):
    language_code: str = Field(min_length=2, max_length=10)
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=4000)
    level: str = "Beginner"


class AnswerRequest(BaseModel):
    submitted_answer: str = Field(min_length=1, max_length=2000)
    response_time_ms: int | None = Field(default=None, ge=0, le=7_200_000)


class ReviewSubmit(BaseModel):
    vocabulary_id: str
    quality: int = Field(ge=0, le=5)


class ConversationCreate(BaseModel):
    scenario: str = Field(min_length=2, max_length=80)
    difficulty: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    correction_mode: str = Field(default="after_conversation", pattern="^(immediate|after_conversation|none)$")


class ConversationMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class SpeechEvaluate(BaseModel):
    target_sentence: str = Field(min_length=1, max_length=1000)
    recognized_sentence: str = Field(min_length=1, max_length=1000)


class TutorQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class MoodCheckinCreate(BaseModel):
    state: str = Field(pattern="^(confident|comfortable|confused|frustrated|tired|motivated)$")
    note: str | None = Field(default=None, max_length=280)


class AdminUserUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(student|teacher|admin)$")
    is_active: bool | None = None


class PlacementAnswer(BaseModel):
    exercise_id: str
    submitted_answer: str = Field(min_length=1, max_length=2000)


class PlacementRequest(BaseModel):
    answers: list[PlacementAnswer] = Field(min_length=1, max_length=20)


class Pagination(BaseModel):
    limit: int = Field(default=30, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
