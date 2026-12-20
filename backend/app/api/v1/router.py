import hashlib
import logging
import secrets
from datetime import date, datetime, timedelta, timezone
from pathlib import PurePosixPath
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user, require_role
from app.core.config import get_settings
from app.core.security import decode_token, hash_password, make_token, token_hash, verify_password
from app.core.rate_limit import enforce_rate_limit
from app.database import get_db
from app.models import Achievement, Conversation, ConversationMessage, Course, CourseEnrollment, CourseUnit, Exercise, ExerciseAttempt, GrammarConcept, KnowledgeEdge, Language, LearningChunk, LearningDocument, Lesson, LessonProgress, MistakeRecord, MoodCheckin, PasswordResetToken, PronunciationAttempt, RefreshSession, Reward, User, UserAchievement, UserPreference, VocabularyItem, VocabularyReview
from app.schemas import AdminUserUpdate, AnswerRequest, ConversationCreate, ConversationMessageCreate, CourseCreate, LoginRequest, MoodCheckinCreate, PasswordResetConfirm, PasswordResetRequest, PlacementRequest, PreferencesUpdate, RefreshRequest, RegisterRequest, ReviewSubmit, SpeechEvaluate, TokenResponse, TutorQuestion, UserOut, UserUpdate
from app.services.ai import answer_from_sources, conversation_reply, explain_mistake, pronunciation_overlap
from app.services.email import send_password_reset_email
from app.services.object_storage import delete_document_object, store_document_object
from app.services.learning import difficulty_recommendation, is_correct_answer, record_attempt
from app.services.retrieval import MAX_DOCUMENT_BYTES, grounded_local_answer, retrieve_owned_chunks, split_text
from app.services.spaced_repetition import update_sm2

router = APIRouter()
settings = get_settings()
logger = logging.getLogger(__name__)


def issue_tokens(db: Session, user: User) -> TokenResponse:
    access = make_token(user.id, user.role, "access", timedelta(minutes=settings.access_token_expire_minutes))
    refresh = make_token(user.id, user.role, "refresh", timedelta(days=settings.refresh_token_expire_days))
    payload = decode_token(refresh, "refresh")
    db.add(RefreshSession(user_id=user.id, token_hash=token_hash(payload["jti"]), expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)))
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


def user_view(user: User) -> dict:
    return {key: getattr(user, key) for key in ("id", "email", "display_name", "role", "onboarding_complete", "native_language", "target_language", "proficiency", "learning_goal", "daily_goal_minutes", "xp", "streak", "hearts")}


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "register", 5, 3600)
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(status_code=409, detail="An account already exists for this email")
    user = User(email=body.email.lower(), display_name=body.display_name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id))
    db.commit()
    return issue_tokens(db, user)


@router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "login", 10, 60)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    return issue_tokens(db, user)


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "refresh", 30, 60)
    try:
        payload = decode_token(body.refresh_token, "refresh")
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash(payload["jti"]), RefreshSession.revoked_at.is_(None)))
    user = db.scalar(select(User).where(User.id == payload["sub"], User.is_active.is_(True)))
    if not session or not user:
        raise HTTPException(status_code=401, detail="Refresh token is no longer valid")
    session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return issue_tokens(db, user)


@router.post("/auth/logout", status_code=204)
def logout(body: RefreshRequest, db: Session = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token, "refresh")
    except ValueError:
        return
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash(payload["jti"]), RefreshSession.revoked_at.is_(None)))
    if session:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()


@router.post("/auth/forgot-password", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(body: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "password-reset-request", 5, 3600)
    if not settings.smtp_host or not settings.smtp_sender:
        raise HTTPException(status_code=503, detail="Password-reset email delivery is not configured")
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user:
        raw_token = secrets.token_urlsafe(32)
        reset = PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
        db.add(reset)
        db.commit()
        try:
            send_password_reset_email(settings, user.email, raw_token)
        except Exception:
            logger.exception("Password-reset email delivery failed")
            reset.used_at = datetime.now(timezone.utc)
            db.commit()
    return {"message": "If an account exists for that email, password-reset instructions have been sent."}


@router.post("/auth/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(body: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "password-reset-confirm", 10, 3600)
    now = datetime.now(timezone.utc)
    reset = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hashlib.sha256(body.token.encode()).hexdigest(),
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
    )
    if not reset:
        raise HTTPException(status_code=400, detail="Reset token is invalid or expired")
    user = db.get(User, reset.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="Reset token is invalid or expired")
    user.password_hash = hash_password(body.new_password)
    reset.used_at = now
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )
    db.execute(
        update(RefreshSession)
        .where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()


@router.get("/users/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return user_view(user)


@router.patch("/users/me", response_model=UserOut)
def update_me(body: UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    if user.native_language and user.target_language and user.proficiency and user.learning_goal:
        user.onboarding_complete = True
    db.commit()
    db.refresh(user)
    return user_view(user)


@router.get("/users/preferences")
def preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    return {"dark_mode": pref.dark_mode, "learner_state_enabled": pref.learner_state_enabled, "correction_mode": pref.correction_mode}


@router.patch("/users/preferences")
def update_preferences(body: PreferencesUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(pref, field, value)
    db.commit()
    return preferences(user, db)


def course_view(db: Session, course: Course, user_id: str | None = None, detailed: bool = False) -> dict:
    units = db.scalars(select(CourseUnit).where(CourseUnit.course_id == course.id).order_by(CourseUnit.position)).all()
    lesson_count = sum(db.scalar(select(func.count(Lesson.id)).where(Lesson.unit_id == unit.id)) or 0 for unit in units)
    completed = 0
    if user_id:
        completed = db.scalar(select(func.count(LessonProgress.id)).join(Lesson).join(CourseUnit).where(LessonProgress.user_id == user_id, CourseUnit.course_id == course.id)) or 0
    data = {"id": course.id, "language_code": course.language_code, "title": course.title, "description": course.description, "level": course.level, "lesson_count": lesson_count, "completed_lessons": completed, "progress_percent": round(100 * completed / lesson_count) if lesson_count else 0}
    if detailed:
        data["units"] = [{"id": unit.id, "title": unit.title, "position": unit.position, "lessons": [{"id": lesson.id, "title": lesson.title, "objective": lesson.objective, "position": lesson.position, "prerequisite_lesson_id": lesson.prerequisite_lesson_id, "completed": bool(user_id and db.scalar(select(LessonProgress.id).where(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson.id)))} for lesson in db.scalars(select(Lesson).where(Lesson.unit_id == unit.id).order_by(Lesson.position)).all()]} for unit in units]
    return data


@router.get("/courses")
def courses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.scalars(select(Course).where(Course.published.is_(True)).order_by(Course.created_at)).all()
    return {"items": [course_view(db, course, user.id) for course in items]}


@router.get("/courses/{course_id}")
def course_detail(course_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_view(db, course, user.id, True)


@router.post("/courses", status_code=201)
def create_course(body: CourseCreate, user: User = Depends(require_role("teacher", "admin")), db: Session = Depends(get_db)):
    course = Course(**body.model_dump(), created_by=user.id)
    db.add(course); db.commit(); db.refresh(course)
    return course_view(db, course, user.id)


@router.post("/courses/{course_id}/enroll", status_code=201)
def enroll(course_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Course, course_id):
        raise HTTPException(status_code=404, detail="Course not found")
    enrollment = db.scalar(select(CourseEnrollment).where(CourseEnrollment.user_id == user.id, CourseEnrollment.course_id == course_id))
    if not enrollment:
        db.add(CourseEnrollment(user_id=user.id, course_id=course_id)); db.commit()
    return {"course_id": course_id, "enrolled": True}


@router.get("/lessons")
def lessons(course_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(Lesson).order_by(Lesson.position)
    if course_id:
        query = query.join(CourseUnit).where(CourseUnit.course_id == course_id)
    return {"items": [{"id": row.id, "title": row.title, "objective": row.objective, "unit_id": row.unit_id} for row in db.scalars(query).all()]}


@router.get("/lessons/{lesson_id}")
def lesson_detail(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    exercises = db.scalars(select(Exercise).where(Exercise.lesson_id == lesson_id).order_by(Exercise.created_at)).all()
    return {"id": lesson.id, "title": lesson.title, "objective": lesson.objective, "exercises": [{"id": exercise.id, "question": exercise.question, "exercise_type": exercise.exercise_type, "options": exercise.options, "difficulty": exercise.difficulty, "topic": exercise.topic} for exercise in exercises]}


@router.post("/lessons/{lesson_id}/start")
def start_lesson(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Lesson, lesson_id):
        raise HTTPException(status_code=404, detail="Lesson not found")
    return {"lesson_id": lesson_id, "started": True}


@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    progress = db.scalar(select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson_id))
    if not progress:
        raise HTTPException(status_code=409, detail="Complete every exercise correctly before finishing this lesson")
    return {"lesson_id": lesson_id, "completed": True}


@router.get("/exercises")
def exercises(lesson_id: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(Exercise)
    if lesson_id:
        query = query.where(Exercise.lesson_id == lesson_id)
    return {"items": [{"id": e.id, "question": e.question, "type": e.exercise_type, "difficulty": e.difficulty} for e in db.scalars(query).all()]}


@router.post("/exercises/{exercise_id}/attempt")
def attempt(exercise_id: str, body: AnswerRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exercise = db.get(Exercise, exercise_id)
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")
    return record_attempt(db, user, exercise, body.submitted_answer, body.response_time_ms)


@router.get("/exercises/history")
def attempt_history(limit: int = Query(30, ge=1, le=100), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ExerciseAttempt).where(ExerciseAttempt.user_id == user.id).order_by(ExerciseAttempt.created_at.desc()).limit(limit)).all()
    return {"items": [{"id": row.id, "exercise_id": row.exercise_id, "submitted_answer": row.submitted_answer, "is_correct": row.is_correct, "created_at": row.created_at} for row in rows]}


@router.get("/mistakes")
def mistakes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(MistakeRecord).where(MistakeRecord.user_id == user.id).order_by(MistakeRecord.last_occurrence.desc())).all()
    return {"items": [{"id": row.id, "exercise_id": row.exercise_id, "question": row.original_question, "submitted_answer": row.submitted_answer, "correct_answer": row.correct_answer, "category": row.category, "occurrence_count": row.occurrence_count, "mastery_status": row.mastery_status, "last_occurrence": row.last_occurrence} for row in rows]}


@router.get("/mistakes/analytics")
def mistake_analytics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(MistakeRecord.category, func.sum(MistakeRecord.occurrence_count)).where(MistakeRecord.user_id == user.id).group_by(MistakeRecord.category)).all()
    return {"by_category": [{"category": category, "count": count} for category, count in rows], "note": "Counts are derived from saved incorrect answers."}


@router.get("/mistakes/weak-concepts")
def weak_concepts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(GrammarConcept.name, func.sum(MistakeRecord.occurrence_count).label("count")).join(MistakeRecord, MistakeRecord.concept_id == GrammarConcept.id).where(MistakeRecord.user_id == user.id).group_by(GrammarConcept.id).order_by(func.sum(MistakeRecord.occurrence_count).desc())).all()
    return {"items": [{"concept": name, "mistakes": count} for name, count in rows]}


@router.post("/mistakes/practice")
def mistake_practice(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    weak = db.scalar(select(MistakeRecord).where(MistakeRecord.user_id == user.id).order_by(MistakeRecord.occurrence_count.desc()))
    if not weak:
        return {"items": [], "message": "No saved mistakes yet — keep practising to personalise this area."}
    exercises_for_concept = db.scalars(select(Exercise).where(Exercise.concept_id == weak.concept_id)).all()
    return {"items": [{"id": e.id, "question": e.question, "type": e.exercise_type, "options": e.options} for e in exercises_for_concept], "based_on_mistake_id": weak.id}


@router.post("/mistakes/{mistake_id}/explain")
def mistake_explanation(mistake_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.get(MistakeRecord, mistake_id)
    if not record or record.user_id != user.id:
        raise HTTPException(status_code=404, detail="Mistake record not found")
    explanation = explain_mistake(record.original_question, record.submitted_answer, record.correct_answer, record.category)
    history = list(record.correction_history or [])
    history.append({"at": datetime.now(timezone.utc).isoformat(), "result": "explanation_requested", "provider": explanation["provider"]})
    record.correction_history = history[-20:]
    db.commit()
    return explanation


@router.post("/onboarding/placement")
def placement_assessment(body: PlacementRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Score only server-held answer keys; the client cannot set its own level."""
    correct = 0
    considered = 0
    for answer in body.answers:
        exercise = db.get(Exercise, answer.exercise_id)
        if exercise:
            considered += 1
            correct += int(is_correct_answer(exercise, answer.submitted_answer))
    if not considered:
        raise HTTPException(status_code=422, detail="No recognised placement exercises were submitted")
    ratio = correct / considered
    recommended = "Beginner" if ratio < .4 else "Elementary" if ratio < .7 else "Intermediate" if ratio < .9 else "Upper Intermediate"
    return {"correct": correct, "total": considered, "recommended_proficiency": recommended, "note": "This short placement estimate can be changed by the learner at any time."}


@router.post("/speech/transcribe")
def transcribe(user: User = Depends(get_current_user)):
    if not settings.speech_api_key:
        raise HTTPException(status_code=503, detail="Speech transcription is not configured. No audio was processed.")
    raise HTTPException(status_code=501, detail="Connect a provider adapter before enabling transcription.")


@router.post("/speech/evaluate")
def speech_evaluate(body: SpeechEvaluate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    feedback = pronunciation_overlap(body.target_sentence, body.recognized_sentence)
    record = PronunciationAttempt(user_id=user.id, target_sentence=body.target_sentence, recognized_sentence=body.recognized_sentence, score=feedback["score"], approximation=True, feedback=feedback)
    db.add(record); db.commit(); db.refresh(record)
    return {"id": record.id, "target_sentence": record.target_sentence, "recognized_sentence": record.recognized_sentence, "score": record.score, "approximation": True, "feedback": feedback}


@router.get("/speech/history")
def speech_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(PronunciationAttempt).where(PronunciationAttempt.user_id == user.id).order_by(PronunciationAttempt.created_at.desc()).limit(30)).all()
    return {"items": [{"id": row.id, "target_sentence": row.target_sentence, "recognized_sentence": row.recognized_sentence, "score": row.score, "approximation": row.approximation, "feedback": row.feedback, "created_at": row.created_at} for row in rows]}


def conversation_view(db: Session, item: Conversation, include_messages: bool = False) -> dict:
    data = {"id": item.id, "scenario": item.scenario, "difficulty": item.difficulty, "correction_mode": item.correction_mode, "finished_at": item.finished_at, "created_at": item.created_at}
    if include_messages:
        messages = db.scalars(select(ConversationMessage).where(ConversationMessage.conversation_id == item.id).order_by(ConversationMessage.created_at)).all()
        data["messages"] = [{"id": message.id, "sender": message.sender, "content": message.content, "feedback": message.feedback, "created_at": message.created_at} for message in messages]
    return data


@router.post("/conversations", status_code=201)
def create_conversation(body: ConversationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = Conversation(user_id=user.id, **body.model_dump())
    db.add(conversation); db.commit(); db.refresh(conversation)
    return conversation_view(db, conversation, True)


@router.get("/conversations")
def conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.created_at.desc())).all()
    return {"items": [conversation_view(db, row) for row in rows]}


@router.get("/conversations/{conversation_id}")
def conversation_detail(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(Conversation, conversation_id)
    if not item or item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation_view(db, item, True)


@router.post("/conversations/{conversation_id}/messages")
def conversation_message(conversation_id: str, body: ConversationMessageCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(Conversation, conversation_id)
    if not item or item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if item.finished_at:
        raise HTTPException(status_code=409, detail="This conversation has already finished")
    db.add(ConversationMessage(conversation_id=item.id, sender="user", content=body.content))
    reply, feedback = conversation_reply(item.scenario, item.difficulty, body.content)
    provider = (feedback or {}).get("mode", "openai")
    if item.correction_mode == "none":
        feedback = None
    assistant_message = ConversationMessage(conversation_id=item.id, sender="tutor", content=reply, feedback=feedback)
    db.add(assistant_message); db.commit(); db.refresh(assistant_message)
    return {"message": {"id": assistant_message.id, "sender": assistant_message.sender, "content": assistant_message.content, "feedback": assistant_message.feedback}, "provider": provider}


@router.post("/conversations/{conversation_id}/finish")
def finish_conversation(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(Conversation, conversation_id)
    if not item or item.user_id != user.id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = db.scalars(select(ConversationMessage).where(ConversationMessage.conversation_id == item.id, ConversationMessage.sender == "user")).all()
    item.finished_at = datetime.now(timezone.utc)
    db.commit()
    return {"conversation_id": item.id, "summary": {"turns": len(messages), "grammar_accuracy": "Not estimated without a configured AI evaluator.", "vocabulary_usage": "Review your messages for scenario words.", "continuity": "Good" if len(messages) >= 3 else "Keep the conversation going with one more question.", "provider": "local_rule_based"}}


@router.get("/knowledge-graph")
def knowledge_graph(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    concepts = db.scalars(select(GrammarConcept).order_by(GrammarConcept.created_at)).all()
    mistakes = dict(db.execute(select(MistakeRecord.concept_id, func.sum(MistakeRecord.occurrence_count)).where(MistakeRecord.user_id == user.id).group_by(MistakeRecord.concept_id)).all())
    nodes = [{"id": concept.id, "label": concept.name, "description": concept.description, "category": concept.category, "difficulty": concept.difficulty, "mastery": max(0, 100 - int(mistakes.get(concept.id, 0)) * 15), "weak": mistakes.get(concept.id, 0) >= 2} for concept in concepts]
    edges = [{"id": edge.id, "source": edge.source_concept_id, "target": edge.target_concept_id, "relationship": edge.relationship} for edge in db.scalars(select(KnowledgeEdge)).all()]
    return {"nodes": nodes, "edges": edges}


@router.get("/knowledge-graph/recommendations")
def graph_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    weak = db.scalar(select(MistakeRecord).where(MistakeRecord.user_id == user.id).order_by(MistakeRecord.occurrence_count.desc()))
    if weak and weak.concept_id:
        concept = db.get(GrammarConcept, weak.concept_id)
        return {"recommended_concept": concept.name, "reason": f"You have made {weak.occurrence_count} saved errors linked to this concept."}
    concept = db.scalar(select(GrammarConcept).order_by(GrammarConcept.created_at))
    return {"recommended_concept": concept.name if concept else None, "reason": "Start with the first curated prerequisite concept."}


@router.get("/knowledge-graph/{concept_id}")
def graph_concept(concept_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    concept = db.get(GrammarConcept, concept_id)
    if not concept:
        raise HTTPException(status_code=404, detail="Concept not found")
    prerequisites = db.execute(select(GrammarConcept.name).join(KnowledgeEdge, KnowledgeEdge.source_concept_id == GrammarConcept.id).where(KnowledgeEdge.target_concept_id == concept_id)).scalars().all()
    return {"id": concept.id, "name": concept.name, "description": concept.description, "category": concept.category, "difficulty": concept.difficulty, "prerequisites": prerequisites}


@router.post("/adaptive/recommend")
def adaptive_recommend(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = difficulty_recommendation(db, user)
    target = db.scalar(select(Exercise).where(Exercise.difficulty == result["difficulty"]).order_by(Exercise.created_at))
    # The UI opens a lesson, so expose the containing lesson rather than an unusable exercise URL.
    result["lesson_id"] = target.lesson_id if target else None
    return result


@router.get("/adaptive/difficulty")
def adaptive_difficulty(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return difficulty_recommendation(db, user)


@router.get("/adaptive/learning-path")
def learning_path(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enrolled = db.scalars(select(Course).join(CourseEnrollment).where(CourseEnrollment.user_id == user.id)).all()
    if not enrolled:
        enrolled = db.scalars(select(Course).where(Course.published.is_(True)).limit(1)).all()
    path = [course_view(db, course, user.id, True) for course in enrolled]
    recommendation = graph_recommendations(user, db)
    return {"today_minutes": user.daily_goal_minutes, "courses": path, "recommendation": recommendation, "adaptive_difficulty": difficulty_recommendation(db, user)}


def ensure_reviews(db: Session, user: User) -> None:
    existing = set(db.scalars(select(VocabularyReview.vocabulary_id).where(VocabularyReview.user_id == user.id)).all())
    vocabulary = db.scalars(select(VocabularyItem).where(VocabularyItem.language_code == (user.target_language or "en"))).all()
    created = False
    for item in vocabulary:
        if item.id not in existing:
            db.add(VocabularyReview(user_id=user.id, vocabulary_id=item.id, due_date=date.today()))
            created = True
    if created:
        db.commit()


def review_view(db: Session, record: VocabularyReview) -> dict:
    vocabulary = db.get(VocabularyItem, record.vocabulary_id)
    # A display heuristic only, not an independently validated recall prediction.
    estimated_recall = min(98, round(35 + record.repetitions * 15 + (record.ease_factor - 1.3) * 18))
    return {"id": record.id, "vocabulary_id": vocabulary.id, "term": vocabulary.term, "translation": vocabulary.translation, "due_date": record.due_date, "repetitions": record.repetitions, "interval_days": record.interval_days, "estimated_recall_percent": estimated_recall}


@router.get("/revision/today")
def revision_today(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ensure_reviews(db, user)
    records = db.scalars(select(VocabularyReview).where(VocabularyReview.user_id == user.id, VocabularyReview.due_date <= date.today()).order_by(VocabularyReview.due_date)).all()
    return {"items": [review_view(db, record) for record in records], "algorithm": "SM-2-style deterministic scheduler"}


@router.get("/revision/at-risk")
def revision_at_risk(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ensure_reviews(db, user)
    records = db.scalars(select(VocabularyReview).where(VocabularyReview.user_id == user.id, VocabularyReview.due_date <= date.today() + timedelta(days=2)).order_by(VocabularyReview.due_date)).all()
    return {"items": [review_view(db, record) for record in records], "label": "Prioritisation heuristic, not a validated forgetting prediction."}


@router.post("/revision/submit")
def revision_submit(body: ReviewSubmit, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.scalar(select(VocabularyReview).where(VocabularyReview.user_id == user.id, VocabularyReview.vocabulary_id == body.vocabulary_id))
    if not record:
        raise HTTPException(status_code=404, detail="Vocabulary review not found")
    update_sm2(record, body.quality)
    db.commit()
    return review_view(db, record)


@router.post("/learner-state/checkin")
def learner_checkin(body: MoodCheckinCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    preference = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if not preference.learner_state_enabled:
        raise HTTPException(status_code=409, detail="Learner-state personalisation is disabled in your preferences")
    db.add(MoodCheckin(user_id=user.id, **body.model_dump())); db.commit()
    return {"state": body.state, "recommendation": learner_state_action(body.state), "user_controlled": True}


def learner_state_action(state: str) -> str:
    actions = {"confused": "Review a prerequisite concept and choose an easier exercise.", "frustrated": "Take a short break, then practise one focused example.", "tired": "A short session is recommended; save harder work for later.", "confident": "Try a slightly harder exercise.", "motivated": "Continue with your planned lesson.", "comfortable": "Maintain your current difficulty."}
    return actions[state]


@router.get("/learner-state/history")
def learner_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(MoodCheckin).where(MoodCheckin.user_id == user.id).order_by(MoodCheckin.created_at.desc()).limit(20)).all()
    return {"items": [{"state": row.state, "note": row.note, "created_at": row.created_at} for row in rows]}


@router.get("/learner-state/recommendations")
def learner_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    latest = db.scalar(select(MoodCheckin).where(MoodCheckin.user_id == user.id).order_by(MoodCheckin.created_at.desc()))
    if not latest:
        return {"recommendation": "Optional check-ins let you control session adaptations.", "state": None}
    return {"state": latest.state, "recommendation": learner_state_action(latest.state), "user_controlled": True}


@router.get("/gamification/profile")
def gamification_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"xp": user.xp, "streak": user.streak, "hearts": user.hearts, "daily_goal_minutes": user.daily_goal_minutes, "hearts_message": "Hearts never lock you out; practise and continue at any time."}


@router.get("/gamification/leaderboard")
def leaderboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.xp.desc()).limit(20)).all()
    return {"items": [{"rank": index + 1, "display_name": row.display_name, "xp": row.xp, "is_current_user": row.id == user.id} for index, row in enumerate(rows)]}


@router.get("/gamification/achievements")
def achievements(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    all_achievements = db.scalars(select(Achievement)).all()
    completed_lessons = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == user.id)) or 0
    earned_codes = set()
    if user.xp >= 10: earned_codes.add("first_step")
    if completed_lessons >= 1: earned_codes.add("steady_start")
    return {"items": [{"code": item.code, "title": item.title, "description": item.description, "earned": item.code in earned_codes} for item in all_achievements]}


@router.get("/analytics/dashboard")
def analytics_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempts = db.scalars(select(ExerciseAttempt).where(ExerciseAttempt.user_id == user.id)).all()
    correct = sum(1 for item in attempts if item.is_correct)
    completed = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == user.id)) or 0
    return {"xp": user.xp, "streak": user.streak, "hearts": user.hearts, "attempts": len(attempts), "accuracy": round(100 * correct / len(attempts), 1) if attempts else 0, "completed_lessons": completed, "weekly_activity": weekly_activity(db, user.id)}


def weekly_activity(db: Session, user_id: str) -> list[dict]:
    rewards = db.scalars(select(Reward).where(Reward.user_id == user_id)).all()
    days = [(date.today() - timedelta(days=offset)) for offset in range(6, -1, -1)]
    return [{"date": day.isoformat(), "xp": sum(item.xp for item in rewards if item.created_at and item.created_at.date() == day)} for day in days]


@router.get("/analytics/performance")
def analytics_performance(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    by_topic = db.execute(select(Exercise.topic, func.avg(ExerciseAttempt.is_correct.cast(__import__('sqlalchemy').Integer))).join(Exercise, Exercise.id == ExerciseAttempt.exercise_id).where(ExerciseAttempt.user_id == user.id).group_by(Exercise.topic)).all()
    return {"by_topic": [{"topic": topic, "accuracy": round(float(value) * 100, 1)} for topic, value in by_topic], "difficulty": difficulty_recommendation(db, user)}


@router.get("/analytics/retention")
def analytics_retention(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ensure_reviews(db, user)
    records = db.scalars(select(VocabularyReview).where(VocabularyReview.user_id == user.id)).all()
    quality_rows = [item.last_quality for item in records if item.last_quality is not None]
    return {"reviewed_words": len(quality_rows), "revision_success_percent": round(100 * sum(1 for quality in quality_rows if quality >= 3) / len(quality_rows), 1) if quality_rows else 0, "due_words": sum(1 for item in records if item.due_date <= date.today())}


@router.post("/tutor/ask")
def tutor_ask(body: TutorQuestion, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="A question is required")
    matches = retrieve_owned_chunks(db, user.id, question)
    if matches:
        return answer_from_sources(question, matches)

    concepts = db.scalars(select(GrammarConcept).limit(20)).all()
    matching = next((concept for concept in concepts if concept.name.lower() in question.lower()), None)
    if matching:
        return {"answer": matching.description, "sources": [{"type": "curated_concept", "name": matching.name}], "provider": "curated_local"}
    return answer_from_sources(question, [])


@router.post("/tutor/documents", status_code=status.HTTP_201_CREATED)
def upload_tutor_document(file: UploadFile = File(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    filename = PurePosixPath((file.filename or "").replace("\\", "/")).name
    content_type = (file.content_type or "").split(";", 1)[0].lower()
    if not filename.lower().endswith((".txt", ".md")) or content_type not in {"text/plain", "text/markdown", "application/octet-stream"}:
        raise HTTPException(status_code=415, detail="Upload a UTF-8 plain-text .txt or .md document")

    content = file.file.read(MAX_DOCUMENT_BYTES + 1)
    if len(content) > MAX_DOCUMENT_BYTES:
        raise HTTPException(status_code=413, detail=f"Document exceeds the {MAX_DOCUMENT_BYTES // (1024 * 1024)} MiB limit")
    try:
        text = content.decode("utf-8-sig").strip()
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="Document must be valid UTF-8 text") from exc
    chunks = split_text(text)
    if not chunks:
        raise HTTPException(status_code=422, detail="Document is empty")

    document = LearningDocument(
        user_id=user.id,
        filename=filename[:255],
        content_type=content_type,
        character_count=len(text),
    )
    db.add(document)
    db.flush()
    try:
        storage_key = store_document_object(user.id, document.id, content, content_type)
    except Exception as exc:
        db.rollback()
        logger.exception("Document object-storage upload failed")
        raise HTTPException(status_code=503, detail="Document storage is temporarily unavailable") from exc
    document.storage_key = storage_key
    db.add_all(
        LearningChunk(document_id=document.id, chunk_index=index, content=chunk)
        for index, chunk in enumerate(chunks)
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        if storage_key:
            try:
                delete_document_object(storage_key)
            except Exception:
                logger.exception("Failed to clean up an uncommitted document object")
        raise HTTPException(status_code=503, detail="Document metadata could not be saved") from exc
    db.refresh(document)
    return {
        "id": document.id,
        "filename": document.filename,
        "character_count": document.character_count,
        "chunk_count": len(chunks),
        "storage": "object" if storage_key else "database",
    }


@router.get("/tutor/documents")
def tutor_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    documents = db.scalars(
        select(LearningDocument)
        .where(LearningDocument.user_id == user.id)
        .order_by(LearningDocument.created_at.desc())
    ).all()
    return {
        "items": [
            {
                "id": document.id,
                "filename": document.filename,
                "character_count": document.character_count,
                "created_at": document.created_at,
            }
            for document in documents
        ]
    }


@router.delete("/tutor/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tutor_document(document_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    document = db.scalar(
        select(LearningDocument).where(
            LearningDocument.id == document_id,
            LearningDocument.user_id == user.id,
        )
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.storage_key:
        try:
            delete_document_object(document.storage_key)
        except Exception as exc:
            logger.exception("Document object-storage deletion failed")
            raise HTTPException(status_code=503, detail="Document storage is temporarily unavailable") from exc
    db.query(LearningChunk).filter(LearningChunk.document_id == document.id).delete(synchronize_session=False)
    db.delete(document)
    db.commit()


@router.get("/admin/users")
def admin_users(_: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).order_by(User.created_at.desc()).limit(100)).all()
    return {"items": [user_view(row) for row in rows]}


@router.get("/admin/analytics")
def admin_analytics(_: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return {"users": db.scalar(select(func.count(User.id))) or 0, "courses": db.scalar(select(func.count(Course.id))) or 0, "attempts": db.scalar(select(func.count(ExerciseAttempt.id))) or 0, "conversations": db.scalar(select(func.count(Conversation.id))) or 0}


@router.post("/admin/courses", status_code=201)
def admin_create_course(body: CourseCreate, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return create_course(body, user, db)


@router.patch("/admin/courses/{course_id}")
def admin_patch_course(course_id: str, body: CourseCreate, _: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    for field, value in body.model_dump().items(): setattr(course, field, value)
    db.commit()
    return course_view(db, course)
