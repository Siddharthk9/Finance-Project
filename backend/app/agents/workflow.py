"""LangGraph StateGraph orchestration for FinPilot AI."""

import json
from typing import Callable
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.budget_agent import BudgetPlanningAgent
from app.agents.expense_agent import ExpenseAnalysisAgent
from app.agents.financial_advisor_agent import FinancialAdvisorAgent
from app.agents.rag_agent import KnowledgeRAGAgent
from app.agents.savings_agent import SavingsGoalAgent
from app.agents.state import AgentState
from app.agents.supervisor_agent import SupervisorAgent
from app.models.chat_history import ChatHistory
from app.repositories.chat_repository import ChatRepository
from app.repositories.document_repository import DocumentRepository
from app.services.budget_service import BudgetService
from app.services.dashboard_service import DashboardService
from app.services.savings_service import SavingsService


def build_financial_context(db: Session, user_id: int) -> dict:
    """Gather the authenticated user's live DB financial records and ML insights."""
    dash = DashboardService(db)
    summary = dash.get_summary(user_id)
    analytics = dash.get_analytics(user_id)
    budgets = BudgetService(db).list_budgets(user_id)
    goals = SavingsService(db).list_goals(user_id)
    docs = DocumentRepository(db).list_for_user(user_id)

    avg_monthly_income = (
        sum(m["income"] for m in analytics.income_vs_expense) / len(analytics.income_vs_expense)
        if analytics.income_vs_expense
        else summary.current_month_income
    )

    return {
        "total_income": summary.total_income,
        "total_expenses": summary.total_expenses,
        "available_balance": summary.available_balance,
        "current_month_income": summary.current_month_income,
        "current_month_expenses": summary.current_month_expenses,
        "avg_monthly_income": round(avg_monthly_income, 2),
        "top_expense_categories": analytics.expense_by_category,
        "monthly_income_vs_expense": analytics.income_vs_expense,
        "budgets": [b.model_dump() for b in budgets],
        "savings_goals": [g.model_dump(mode="json") for g in goals],
        "expense_prediction": analytics.expense_prediction,
        "anomalies": analytics.anomaly_detection.get("anomalies", []),
        "document_count": len(docs),
    }


def _route_from_supervisor(state: AgentState) -> str:
    return state.get("next_agent", "synthesize")


def create_finpilot_graph(db: Session):
    """Compile and return the LangGraph StateGraph bound to the request DB session."""

    def initialize_state_node(state: AgentState) -> dict:
        ctx = build_financial_context(db, state["user_id"])
        return {
            "financial_context": ctx,
            "completed_agents": [],
            "agent_outputs": {},
            "rag_chunks": [],
            "sources": [],
            "trace": [
                {
                    "agent": "workflow",
                    "action": "initialize_state",
                    "detail": (
                        f"Loaded user #{state['user_id']} context "
                        f"({ctx['document_count']} docs, {len(ctx['budgets'])} budgets, "
                        f"{len(ctx['savings_goals'])} savings goals)."
                    ),
                }
            ],
        }

    def save_history_node(state: AgentState) -> dict:
        chat_repo = ChatRepository(db)
        user_msg = ChatHistory(
            user_id=state["user_id"],
            session_id=state["session_id"],
            role="user",
            content=state["query"],
            active_agents=json.dumps([]),
            agent_trace=json.dumps([]),
            sources=json.dumps([]),
        )
        chat_repo.create(user_msg)

        # Deduplicate sources while preserving order
        seen = set()
        deduped_sources = []
        for src in state.get("sources") or []:
            key = (src.get("document_name"), src.get("page"), src.get("snippet"))
            if key not in seen:
                seen.add(key)
                deduped_sources.append(src)

        active_agents = list(dict.fromkeys(state.get("completed_agents") or []))
        assistant_msg = ChatHistory(
            user_id=state["user_id"],
            session_id=state["session_id"],
            role="assistant",
            content=state.get("final_response", ""),
            active_agents=json.dumps(active_agents),
            agent_trace=json.dumps(state.get("trace") or []),
            sources=json.dumps(deduped_sources),
        )
        saved = chat_repo.create(assistant_msg)
        return {
            "sources": deduped_sources,
            "trace": [
                {
                    "agent": "workflow",
                    "action": "save_history",
                    "detail": f"Persisted conversation turn (assistant message id={saved.id}).",
                }
            ],
        }

    graph = StateGraph(AgentState)
    graph.add_node("initialize_state", initialize_state_node)
    graph.add_node("supervisor", SupervisorAgent.run_supervisor)
    graph.add_node("expense_agent", ExpenseAnalysisAgent.run)
    graph.add_node("budget_agent", BudgetPlanningAgent.run)
    graph.add_node("savings_agent", SavingsGoalAgent.run)
    graph.add_node("rag_agent", KnowledgeRAGAgent.run)
    graph.add_node("financial_advisor_agent", FinancialAdvisorAgent.run)
    graph.add_node("synthesize", SupervisorAgent.synthesize)
    graph.add_node("save_history", save_history_node)

    graph.set_entry_point("initialize_state")
    graph.add_edge("initialize_state", "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        _route_from_supervisor,
        {
            "expense_agent": "expense_agent",
            "budget_agent": "budget_agent",
            "savings_agent": "savings_agent",
            "rag_agent": "rag_agent",
            "financial_advisor_agent": "financial_advisor_agent",
            "synthesize": "synthesize",
        },
    )

    for agent_node in (
        "expense_agent",
        "budget_agent",
        "savings_agent",
        "rag_agent",
        "financial_advisor_agent",
    ):
        graph.add_edge(agent_node, "supervisor")

    graph.add_edge("synthesize", "save_history")
    graph.add_edge("save_history", END)

    return graph.compile()
