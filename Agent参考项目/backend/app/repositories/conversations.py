from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Conversation, Message

class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(self, user_id: str) -> list[Conversation]:
        return list(self.db.scalars(select(Conversation).where(Conversation.user_id == user_id)
                                    .order_by(Conversation.updated_at.desc()).limit(100)))

    def get_for_user(self, conversation_id: str, user_id: str) -> Conversation | None:
        return self.db.scalar(select(Conversation).where(Conversation.id == conversation_id,
                                                       Conversation.user_id == user_id))

    def messages(self, conversation_id: str) -> list[Message]:
        return list(self.db.scalars(select(Message).where(Message.conversation_id == conversation_id)
                                    .order_by(Message.created_at.asc()).limit(500)))
