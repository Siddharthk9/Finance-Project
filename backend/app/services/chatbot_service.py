"""Chatbot service invoking the LangGraph multi-agent workflow and reading history."""

import json
from sqlalchemy.orm import Session

from app.agents.workflow import create_finpilot_graph
from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.schemas.chatbot import ChatMessageOut, ChatResponse, DocumentCitation


class ChatbotService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ChatRepository(db)

    def chat(self, user: User, message: str, session_id: str = "default") -> ChatResponse:
        recent = self.repo.list_for_user(user.id, session_id=session_id, limit=10)
        history_ctx = [{"role": m.role, "content": m.content} for m in recent]

        workflow = create_finpilot_graph(self.db)
        initial_state = {
            "user_id": user.id,
            "user_name": user.full_name,
            "currency": user.currency,
            "session_id": session_id,
            "query": message.strip(),
            "chat_history": history_ctx,
            "financial_context": {},
            "planned_agents": [],
            "completed_agents": [],
            "next_agent": "",
            "agent_outputs": {},
            "rag_chunks": [],
            "sources": [],
            "trace": [],
            "final_response": "",
        }
        result = workflow.invoke(initial_state)

        latest = self.repo.list_for_user(user.id, session_id=session_id, limit=100)
        last_assistant = next((m for m in reversed(latest) if m.role == "assistant"), None)

        sources = [
            DocumentCitation(**src) for src in (result.get("sources") or [])
        ]

        return ChatResponse(
            reply=result.get("final_response", ""),
            session_id=session_id,
            active_agents=list(dict.fromkeys(result.get("completed_agents") or [])),
            agent_trace=result.get("trace") or [],
            sources=sources,
            message_id=last_assistant.id if last_assistant else 0,
        )

    def get_history(self, user_id: int, session_id: str | None = None) -> list[ChatMessageOut]:
        rows = self.repo.list_for_user(user_id, session_id=session_id, limit=100)
        output: list[ChatMessageOut] = []
        for row in rows:
            active_agents = json.loads(row.active_agents) if row.active_agents else []
            agent_trace = json.loads(row.agent_trace) if row.agent_trace else []
            raw_sources = json.loads(row.sources) if row.sources else []
            output.append(
                ChatMessageOut(
                    id=row.id,
                    session_id=row.session_id,
                    role=row.role,
                    content=row.content,
                    active_agents=active_agents,
                    agent_trace=agent_trace,
                    sources=[DocumentCitation(**s) for s in raw_sources],
                    created_at=row.created_at,
                )
            )
        return output

    def clear_history(self, user_id: int, session_id: str | None = None) -> dict:
        deleted = self.repo.clear_for_user(user_id, session_id=session_id)
        return {"message": f"Cleared {deleted} chat message(s)."}
