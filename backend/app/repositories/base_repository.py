"""Base repository providing common SQLAlchemy operations."""

from typing import Generic, TypeVar
from sqlalchemy.orm import Session

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Generic CRUD repository scoped by SQLAlchemy session."""

    def __init__(self, model: type[ModelT], db: Session):
        self.model = model
        self.db = db

    def get_by_id_for_user(self, record_id: int, user_id: int) -> ModelT | None:
        return (
            self.db.query(self.model)
            .filter(self.model.id == record_id, self.model.user_id == user_id)
            .first()
        )

    def delete(self, instance: ModelT) -> None:
        self.db.delete(instance)
        self.db.commit()
