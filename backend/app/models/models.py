import enum
import uuid
from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


def uuid_str() -> str:
    return str(uuid.uuid4())


class Role(str, enum.Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class User(Timestamped, Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default=Role.student.value, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    onboarding_complete: Mapped[bool] = mapped_column(Boolean, default=False)
    native_language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    target_language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    proficiency: Mapped[str | None] = mapped_column(String(30), nullable=True)
    learning_goal: Mapped[str | None] = mapped_column(String(80), nullable=True)
    daily_goal_minutes: Mapped[int] = mapped_column(Integer, default=10)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    streak: Mapped[int] = mapped_column(Integer, default=0)
    hearts: Mapped[int] = mapped_column(Integer, default=5)
    last_activity_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class UserPreference(Timestamped, Base):
    __tablename__ = "user_preferences"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    dark_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    learner_state_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    correction_mode: Mapped[str] = mapped_column(String(30), default="after_conversation")


class RefreshSession(Timestamped, Base):
    __tablename__ = "user_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PasswordResetToken(Timestamped, Base):
    __tablename__ = "password_reset_tokens"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Language(Timestamped, Base):
    __tablename__ = "languages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    code: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(60))


class Course(Timestamped, Base):
    __tablename__ = "courses"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    language_code: Mapped[str] = mapped_column(String(10), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(30), default="Beginner")
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class CourseEnrollment(Timestamped, Base):
    __tablename__ = "course_enrollments"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_enrollment_user_course"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)


class CourseUnit(Timestamped, Base):
    __tablename__ = "course_units"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    position: Mapped[int] = mapped_column(Integer)


class Lesson(Timestamped, Base):
    __tablename__ = "lessons"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    unit_id: Mapped[str] = mapped_column(ForeignKey("course_units.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    objective: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer)
    prerequisite_lesson_id: Mapped[str | None] = mapped_column(ForeignKey("lessons.id"), nullable=True)


class GrammarConcept(Timestamped, Base):
    __tablename__ = "grammar_concepts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(60))
    difficulty: Mapped[str] = mapped_column(String(30))


class KnowledgeEdge(Timestamped, Base):
    __tablename__ = "knowledge_edges"
    __table_args__ = (UniqueConstraint("source_concept_id", "target_concept_id", name="uq_concept_edge"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    source_concept_id: Mapped[str] = mapped_column(ForeignKey("grammar_concepts.id", ondelete="CASCADE"), index=True)
    target_concept_id: Mapped[str] = mapped_column(ForeignKey("grammar_concepts.id", ondelete="CASCADE"), index=True)
    relationship: Mapped[str] = mapped_column(String(40), default="prerequisite")


class VocabularyItem(Timestamped, Base):
    __tablename__ = "vocabulary_items"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    language_code: Mapped[str] = mapped_column(String(10), index=True)
    term: Mapped[str] = mapped_column(String(120))
    translation: Mapped[str] = mapped_column(String(160))
    concept_id: Mapped[str | None] = mapped_column(ForeignKey("grammar_concepts.id"), nullable=True)
    __table_args__ = (UniqueConstraint("language_code", "term", name="uq_vocabulary_language_term"),)


class Exercise(Timestamped, Base):
    __tablename__ = "exercises"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    exercise_type: Mapped[str] = mapped_column(String(40))
    answer_key: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(20), default="easy")
    topic: Mapped[str] = mapped_column(String(100))
    concept_id: Mapped[str | None] = mapped_column(ForeignKey("grammar_concepts.id"), nullable=True)
    options: Mapped[list] = mapped_column(JSON, default=list)


class ExerciseAttempt(Timestamped, Base):
    __tablename__ = "exercise_attempts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), index=True)
    submitted_answer: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean)
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)


class LessonProgress(Timestamped, Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_progress_user_lesson"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Reward(Timestamped, Base):
    __tablename__ = "user_rewards"
    __table_args__ = (UniqueConstraint("user_id", "source_type", "source_id", name="uq_reward_once"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    source_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[str] = mapped_column(String(36))
    xp: Mapped[int] = mapped_column(Integer)


class MistakeRecord(Timestamped, Base):
    __tablename__ = "mistake_records"
    __table_args__ = (UniqueConstraint("user_id", "exercise_id", name="uq_mistake_user_exercise"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), index=True)
    concept_id: Mapped[str | None] = mapped_column(ForeignKey("grammar_concepts.id"), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(60))
    original_question: Mapped[str] = mapped_column(Text)
    submitted_answer: Mapped[str] = mapped_column(Text)
    correct_answer: Mapped[str] = mapped_column(Text)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1)
    last_occurrence: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    correction_history: Mapped[list] = mapped_column(JSON, default=list)
    mastery_status: Mapped[str] = mapped_column(String(30), default="needs_practice")


class VocabularyReview(Timestamped, Base):
    __tablename__ = "spaced_repetition_records"
    __table_args__ = (UniqueConstraint("user_id", "vocabulary_id", name="uq_review_user_vocabulary"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    vocabulary_id: Mapped[str] = mapped_column(ForeignKey("vocabulary_items.id", ondelete="CASCADE"), index=True)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    due_date: Mapped[date] = mapped_column(Date, default=date.today)
    last_quality: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Conversation(Timestamped, Base):
    __tablename__ = "conversations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    scenario: Mapped[str] = mapped_column(String(80))
    difficulty: Mapped[str] = mapped_column(String(30))
    correction_mode: Mapped[str] = mapped_column(String(30))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ConversationMessage(Timestamped, Base):
    __tablename__ = "conversation_messages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    sender: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    feedback: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PronunciationAttempt(Timestamped, Base):
    __tablename__ = "pronunciation_attempts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    target_sentence: Mapped[str] = mapped_column(Text)
    recognized_sentence: Mapped[str] = mapped_column(Text)
    score: Mapped[float] = mapped_column(Float)
    approximation: Mapped[bool] = mapped_column(Boolean, default=True)
    feedback: Mapped[dict] = mapped_column(JSON)


class MoodCheckin(Timestamped, Base):
    __tablename__ = "user_mood_checkins"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    state: Mapped[str] = mapped_column(String(30))
    note: Mapped[str | None] = mapped_column(String(280), nullable=True)


class Achievement(Timestamped, Base):
    __tablename__ = "achievements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)


class UserAchievement(Timestamped, Base):
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    achievement_id: Mapped[str] = mapped_column(ForeignKey("achievements.id", ondelete="CASCADE"), index=True)


class LearningDocument(Timestamped, Base):
    """A learner-owned, text-only source available to the tutor retrieval flow."""
    __tablename__ = "learning_documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    character_count: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)


class LearningChunk(Timestamped, Base):
    __tablename__ = "learning_document_chunks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    document_id: Mapped[str] = mapped_column(ForeignKey("learning_documents.id", ondelete="CASCADE"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("document_id", "chunk_index", name="uq_document_chunk_index"),)
