from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Achievement, Course, CourseUnit, Exercise, GrammarConcept, KnowledgeEdge, Language, Lesson, VocabularyItem


def seed_reference_content(db: Session) -> None:
    """Create a small, curated starter curriculum only for an empty database."""
    if db.scalar(select(Language.id).limit(1)):
        return
    for code, name in [("en", "English"), ("es", "Spanish"), ("fr", "French"), ("de", "German")]:
        db.add(Language(code=code, name=name))
    basics = GrammarConcept(name="Core greetings", description="Greetings and polite introductions for everyday exchanges.", category="vocabulary", difficulty="very_easy")
    present = GrammarConcept(name="Present simple", description="Use the present simple for habits, facts, and routines.", category="grammar", difficulty="easy")
    agreement = GrammarConcept(name="Subject–verb agreement", description="A present-tense verb changes to agree with its subject.", category="grammar", difficulty="medium")
    db.add_all([basics, present, agreement])
    db.flush()
    db.add_all([KnowledgeEdge(source_concept_id=basics.id, target_concept_id=present.id), KnowledgeEdge(source_concept_id=present.id, target_concept_id=agreement.id)])
    course = Course(language_code="en", title="Everyday English Foundations", description="Build clear, confident English for daily conversations through guided practice.", level="Beginner")
    db.add(course)
    db.flush()
    unit_one = CourseUnit(course_id=course.id, title="Start speaking", position=1)
    unit_two = CourseUnit(course_id=course.id, title="Talk about routines", position=2)
    db.add_all([unit_one, unit_two])
    db.flush()
    greetings = Lesson(unit_id=unit_one.id, title="Hello, nice to meet you", objective="Greet someone and introduce yourself politely.", position=1)
    routine = Lesson(unit_id=unit_two.id, title="Your daily routine", objective="Use the present simple to describe everyday activities.", position=1, prerequisite_lesson_id=greetings.id)
    db.add_all([greetings, routine])
    db.flush()
    db.add_all([
        Exercise(lesson_id=greetings.id, question="Choose the English meaning of “Hola”.", exercise_type="multiple_choice", answer_key="Hello", explanation="“Hola” is the standard Spanish greeting for “Hello”.", difficulty="easy", topic="Greetings", concept_id=basics.id, options=["Hello", "Goodbye", "Please", "Sorry"]),
        Exercise(lesson_id=greetings.id, question="Complete the greeting: Nice to ___ you.", exercise_type="fill_blank", answer_key="meet", explanation="The conventional phrase is “Nice to meet you.”", difficulty="easy", topic="Greetings", concept_id=basics.id, options=[]),
        Exercise(lesson_id=routine.id, question="Choose the correct sentence.", exercise_type="multiple_choice", answer_key="She works every day.", explanation="With she/he/it, use the present-simple verb ending -s: “works”.", difficulty="medium", topic="Present simple", concept_id=agreement.id, options=["She work every day.", "She works every day.", "She working every day.", "She is work every day."]),
        Exercise(lesson_id=routine.id, question="Arrange these words into a sentence: every / I / English / study / day", exercise_type="arrange_words", answer_key="I study English every day", explanation="English declarative order is subject + verb + object + time phrase.", difficulty="easy", topic="Present simple", concept_id=present.id, options=[]),
    ])
    db.add_all([
        VocabularyItem(language_code="en", term="hello", translation="a greeting", concept_id=basics.id),
        VocabularyItem(language_code="en", term="meet", translation="to encounter or be introduced to someone", concept_id=basics.id),
        VocabularyItem(language_code="en", term="routine", translation="a regular sequence of activities", concept_id=present.id),
        VocabularyItem(language_code="en", term="every day", translation="on each day", concept_id=present.id),
    ])
    db.add_all([
        Achievement(code="first_step", title="First step", description="Earn XP from your first correct answer."),
        Achievement(code="steady_start", title="Steady start", description="Complete your first lesson."),
    ])
    db.commit()
