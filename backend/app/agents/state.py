"""Shared LangGraph State definition for the FinPilot AI multi-agent workflow."""

import operator
from typing import Annotated, TypedDict


class AgentState(TypedDict):
    """Shared state passed across nodes in the FinPilot LangGraph StateGraph."""

    user_id: int
    user_name: str
    currency: str
    session_id: str
    query: str
    chat_history: list[dict]
    financial_context: dict
    planned_agents: list[str]
    completed_agents: list[str]
    next_agent: str
    agent_outputs: dict[str, str]
    rag_chunks: list[dict]
    sources: list[dict]
    trace: Annotated[list[dict], operator.add]
    final_response: str
