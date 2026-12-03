"""ChatHistory ORM model for AI multi-agent conversations."""

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class ChatHistory(Base, TimestampMixin):
    """Persisted multi-agent conversation turn."""

    __tablename__ = "chat_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id: Mapped[str] = mapped_column(String(64), default="default", nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    active_agents: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list of agent names
    agent_trace: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON agent execution trace
    sources: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON RAG document citations

    user = relationship("User", back_populates="chat_history")
