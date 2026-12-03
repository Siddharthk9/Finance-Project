"""Pydantic schemas for uploaded PDF documents."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class UploadedDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    page_count: int
    chunk_count: int
    status: str
    created_at: datetime
