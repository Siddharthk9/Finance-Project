"""Budget repository."""

from sqlalchemy.orm import Session
from app.models.budget import Budget
from app.repositories.base_repository import BaseRepository


class BudgetRepository(BaseRepository[Budget]):
    def __init__(self, db: Session):
        super().__init__(Budget, db)

    def list_for_user(self, user_id: int, month: str | None = None) -> list[Budget]:
        query = self.db.query(Budget).filter(Budget.user_id == user_id)
        if month:
            query = query.filter(Budget.month == month)
        return query.order_by(Budget.month.desc(), Budget.category_name.asc()).all()

    def get_by_category_and_month(
        self, user_id: int, category_name: str, month: str
    ) -> Budget | None:
        return (
            self.db.query(Budget)
            .filter(
                Budget.user_id == user_id,
                Budget.category_name == category_name,
                Budget.month == month,
            )
            .first()
        )

    def create(self, budget: Budget) -> Budget:
        self.db.add(budget)
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def save(self, budget: Budget) -> Budget:
        self.db.commit()
        self.db.refresh(budget)
        return budget
