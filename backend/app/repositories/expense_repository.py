"""Expense repository."""

from datetime import date
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.expense import Expense
from app.repositories.base_repository import BaseRepository


class ExpenseRepository(BaseRepository[Expense]):
    def __init__(self, db: Session):
        super().__init__(Expense, db)

    def list_for_user(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_name: str | None = None,
        search: str | None = None,
    ) -> list[Expense]:
        query = self.db.query(Expense).filter(Expense.user_id == user_id)
        if start_date:
            query = query.filter(Expense.date >= start_date)
        if end_date:
            query = query.filter(Expense.date <= end_date)
        if category_name:
            query = query.filter(Expense.category_name.ilike(category_name))
        if search:
            term = f"%{search}%"
            query = query.filter(
                or_(
                    Expense.title.ilike(term),
                    Expense.description.ilike(term),
                    Expense.category_name.ilike(term),
                )
            )
        return query.order_by(Expense.date.desc(), Expense.id.desc()).all()

    def create(self, expense: Expense) -> Expense:
        self.db.add(expense)
        self.db.commit()
        self.db.refresh(expense)
        return expense

    def save(self, expense: Expense) -> Expense:
        self.db.commit()
        self.db.refresh(expense)
        return expense
