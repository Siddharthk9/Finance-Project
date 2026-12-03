"""Tests for the LangGraph multi-agent orchestration workflow."""

from datetime import date
import fitz
from tests.conftest import register_and_get_headers


def _make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_langgraph_multi_agent_routing_collaboration_and_rag(client):
    headers = register_and_get_headers(client, "agents@example.com", "Agent Tester")
    today = date.today().isoformat()
    month_str = date.today().strftime("%Y-%m")

    # Seed financial data
    client.post(
        "/api/income",
        headers=headers,
        json={"source": "Salary", "amount": 80000, "date": today},
    )
    client.post(
        "/api/expenses",
        headers=headers,
        json={"title": "Dining", "category_name": "Food", "amount": 12000, "date": today},
    )
    client.post(
        "/api/budgets",
        headers=headers,
        json={"category_name": "Food", "month": month_str, "amount_limit": 8000},
    )
    client.post(
        "/api/savings",
        headers=headers,
        json={"title": "Emergency Fund", "target_amount": 100000, "current_amount": 25000},
    )

    # Upload a PDF for RAG testing
    pdf_bytes = _make_pdf_bytes(
        "Bank Account Terms: Minimum quarterly average balance is 10000 INR with zero ATM fees."
    )
    client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("bank_terms.pdf", pdf_bytes, "application/pdf")},
    )

    # 1. Compound multi-agent query (Expense + Budget + Savings)
    multi = client.post(
        "/api/ai/chat",
        headers=headers,
        json={
            "message": "Analyze my expenses, check any budget overruns, and tell me how to reach my emergency fund savings goal.",
            "session_id": "s1",
        },
    )
    assert multi.status_code == 200, multi.text
    m_data = multi.json()
    assert "expense_agent" in m_data["active_agents"]
    assert "budget_agent" in m_data["active_agents"]
    assert "savings_agent" in m_data["active_agents"]
    assert len(m_data["agent_trace"]) >= 4
    assert "Food" in m_data["reply"]

    # 2. RAG query grounded in uploaded PDF
    rag_res = client.post(
        "/api/ai/chat",
        headers=headers,
        json={
            "message": "According to my uploaded bank PDF document, what is the minimum quarterly average balance?",
            "session_id": "s1",
        },
    )
    assert rag_res.status_code == 200
    r_data = rag_res.json()
    assert "rag_agent" in r_data["active_agents"]
    assert len(r_data["sources"]) >= 1
    assert r_data["sources"][0]["document_name"] == "bank_terms.pdf"

    # 3. Educational advisor query must include disclaimer
    adv_res = client.post(
        "/api/ai/chat",
        headers=headers,
        json={"message": "Explain the 50/30/20 budgeting rule", "session_id": "s1"},
    )
    assert adv_res.status_code == 200
    assert "financial_advisor_agent" in adv_res.json()["active_agents"]
    assert "disclaimer" in adv_res.json()["reply"].lower()

    # 4. Conversation history persisted
    hist = client.get("/api/ai/history?session_id=s1", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 6  # 3 user + 3 assistant messages
