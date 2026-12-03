"""UploadedDocument repository."""

from sqlalchemy.orm import Session
from app.models.uploaded_document import UploadedDocument
from app.repositories.base_repository import BaseRepository


class DocumentRepository(BaseRepository[UploadedDocument]):
    def __init__(self, db: Session):
        super().__init__(UploadedDocument, db)

    def list_for_user(self, user_id: int) -> list[UploadedDocument]:
        return (
            self.db.query(UploadedDocument)
            .filter(UploadedDocument.user_id == user_id)
            .order_by(UploadedDocument.created_at.desc())
            .all()
        )

    def create(self, document: UploadedDocument) -> UploadedDocument:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document
