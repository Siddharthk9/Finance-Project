"""AI Assistant LangGraph multi-agent chat routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.schemas.chatbot import ChatMessageOut, ChatRequest, ChatResponse
from app.services.chatbot_service import ChatbotService
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat_with_agents(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ChatbotService(db).chat(
        user=current_user,
        message=payload.message,
        session_id=payload.session_id,
    )


@router.get("/history", response_model=list[ChatMessageOut])
def get_chat_history(
    session_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ChatbotService(db).get_history(current_user.id, session_id=session_id)


@router.delete("/history")
def clear_chat_history(
    session_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ChatbotService(db).clear_history(current_user.id, session_id=session_id)
