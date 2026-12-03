"""Financial Advisor Agent for financial education and RAG-assisted guidance."""

from app.agents.llm_factory import invoke_gemini
from app.agents.state import AgentState
from app.rag.vector_store import VectorStoreService

DISCLAIMER = (
    "\n\n*Disclaimer: This information is for general financial education only and should not "
    "be treated as guaranteed or licensed personalized financial advice.*"
)


class FinancialAdvisorAgent:
    """Explains financial concepts and budgeting/savings strategies without giving guaranteed advice."""

    @staticmethod
    def run(state: AgentState) -> dict:
        query = state["query"]
        rag_chunks = list(state.get("rag_chunks") or [])
        sources = list(state.get("sources") or [])
        doc_count = state.get("financial_context", {}).get("document_count", 0)

        # Pull RAG context if user has documents and RAG hasn't already populated chunks
        if not rag_chunks and doc_count > 0:
            vector_store = VectorStoreService()
            rag_chunks = vector_store.query_user_documents(
                user_id=state["user_id"], query=query, top_k=3
            )
            for c in rag_chunks:
                sources.append(
                    {
                        "document_name": c["document_name"],
                        "page": c.get("page"),
                        "snippet": c["text"][:220] + ("..." if len(c["text"]) > 220 else ""),
                    }
                )

        rag_context = ""
        if rag_chunks:
            rag_context = "\n\nDocument Context:\n" + "\n".join(
                f"[{c['document_name']} p.{c.get('page', '?')}]: {c['text']}"
                for c in rag_chunks
            )

        system_prompt = (
            "You are the Financial Advisor Agent in FinPilot AI. Provide clear, educational "
            "explanations of personal finance concepts, budgeting frameworks (e.g., 50/30/20), "
            "emergency funds, and savings habits. Never present your guidance as guaranteed "
            "financial or investment advice."
        )
        llm_text = invoke_gemini(
            system_prompt,
            f"User query: {query}{rag_context}",
            temperature=0.3,
        )

        if not llm_text:
            q = query.lower()
            if "50/30/20" in q or "budget" in q:
                llm_text = (
                    "**Budgeting Guidance (50/30/20 Framework):**\n"
                    "- **50% Needs:** Essential expenses such as rent, groceries, utilities, and healthcare.\n"
                    "- **30% Wants:** Discretionary spending like dining out, entertainment, and shopping.\n"
                    "- **20% Savings & Debt Repayment:** Emergency funds, goal savings, and long-term investments."
                )
            elif "emergency" in q or "saving" in q:
                llm_text = (
                    "**Savings & Emergency Fund Principles:**\n"
                    "- Aim to build an emergency reserve covering **3 to 6 months of essential living expenses**.\n"
                    "- Automate transfers right after payday ('pay yourself first') before discretionary spending.\n"
                    "- Separate short-term goal funds (e.g., gadgets, travel) from your core emergency reserve."
                )
            elif "compound" in q or "invest" in q:
                llm_text = (
                    "**Financial Concept — Compound Growth:**\n"
                    "- Compounding earns returns not only on your principal deposit, but also on accumulated prior returns.\n"
                    "- Starting early with consistent monthly contributions typically outweighs timing short-term market swings."
                )
            else:
                llm_text = (
                    "**General Money Management Guidance:**\n"
                    "- Track every inflow and outflow consistently to uncover recurring leaks.\n"
                    "- Set category-wise monthly caps with an 80% early-warning threshold.\n"
                    "- Allocate monthly surplus toward high-priority savings goals and an emergency cushion."
                )
            if rag_chunks:
                llm_text += f"\n\n**Referenced Document Context:** {rag_chunks[0]['document_name']} (Page {rag_chunks[0].get('page', '?')})."

        if "disclaimer" not in llm_text.lower():
            llm_text = llm_text.rstrip() + DISCLAIMER

        completed = list(state.get("completed_agents") or []) + ["financial_advisor_agent"]
        outputs = dict(state.get("agent_outputs") or {})
        outputs["financial_advisor_agent"] = llm_text

        return {
            "completed_agents": completed,
            "agent_outputs": outputs,
            "rag_chunks": rag_chunks,
            "sources": sources,
            "trace": [
                {
                    "agent": "financial_advisor_agent",
                    "action": "provided_educational_guidance",
                    "detail": "Generated educational financial guidance with disclaimer.",
                }
            ],
        }
