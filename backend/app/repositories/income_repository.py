"""Income repository."""

from datetime import date
from sqlalchemy.orm import Session
from app.models.income import Income
from app.repositories.base_repository import BaseRepository


class IncomeRepository(BaseRepository[Income]):
    def __init__(self, db: Session):
        super().__init__(Income, db)

    def list_for_user(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        source: str | None = None,
    ) -> list[Income]:
        query = self.db.query(Income).filter(Income.user_id == user_id)
        if start_date:
            query = query.filter(Income.date >= start_date)
        if end_date:
            query = query.filter(Income.date <= end_date)
        if source:
            query = query.filter(Income.source.ilike(f"%{source}%"))
        return query.order_by(Income.date.desc(), Income.id.desc()).all()

    def create(self, income: Income) -> Income:
        self.db.add(income)
        self.db.commit()
        self.db.refresh(income)
        return income

    def save(self, income: Income) -> Income:
        self.db.commit()
        self.db.refresh(income)
        return income
