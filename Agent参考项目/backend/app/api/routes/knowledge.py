from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import DbDep, CurrentUser
from app.schemas import KnowledgeIn, KnowledgeSearchIn
from app.services.rag import add_text_chunk, search_chunks

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

@router.post("/chunks", status_code=201)
def create_chunk(data: KnowledgeIn, db: DbDep, user: CurrentUser):
    try:
        chunk = add_text_chunk(db, user.id, data.source_name, data.content)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"id": chunk.id, "source_name": chunk.source_name}

@router.post("/search")
def search(data: KnowledgeSearchIn, db: DbDep, user: CurrentUser):
    try:
        chunks = search_chunks(db, user.id, data.query, data.limit)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return [{"id": item.id, "source_name": item.source_name, "content": item.content}
            for item in chunks]
