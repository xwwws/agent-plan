from openai import OpenAI
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models import DocumentChunk
from app.services.llm import get_client

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not settings.embedding_model:
        raise RuntimeError("请配置 EMBEDDING_MODEL")
    response = get_client().embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in response.data]

def add_text_chunk(db: Session, user_id: str, source_name: str, content: str) -> DocumentChunk:
    vector = embed_texts([content])[0]
    if len(vector) != settings.embedding_dimensions:
        raise ValueError(f"Embedding 维度 {len(vector)} 与设置的 {settings.embedding_dimensions} 不符")
    chunk = DocumentChunk(user_id=user_id, source_name=source_name, content=content,
                          embedding=vector, embedding_model=settings.embedding_model)
    db.add(chunk); db.commit(); db.refresh(chunk)
    return chunk

def search_chunks(db: Session, user_id: str, query: str, limit: int = 5):
    vector = embed_texts([query])[0]
    distance = DocumentChunk.embedding.cosine_distance(vector)
    return list(db.scalars(select(DocumentChunk).where(DocumentChunk.user_id == user_id)
                           .order_by(distance).limit(limit)))
