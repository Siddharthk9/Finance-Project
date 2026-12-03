"""SavingsGoal repository."""

from sqlalchemy.orm import Session
from app.models.savings_goal import SavingsGoal
from app.repositories.base_repository import BaseRepository


class SavingsRepository(BaseRepository[SavingsGoal]):
    def __init__(self, db: Session):
        super().__init__(SavingsGoal, db)

    def list_for_user(self, user_id: int) -> list[SavingsGoal]:
        return (
            self.db.query(SavingsGoal)
            .filter(SavingsGoal.user_id == user_id)
            .order_by(SavingsGoal.created_at.desc())
            .all()
        )

    def create(self, goal: SavingsGoal) -> SavingsGoal:
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def save(self, goal: SavingsGoal) -> SavingsGoal:
        self.db.commit()
        self.db.refresh(goal)
        return goal
