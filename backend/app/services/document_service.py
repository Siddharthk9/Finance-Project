"""Document upload, validation, PDF extraction, and ChromaDB indexing service."""

from pathlib import Path
import re
import uuid
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.models.uploaded_document import UploadedDocument
from app.rag.document_loader import PDFDocumentLoader
from app.rag.text_splitter import DocumentTextSplitter
from app.rag.vector_store import VectorStoreService
from app.repositories.document_repository import DocumentRepository
from app.utils.exceptions import BadRequestError, NotFoundError


class DocumentService:
    def __init__(self, db: Session, vector_store: VectorStoreService | None = None):
        self.db = db
        self.repo = DocumentRepository(db)
        self.settings = get_settings()
        self.vector_store = vector_store or VectorStoreService()
        self.splitter = DocumentTextSplitter()

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        base = Path(filename or "document.pdf").name
        clean = re.sub(r"[^A-Za-z0-9._-]", "_", base)
        if not clean.lower().endswith(".pdf"):
            clean += ".pdf"
        return clean

    async def upload_pdf(self, user_id: int, file: UploadFile) -> UploadedDocument:
        original_name = file.filename or "document.pdf"
        if not original_name.lower().endswith(".pdf"):
            raise BadRequestError("Only PDF files (.pdf) are allowed.")

        content = await file.read()
        PDFDocumentLoader.validate_pdf_bytes(content, max_size_mb=self.settings.MAX_UPLOAD_SIZE_MB)

        user_dir = Path(self.settings.UPLOAD_DIR) / f"user_{user_id}"
        user_dir.mkdir(parents=True, exist_ok=True)

        sanitized = self._sanitize_filename(original_name)
        stored_name = f"{uuid.uuid4().hex}_{sanitized}"
        file_path = user_dir / stored_name
        file_path.write_bytes(content)

        try:
            page_count, pages = PDFDocumentLoader.extract_pages(file_path)
            if not pages:
                raise BadRequestError(
                    "No extractable text was found in this PDF. Please upload a text-based PDF."
                )

            doc_record = UploadedDocument(
                user_id=user_id,
                filename=stored_name,
                original_filename=original_name,
                file_path=str(file_path),
                file_size=len(content),
                mime_type="application/pdf",
                page_count=page_count,
                chunk_count=0,
                collection_id=VectorStoreService.COLLECTION_NAME,
                status="processing",
            )
            created = self.repo.create(doc_record)

            chunks = self.splitter.split_pages(
                pages=pages,
                user_id=user_id,
                document_id=created.id,
                document_name=original_name,
            )
            chunk_count = self.vector_store.add_chunks(chunks)

            created.chunk_count = chunk_count
            created.status = "indexed"
            self.db.commit()
            self.db.refresh(created)
            return created
        except Exception:
            if file_path.exists():
                file_path.unlink(missing_ok=True)
            raise

    def list_documents(self, user_id: int) -> list[UploadedDocument]:
        return self.repo.list_for_user(user_id)

    def delete_document(self, user_id: int, document_id: int) -> dict:
        doc = self.repo.get_by_id_for_user(document_id, user_id)
        if not doc:
            raise NotFoundError("Document not found.")

        self.vector_store.delete_document_chunks(user_id=user_id, document_id=doc.id)
        path = Path(doc.file_path)
        if path.exists():
            path.unlink(missing_ok=True)
        self.repo.delete(doc)
        return {"message": "Document deleted successfully."}
