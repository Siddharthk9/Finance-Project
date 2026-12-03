"""Expense tracking service with ML anomaly scoring."""

from collections import defaultdict
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.ml.anomaly_detection import ExpenseAnomalyDetector
from app.models.category import Category
from app.models.expense import Expense
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.expense import ExpenseCreate, ExpenseSummary, ExpenseUpdate
from app.utils.exceptions import NotFoundError


class ExpenseService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ExpenseRepository(db)
        self.tx_repo = TransactionRepository(db)
        self.detector = ExpenseAnomalyDetector()

    def _resolve_category_id(self, category_name: str) -> int | None:
        cat = (
            self.db.query(Category)
            .filter(Category.type == "expense", Category.name.ilike(category_name))
            .first()
        )
        return cat.id if cat else None

    def list_expenses(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_name: str | None = None,
        search: str | None = None,
    ) -> list[Expense]:
        return self.repo.list_for_user(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            category_name=category_name,
            search=search,
        )

    def create_expense(self, user_id: int, payload: ExpenseCreate) -> Expense:
        cat_clean = payload.category_name.strip()
        history = [
            {
                "id": e.id,
                "title": e.title,
                "category_name": e.category_name,
                "amount": e.amount,
                "date": e.date,
            }
            for e in self.repo.list_for_user(user_id)
        ]
        is_anomaly, score = self.detector.score_single_expense(
            payload.amount, cat_clean, history
        )

        expense = Expense(
            user_id=user_id,
            category_id=self._resolve_category_id(cat_clean),
            title=payload.title.strip(),
            category_name=cat_clean,
            amount=round(payload.amount, 2),
            description=payload.description,
            date=payload.date,
            payment_method=payload.payment_method.strip(),
            is_anomaly=is_anomaly,
            anomaly_score=score,
        )
        created = self.repo.create(expense)
        self.tx_repo.record(
            user_id=user_id,
            transaction_type="expense",
            reference_id=created.id,
            title=created.title,
            category_name=created.category_name,
            amount=created.amount,
            tx_date=created.date,
            notes=created.description,
        )
        return created

    def update_expense(self, user_id: int, expense_id: int, payload: ExpenseUpdate) -> Expense:
        expense = self.repo.get_by_id_for_user(expense_id, user_id)
        if not expense:
            raise NotFoundError("Expense record not found.")

        if payload.title is not None:
            expense.title = payload.title.strip()
        if payload.category_name is not None:
            expense.category_name = payload.category_name.strip()
            expense.category_id = self._resolve_category_id(expense.category_name)
        if payload.amount is not None:
            expense.amount = round(payload.amount, 2)
        if payload.description is not None:
            expense.description = payload.description
        if payload.date is not None:
            expense.date = payload.date
        if payload.payment_method is not None:
            expense.payment_method = payload.payment_method.strip()

        history = [
            {
                "id": e.id,
                "title": e.title,
                "category_name": e.category_name,
                "amount": e.amount,
                "date": e.date,
            }
            for e in self.repo.list_for_user(user_id)
            if e.id != expense.id
        ]
        is_anomaly, score = self.detector.score_single_expense(
            expense.amount, expense.category_name, history
        )
        expense.is_anomaly = is_anomaly
        expense.anomaly_score = score

        updated = self.repo.save(expense)
        self.tx_repo.sync_update(
            user_id=user_id,
            transaction_type="expense",
            reference_id=updated.id,
            title=updated.title,
            category_name=updated.category_name,
            amount=updated.amount,
            tx_date=updated.date,
            notes=updated.description,
        )
        return updated

    def delete_expense(self, user_id: int, expense_id: int) -> dict:
        expense = self.repo.get_by_id_for_user(expense_id, user_id)
        if not expense:
            raise NotFoundError("Expense record not found.")
        self.tx_repo.delete_by_reference(user_id, "expense", expense_id)
        self.repo.delete(expense)
        return {"message": "Expense deleted successfully."}

    def get_summary(self, user_id: int) -> ExpenseSummary:
        records = self.repo.list_for_user(user_id)
        today = date.today()
        week_start = today - timedelta(days=6)
        current_month = today.strftime("%Y-%m")

        total = 0.0
        daily_total = 0.0
        weekly_total = 0.0
        monthly_total = 0.0
        cat_map: dict[str, float] = defaultdict(float)
        month_map: dict[str, float] = defaultdict(float)

        for item in records:
            total += item.amount
            cat_map[item.category_name] += item.amount
            m_key = item.date.strftime("%Y-%m")
            month_map[m_key] += item.amount

            if item.date == today:
                daily_total += item.amount
            if week_start <= item.date <= today:
                weekly_total += item.amount
            if m_key == current_month:
                monthly_total += item.amount

        by_category = [
            {"category": k, "total": round(v, 2)}
            for k, v in sorted(cat_map.items(), key=lambda x: x[1], reverse=True)
        ]
        monthly_totals = [
            {"month": k, "total": round(v, 2)} for k, v in sorted(month_map.items())
        ]
        return ExpenseSummary(
            total_expenses=round(total, 2),
            daily_total=round(daily_total, 2),
            weekly_total=round(weekly_total, 2),
            monthly_total=round(monthly_total, 2),
            by_category=by_category,
            monthly_totals=monthly_totals,
            count=len(records),
        )
