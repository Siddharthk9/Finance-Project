"""Knowledge RAG Agent for user-isolated PDF document retrieval and synthesis."""

from app.agents.llm_factory import invoke_gemini
from app.agents.state import AgentState
from app.rag.vector_store import VectorStoreService


class KnowledgeRAGAgent:
    """Retrieves context strictly from the authenticated user's ChromaDB documents."""

    @staticmethod
    def run(state: AgentState) -> dict:
        user_id = state["user_id"]
        query = state["query"]

        vector_store = VectorStoreService()
        chunks = vector_store.query_user_documents(user_id=user_id, query=query, top_k=4)

        citations = [
            {
                "document_name": c["document_name"],
                "page": c.get("page"),
                "snippet": c["text"][:220] + ("..." if len(c["text"]) > 220 else ""),
            }
            for c in chunks
        ]

        if not chunks:
            answer = (
                "I searched your uploaded financial documents, but found no matching passages. "
                "Please upload a relevant PDF in **Document Management** or rephrase your question."
            )
        else:
            context_block = "\n\n".join(
                f"[{c['document_name']} - Page {c.get('page', '?')}]\n{c['text']}"
                for c in chunks
            )
            system_prompt = (
                "You are the Knowledge RAG Agent in FinPilot AI. Answer the user's question strictly "
                "using the retrieved document excerpts below. Cite document names and page numbers. "
                "If the documents do not contain the exact answer, state that clearly."
            )
            llm_text = invoke_gemini(
                system_prompt,
                f"User query: {query}\n\nRetrieved Document Excerpts:\n{context_block}",
            )
            if llm_text:
                answer = llm_text
            else:
                excerpt_lines = [
                    f"- **{c['document_name']} (Page {c.get('page', '?')}):** {c['text'][:300]}"
                    for c in chunks
                ]
                answer = "**Relevant Excerpts from Your Uploaded Documents:**\n" + "\n".join(
                    excerpt_lines
                )

        completed = list(state.get("completed_agents") or []) + ["rag_agent"]
        outputs = dict(state.get("agent_outputs") or {})
        outputs["rag_agent"] = answer

        existing_sources = list(state.get("sources") or []) + citations

        return {
            "completed_agents": completed,
            "agent_outputs": outputs,
            "rag_chunks": chunks,
            "sources": existing_sources,
            "trace": [
                {
                    "agent": "rag_agent",
                    "action": "retrieved_documents",
                    "detail": f"Retrieved {len(chunks)} user-isolated chunk(s) from ChromaDB.",
                }
            ],
        }
