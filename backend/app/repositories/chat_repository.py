"""ChatHistory repository."""

from sqlalchemy.orm import Session
from app.models.chat_history import ChatHistory
from app.repositories.base_repository import BaseRepository


class ChatRepository(BaseRepository[ChatHistory]):
    def __init__(self, db: Session):
        super().__init__(ChatHistory, db)

    def list_for_user(
        self, user_id: int, session_id: str | None = None, limit: int = 50
    ) -> list[ChatHistory]:
        query = self.db.query(ChatHistory).filter(ChatHistory.user_id == user_id)
        if session_id:
            query = query.filter(ChatHistory.session_id == session_id)
        return query.order_by(ChatHistory.created_at.asc(), ChatHistory.id.asc()).limit(limit).all()

    def create(self, entry: ChatHistory) -> ChatHistory:
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def clear_for_user(self, user_id: int, session_id: str | None = None) -> int:
        query = self.db.query(ChatHistory).filter(ChatHistory.user_id == user_id)
        if session_id:
            query = query.filter(ChatHistory.session_id == session_id)
        count = query.delete()
        self.db.commit()
        return count
