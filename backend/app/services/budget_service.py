"""Budget planning and utilization tracking service."""

from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import Category
from app.models.expense import Expense
from app.repositories.budget_repository import BudgetRepository
from app.repositories.expense_repository import ExpenseRepository
from app.schemas.budget import BudgetCreate, BudgetOut, BudgetUpdate
from app.utils.exceptions import ConflictError, NotFoundError


class BudgetService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = BudgetRepository(db)
        self.expense_repo = ExpenseRepository(db)

    def _resolve_category_id(self, category_name: str) -> int | None:
        if category_name.lower() == "overall":
            return None
        cat = (
            self.db.query(Category)
            .filter(Category.type == "expense", Category.name.ilike(category_name))
            .first()
        )
        return cat.id if cat else None

    def _enrich_budget(self, budget: Budget, expenses: list[Expense]) -> BudgetOut:
        month_expenses = [e for e in expenses if e.date.strftime("%Y-%m") == budget.month]
        if budget.category_name.lower() == "overall":
            spent = sum(e.amount for e in month_expenses)
        else:
            spent = sum(
                e.amount
                for e in month_expenses
                if e.category_name.lower() == budget.category_name.lower()
            )
        remaining = round(budget.amount_limit - spent, 2)
        utilization_pct = round((spent / budget.amount_limit) * 100, 1) if budget.amount_limit > 0 else 0.0

        if spent > budget.amount_limit:
            status = "exceeded"
        elif budget.amount_limit > 0 and (spent / budget.amount_limit) >= budget.alert_threshold:
            status = "warning"
        else:
            status = "healthy"

        return BudgetOut(
            id=budget.id,
            user_id=budget.user_id,
            category_id=budget.category_id,
            category_name=budget.category_name,
            month=budget.month,
            amount_limit=budget.amount_limit,
            alert_threshold=budget.alert_threshold,
            spent=round(spent, 2),
            remaining=remaining,
            utilization_pct=utilization_pct,
            status=status,
            created_at=budget.created_at,
        )

    def list_budgets(self, user_id: int, month: str | None = None) -> list[BudgetOut]:
        budgets = self.repo.list_for_user(user_id, month=month)
        expenses = self.expense_repo.list_for_user(user_id)
        return [self._enrich_budget(b, expenses) for b in budgets]

    def create_budget(self, user_id: int, payload: BudgetCreate) -> BudgetOut:
        cat_clean = payload.category_name.strip()
        existing = self.repo.get_by_category_and_month(user_id, cat_clean, payload.month)
        if existing:
            raise ConflictError(
                f"A budget for '{cat_clean}' in {payload.month} already exists."
            )

        budget = Budget(
            user_id=user_id,
            category_id=self._resolve_category_id(cat_clean),
            category_name=cat_clean,
            month=payload.month,
            amount_limit=round(payload.amount_limit, 2),
            alert_threshold=payload.alert_threshold,
        )
        created = self.repo.create(budget)
        expenses = self.expense_repo.list_for_user(user_id)
        return self._enrich_budget(created, expenses)

    def update_budget(self, user_id: int, budget_id: int, payload: BudgetUpdate) -> BudgetOut:
        budget = self.repo.get_by_id_for_user(budget_id, user_id)
        if not budget:
            raise NotFoundError("Budget not found.")

        if payload.category_name is not None:
            budget.category_name = payload.category_name.strip()
            budget.category_id = self._resolve_category_id(budget.category_name)
        if payload.month is not None:
            budget.month = payload.month
        if payload.amount_limit is not None:
            budget.amount_limit = round(payload.amount_limit, 2)
        if payload.alert_threshold is not None:
            budget.alert_threshold = payload.alert_threshold

        updated = self.repo.save(budget)
        expenses = self.expense_repo.list_for_user(user_id)
        return self._enrich_budget(updated, expenses)

    def delete_budget(self, user_id: int, budget_id: int) -> dict:
        budget = self.repo.get_by_id_for_user(budget_id, user_id)
        if not budget:
            raise NotFoundError("Budget not found.")
        self.repo.delete(budget)
        return {"message": "Budget deleted successfully."}
