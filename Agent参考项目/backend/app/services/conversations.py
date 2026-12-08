from sqlalchemy.orm import Session
from app.models import Conversation
from app.repositories.conversations import ConversationRepository

class ConversationService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ConversationRepository(db)

    def create(self, user_id: str, title: str) -> Conversation:
        item = Conversation(user_id=user_id, title=title.strip() or "新会话")
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def list_for_user(self, user_id: str):
        return self.repository.list_for_user(user_id)
