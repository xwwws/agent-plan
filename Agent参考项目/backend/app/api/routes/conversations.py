from fastapi import APIRouter, HTTPException
from app.api.deps import DbDep, CurrentUser
from app.schemas import ConversationCreate, ConversationOut, MessageOut
from app.services.conversations import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])

@router.post("", response_model=ConversationOut, status_code=201)
def create_conversation(data: ConversationCreate, db: DbDep, user: CurrentUser):
    return ConversationService(db).create(user.id, data.title)

@router.get("", response_model=list[ConversationOut])
def list_conversations(db: DbDep, user: CurrentUser):
    return ConversationService(db).list_for_user(user.id)

@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: str, db: DbDep, user: CurrentUser):
    service = ConversationService(db)
    conversation = service.repository.get_for_user(conversation_id, user.id)
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")
    return service.repository.messages(conversation_id)
