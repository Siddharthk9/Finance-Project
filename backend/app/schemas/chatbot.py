"""Pydantic schemas for the LangGraph multi-agent AI assistant."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: str = Field(default="default", min_length=1, max_length=64)


class DocumentCitation(BaseModel):
    document_name: str
    page: int | None = None
    snippet: str


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    role: str
    content: str
    active_agents: list[str] = []
    agent_trace: list[dict] = []
    sources: list[DocumentCitation] = []
    created_at: datetime


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    active_agents: list[str]
    agent_trace: list[dict]
    sources: list[DocumentCitation]
    message_id: int
