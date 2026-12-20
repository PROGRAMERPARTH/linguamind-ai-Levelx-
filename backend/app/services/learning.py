import re
from datetime import date, datetime, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import Exercise, ExerciseAttempt, LessonProgress, MistakeRecord, Reward, User


def normalized(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s']", "", value.lower())).strip()


def is_correct_answer(exercise: Exercise, submitted: str) -> bool:
    return normalized(submitted) in {normalized(answer) for answer in exercise.answer_key.split("|")}


def classify_error(exercise: Exercise) -> str:
    mapping = {"fill_blank": "grammar", "translation": "translation", "arrange_words": "sentence_structure", "speaking": "pronunciation", "listening": "listening_comprehension", "multiple_choice": "vocabulary"}
    return mapping.get(exercise.exercise_type, "vocabulary")


def touch_activity(user: User) -> None:
    today = date.today()
    if user.last_activity_date == today:
        return
    user.streak = 1 if user.last_activity_date is None or (today - user.last_activity_date).days > 1 else user.streak + 1
    user.last_activity_date = today


def reward_once(db: Session, user: User, source_type: str, source_id: str, xp: int) -> bool:
    previous = db.scalar(select(Reward).where(Reward.user_id == user.id, Reward.source_type == source_type, Reward.source_id == source_id))
    if previous:
        return False
    db.add(Reward(user_id=user.id, source_type=source_type, source_id=source_id, xp=xp))
    user.xp += xp
    return True


def record_attempt(db: Session, user: User, exercise: Exercise, submitted: str, response_time_ms: int | None) -> dict:
    correct = is_correct_answer(exercise, submitted)
    attempt = ExerciseAttempt(user_id=user.id, exercise_id=exercise.id, submitted_answer=submitted, is_correct=correct, response_time_ms=response_time_ms)
    db.add(attempt)
    touch_activity(user)
    earned_xp = 0
    mistake = None
    if correct:
        if reward_once(db, user, "correct_exercise", exercise.id, 10):
            earned_xp += 10
        old = db.scalar(select(MistakeRecord).where(MistakeRecord.user_id == user.id, MistakeRecord.exercise_id == exercise.id))
        if old:
            old.mastery_status = "improving"
            history = list(old.correction_history or [])
            history.append({"at": datetime.now(timezone.utc).isoformat(), "result": "correct"})
            old.correction_history = history[-20:]
    else:
        user.hearts = max(0, user.hearts - 1)
        mistake = db.scalar(select(MistakeRecord).where(MistakeRecord.user_id == user.id, MistakeRecord.exercise_id == exercise.id))
        if mistake:
            mistake.occurrence_count += 1
            mistake.last_occurrence = datetime.now(timezone.utc)
            mistake.submitted_answer = submitted
        else:
            mistake = MistakeRecord(user_id=user.id, exercise_id=exercise.id, concept_id=exercise.concept_id, category=classify_error(exercise), original_question=exercise.question, submitted_answer=submitted, correct_answer=exercise.answer_key.split("|")[0], occurrence_count=1)
            db.add(mistake)

    total = db.scalar(select(func.count(Exercise.id)).where(Exercise.lesson_id == exercise.lesson_id)) or 0
    solved = db.scalar(select(func.count(func.distinct(ExerciseAttempt.exercise_id))).join(Exercise).where(ExerciseAttempt.user_id == user.id, Exercise.lesson_id == exercise.lesson_id, ExerciseAttempt.is_correct.is_(True))) or 0
    lesson_completed = total > 0 and solved >= total
    if lesson_completed:
        progress = db.scalar(select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id == exercise.lesson_id))
        if not progress:
            db.add(LessonProgress(user_id=user.id, lesson_id=exercise.lesson_id, completed_at=datetime.now(timezone.utc)))
            if reward_once(db, user, "lesson_completion", exercise.lesson_id, 25):
                earned_xp += 25
    db.commit()
    db.refresh(user)
    return {"correct": correct, "correct_answer": exercise.answer_key.split("|")[0], "explanation": exercise.explanation, "earned_xp": earned_xp, "hearts": user.hearts, "lesson_completed": lesson_completed, "mistake_id": mistake.id if mistake else None}


def difficulty_recommendation(db: Session, user: User) -> dict:
    recent = db.execute(select(ExerciseAttempt.is_correct).where(ExerciseAttempt.user_id == user.id).order_by(ExerciseAttempt.created_at.desc()).limit(12)).scalars().all()
    accuracy = sum(recent) / len(recent) if recent else 0.5
    repeated = db.scalar(select(func.count(MistakeRecord.id)).where(MistakeRecord.user_id == user.id, MistakeRecord.occurrence_count >= 2)) or 0
    if len(recent) >= 4 and accuracy >= 0.85 and repeated == 0:
        return {"difficulty": "hard", "reason": "Your recent accuracy is strong and there are no recurring errors."}
    if accuracy < 0.55 or repeated >= 2:
        return {"difficulty": "easy", "reason": "Recent answers or repeated mistakes indicate that reinforcement will help."}
    return {"difficulty": "medium", "reason": "A balanced challenge best matches your current learning evidence."}
