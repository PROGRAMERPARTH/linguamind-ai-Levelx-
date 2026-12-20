import re
from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import LearningChunk, LearningDocument

MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
CHUNK_SIZE = 900
CHUNK_OVERLAP = 140


def split_text(text: str) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    return [clean[index:index + CHUNK_SIZE] for index in range(0, len(clean), CHUNK_SIZE - CHUNK_OVERLAP)]


def _terms(value: str) -> set[str]:
    return {term for term in re.findall(r"[\w']+", value.lower()) if len(term) > 2}


def retrieve_owned_chunks(db: Session, user_id: str, question: str, limit: int = 3) -> list[tuple[LearningChunk, LearningDocument, int]]:
    """Deterministic lexical retrieval for local mode.

    Production can attach embeddings/pgvector to the same chunks. This fallback
    never says a source was used if no overlap was retrieved.
    """
    query_terms = _terms(question)
    if not query_terms:
        return []
    rows = db.execute(select(LearningChunk, LearningDocument).join(LearningDocument).where(LearningDocument.user_id == user_id)).all()
    ranked: list[tuple[LearningChunk, LearningDocument, int]] = []
    for chunk, document in rows:
        score = len(query_terms & _terms(chunk.content))
        if score:
            ranked.append((chunk, document, score))
    return sorted(ranked, key=lambda row: row[2], reverse=True)[:limit]


def grounded_local_answer(question: str, matches: list[tuple[LearningChunk, LearningDocument, int]]) -> dict:
    if not matches:
        return {"answer": "I could not find support for that question in your uploaded documents.", "sources": [], "provider": "retrieval_no_match"}
    excerpts = []
    sources = []
    for chunk, document, _ in matches:
        excerpts.append(chunk.content[:360].rstrip())
        sources.append({"document_id": document.id, "filename": document.filename, "chunk_index": chunk.chunk_index})
    return {"answer": "Here is the most relevant material from your uploaded learning documents:\n\n" + "\n\n".join(excerpts), "sources": sources, "provider": "local_lexical_retrieval"}
