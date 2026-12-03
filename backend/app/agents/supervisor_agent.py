"""Supervisor Agent responsible for intent routing and multi-agent synthesis."""

import json
import re
from app.agents.llm_factory import invoke_gemini
from app.agents.state import AgentState

VALID_AGENTS = [
    "expense_agent",
    "budget_agent",
    "savings_agent",
    "rag_agent",
    "financial_advisor_agent",
]


class SupervisorAgent:
    """Coordinates specialized agents via LangGraph conditional routing."""

    @staticmethod
    def _rule_based_plan(query: str, has_documents: bool) -> list[str]:
        q = query.lower()
        selected: list[str] = []

        expense_kw = (
            "spend", "spent", "expense", "expenses", "transaction", "anomaly",
            "unusual", "category", "categories", "income", "cashflow", "pattern",
            "predict", "forecast", "highest", "summary", "how much",
        )
        budget_kw = (
            "budget", "budgets", "limit", "overrun", "exceeded", "utilization",
            "overspend", "allocate", "allocation", "monthly cap",
        )
        savings_kw = (
            "save", "saving", "savings", "goal", "goals", "target", "laptop",
            "emergency fund", "completion", "monthly saving", "how long",
        )
        rag_kw = (
            "document", "documents", "pdf", "uploaded", "file", "policy",
            "statement", "report", "clause", "contract", "agreement", "page",
            "according to", "in my pdf", "in my doc",
        )
        advisor_kw = (
            "what is", "explain", "concept", "advice", "guide", "guidance",
            "how should i", "50/30/20", "compound interest", "emergency fund",
            "invest", "investing", "debt", "credit score", "tax", "education",
            "tips", "strategy", "best practice",
        )

        if any(kw in q for kw in expense_kw):
            selected.append("expense_agent")
        if any(kw in q for kw in budget_kw):
            selected.append("budget_agent")
        if any(kw in q for kw in savings_kw):
            selected.append("savings_agent")
        if any(kw in q for kw in rag_kw) or (has_documents and any(w in q for w in ("doc", "pdf", "uploaded", "tax", "policy", "statement"))):
            selected.append("rag_agent")
        if any(kw in q for kw in advisor_kw):
            if has_documents and "rag_agent" not in selected and any(w in q for w in ("policy", "document", "guide")):
                selected.append("rag_agent")
            selected.append("financial_advisor_agent")

        if not selected:
            # Default balanced routing: if user has docs and asks a general question, check advisor + expense overview
            selected = ["expense_agent", "financial_advisor_agent"] if any(w in q for w in ("my", "i ", "me")) else ["financial_advisor_agent"]

        # Preserve order and deduplicate
        return list(dict.fromkeys(selected))

    @classmethod
    def plan_agents(cls, state: AgentState) -> list[str]:
        has_documents = bool(state.get("financial_context", {}).get("document_count", 0) > 0)
        rule_plan = cls._rule_based_plan(state["query"], has_documents=has_documents)

        system_prompt = (
            "You are the Supervisor Agent of FinPilot AI. Select the minimal set of specialized "
            "agents needed to answer the user's financial query.\n"
            "Available agents:\n"
            "- expense_agent: income/expense totals, spending patterns, top categories, monthly comparisons, anomaly detection, ML forecasts.\n"
            "- budget_agent: monthly budgets, budget overruns, utilization, suggested spending limits.\n"
            "- savings_agent: savings goals, required monthly savings, completion timelines.\n"
            "- rag_agent: searching the user's uploaded PDF financial documents in ChromaDB.\n"
            "- financial_advisor_agent: general financial education, concepts, budgeting/saving guidance.\n"
            'Respond ONLY with a JSON array of agent names, e.g. ["expense_agent", "budget_agent"].'
        )
        user_prompt = (
            f"User query: {state['query']}\n"
            f"User has uploaded PDF documents: {has_documents}\n"
        )
        llm_reply = invoke_gemini(system_prompt, user_prompt, temperature=0.0)
        if llm_reply:
            match = re.search(r"\[[^\]]*\]", llm_reply, re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group(0))
                    filtered = [a for a in parsed if a in VALID_AGENTS]
                    if filtered:
                        # Ensure RAG is included if rule-based strongly detected document query
                        if "rag_agent" in rule_plan and "rag_agent" not in filtered:
                            filtered.insert(0, "rag_agent")
                        return list(dict.fromkeys(filtered))
                except Exception:
                    pass
        return rule_plan

    @classmethod
    def run_supervisor(cls, state: AgentState) -> dict:
        planned = list(state.get("planned_agents") or [])
        completed = list(state.get("completed_agents") or [])

        if not planned:
            planned = cls.plan_agents(state)
            next_agent = planned[0]
            return {
                "planned_agents": planned,
                "next_agent": next_agent,
                "trace": [
                    {
                        "agent": "supervisor_agent",
                        "action": "intent_routing",
                        "detail": f"Planned agent sequence: {', '.join(planned)}",
                    }
                ],
            }

        remaining = [agent for agent in planned if agent not in completed]
        if remaining:
            next_agent = remaining[0]
            return {
                "next_agent": next_agent,
                "trace": [
                    {
                        "agent": "supervisor_agent",
                        "action": "dispatch",
                        "detail": f"Dispatching next agent: {next_agent}",
                    }
                ],
            }

        return {
            "next_agent": "synthesize",
            "trace": [
                {
                    "agent": "supervisor_agent",
                    "action": "ready_to_synthesize",
                    "detail": f"All planned agents completed ({', '.join(completed)}).",
                }
            ],
        }

    @classmethod
    def synthesize(cls, state: AgentState) -> dict:
        outputs = state.get("agent_outputs") or {}
        completed = state.get("completed_agents") or []

        if len(completed) == 1 and completed[0] in outputs:
            combined = outputs[completed[0]]
        else:
            sections = []
            label_map = {
                "expense_agent": "Expense & Cashflow Analysis",
                "budget_agent": "Budget Planning & Utilization",
                "savings_agent": "Savings Goal Strategy",
                "rag_agent": "Document Knowledge Findings",
                "financial_advisor_agent": "Financial Guidance",
            }
            for agent_name in completed:
                if agent_name in outputs:
                    sections.append(f"### {label_map.get(agent_name, agent_name)}\n{outputs[agent_name]}")
            combined = "\n\n".join(sections)

        # Let Gemini polish multi-agent synthesis if configured
        if len(completed) > 1:
            system_prompt = (
                "You are the Supervisor Agent of FinPilot AI. Combine the specialized agent "
                "findings below into a unified, well-structured, concise, and actionable response. "
                "Preserve all exact numbers, document citations, and any educational disclaimers."
            )
            user_prompt = f"User query: {state['query']}\n\nAgent Findings:\n{combined}"
            polished = invoke_gemini(system_prompt, user_prompt, temperature=0.2)
            if polished:
                combined = polished

        return {
            "final_response": combined,
            "trace": [
                {
                    "agent": "supervisor_agent",
                    "action": "synthesize_response",
                    "detail": f"Synthesized final response from {len(completed)} agent(s).",
                }
            ],
        }
