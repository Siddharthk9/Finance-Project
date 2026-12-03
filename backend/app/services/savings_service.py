"""Savings goal planning and progress calculation service."""

from datetime import date, timedelta
import math
from sqlalchemy.orm import Session

from app.models.savings_goal import SavingsGoal
from app.repositories.savings_repository import SavingsRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.savings import SavingsContribution, SavingsCreate, SavingsOut, SavingsUpdate
from app.utils.exceptions import NotFoundError


class SavingsService:
    def __init__(self, db: Session):
        self.repo = SavingsRepository(db)
        self.tx_repo = TransactionRepository(db)

    @staticmethod
    def _enrich_goal(goal: SavingsGoal) -> SavingsOut:
        remaining = max(0.0, round(goal.target_amount - goal.current_amount, 2))
        progress_pct = (
            min(100.0, round((goal.current_amount / goal.target_amount) * 100, 1))
            if goal.target_amount > 0
            else 0.0
        )

        today = date.today()
        required_monthly = 0.0
        estimated_completion: date | None = None

        if remaining <= 0:
            required_monthly = 0.0
            estimated_completion = today
        elif goal.target_date:
            days_left = max(1, (goal.target_date - today).days)
            months_left = max(1.0, days_left / 30.44)
            required_monthly = round(remaining / months_left, 2)
            if goal.monthly_contribution > 0:
                months_needed = math.ceil(remaining / goal.monthly_contribution)
                estimated_completion = today + timedelta(days=int(months_needed * 30.44))
            else:
                estimated_completion = goal.target_date
        elif goal.monthly_contribution > 0:
            required_monthly = round(goal.monthly_contribution, 2)
            months_needed = math.ceil(remaining / goal.monthly_contribution)
            estimated_completion = today + timedelta(days=int(months_needed * 30.44))
        else:
            # Default 12-month horizon recommendation
            required_monthly = round(remaining / 12.0, 2)
            estimated_completion = today + timedelta(days=365)

        return SavingsOut(
            id=goal.id,
            user_id=goal.user_id,
            title=goal.title,
            target_amount=goal.target_amount,
            current_amount=goal.current_amount,
            target_date=goal.target_date,
            monthly_contribution=goal.monthly_contribution,
            status=goal.status,
            notes=goal.notes,
            remaining_amount=remaining,
            progress_pct=progress_pct,
            required_monthly_savings=required_monthly,
            estimated_completion_date=estimated_completion,
            created_at=goal.created_at,
        )

    def list_goals(self, user_id: int) -> list[SavingsOut]:
        goals = self.repo.list_for_user(user_id)
        return [self._enrich_goal(g) for g in goals]

    def create_goal(self, user_id: int, payload: SavingsCreate) -> SavingsOut:
        status = "completed" if payload.current_amount >= payload.target_amount else "active"
        goal = SavingsGoal(
            user_id=user_id,
            title=payload.title.strip(),
            target_amount=round(payload.target_amount, 2),
            current_amount=round(payload.current_amount, 2),
            target_date=payload.target_date,
            monthly_contribution=round(payload.monthly_contribution, 2),
            status=status,
            notes=payload.notes,
        )
        created = self.repo.create(goal)
        return self._enrich_goal(created)

    def update_goal(self, user_id: int, goal_id: int, payload: SavingsUpdate) -> SavingsOut:
        goal = self.repo.get_by_id_for_user(goal_id, user_id)
        if not goal:
            raise NotFoundError("Savings goal not found.")

        if payload.title is not None:
            goal.title = payload.title.strip()
        if payload.target_amount is not None:
            goal.target_amount = round(payload.target_amount, 2)
        if payload.current_amount is not None:
            goal.current_amount = round(payload.current_amount, 2)
        if payload.target_date is not None:
            goal.target_date = payload.target_date
        if payload.monthly_contribution is not None:
            goal.monthly_contribution = round(payload.monthly_contribution, 2)
        if payload.status is not None:
            goal.status = payload.status
        elif goal.current_amount >= goal.target_amount:
            goal.status = "completed"
        if payload.notes is not None:
            goal.notes = payload.notes

        updated = self.repo.save(goal)
        return self._enrich_goal(updated)

    def add_contribution(
        self, user_id: int, goal_id: int, payload: SavingsContribution
    ) -> SavingsOut:
        goal = self.repo.get_by_id_for_user(goal_id, user_id)
        if not goal:
            raise NotFoundError("Savings goal not found.")

        goal.current_amount = round(goal.current_amount + payload.amount, 2)
        if goal.current_amount >= goal.target_amount:
            goal.status = "completed"

        updated = self.repo.save(goal)
        self.tx_repo.record(
            user_id=user_id,
            transaction_type="savings",
            reference_id=updated.id,
            title=f"Savings: {updated.title}",
            category_name="Savings",
            amount=round(payload.amount, 2),
            tx_date=date.today(),
            notes=payload.notes,
        )
        return self._enrich_goal(updated)

    def delete_goal(self, user_id: int, goal_id: int) -> dict:
        goal = self.repo.get_by_id_for_user(goal_id, user_id)
        if not goal:
            raise NotFoundError("Savings goal not found.")
        self.repo.delete(goal)
        return {"message": "Savings goal deleted successfully."}
