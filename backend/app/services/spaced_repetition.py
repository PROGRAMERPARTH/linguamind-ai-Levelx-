from datetime import date, timedelta
from app.models import VocabularyReview


def update_sm2(record: VocabularyReview, quality: int) -> VocabularyReview:
    """Apply the transparent SM-2 scheduling baseline (quality must be 0–5)."""
    if quality < 3:
        record.repetitions = 0
        record.interval_days = 1
    else:
        record.repetitions += 1
        if record.repetitions == 1:
            record.interval_days = 1
        elif record.repetitions == 2:
            record.interval_days = 6
        else:
            record.interval_days = max(1, round(record.interval_days * record.ease_factor))
    record.ease_factor = max(1.3, record.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
    record.last_quality = quality
    record.due_date = date.today() + timedelta(days=record.interval_days)
    return record
