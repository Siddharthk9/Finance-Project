"""Tests for PDF upload, PyMuPDF extraction, ChromaDB indexing, and user isolation."""

import fitz
from app.rag.vector_store import VectorStoreService
from tests.conftest import register_and_get_headers


def _make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_pdf_upload_validation_and_user_isolation(client):
    headers_a = register_and_get_headers(client, "rag_a@example.com", "Alice")
    headers_b = register_and_get_headers(client, "rag_b@example.com", "Bob")

    # Reject non-PDF file
    bad = client.post(
        "/api/documents/upload",
        headers=headers_a,
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert bad.status_code == 400

    # Valid PDF upload for User A
    pdf_bytes = _make_pdf_bytes(
        "FinPilot Tax Policy: Freelance deductions allow up to 50000 INR for home office equipment."
    )
    upload = client.post(
        "/api/documents/upload",
        headers=headers_a,
        files={"file": ("tax_policy.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    doc_data = upload.json()
    assert doc_data["page_count"] == 1
    assert doc_data["chunk_count"] >= 1
    doc_id = doc_data["id"]

    # User A sees document; User B does not
    assert len(client.get("/api/documents", headers=headers_a).json()) == 1
    assert len(client.get("/api/documents", headers=headers_b).json()) == 0

    # VectorStore isolation check: User B query must return 0 chunks from User A's PDF
    me_a = client.get("/api/auth/me", headers=headers_a).json()["id"]
    me_b = client.get("/api/auth/me", headers=headers_b).json()["id"]
    vs = VectorStoreService()
    assert len(vs.query_user_documents(me_a, "freelance deductions home office")) >= 1
    assert len(vs.query_user_documents(me_b, "freelance deductions home office")) == 0

    # User B cannot delete User A's document
    assert client.delete(f"/api/documents/{doc_id}", headers=headers_b).status_code == 404

    # User A deletes document and vectors are removed
    assert client.delete(f"/api/documents/{doc_id}", headers=headers_a).status_code == 200
    assert len(vs.query_user_documents(me_a, "freelance deductions home office")) == 0
