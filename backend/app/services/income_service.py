"""Income management service."""

from collections import defaultdict
from datetime import date
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.income import Income
from app.repositories.income_repository import IncomeRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.income import IncomeCreate, IncomeSummary, IncomeUpdate
from app.utils.exceptions import NotFoundError


class IncomeService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = IncomeRepository(db)
        self.tx_repo = TransactionRepository(db)

    def _resolve_category_id(self, source: str) -> int | None:
        cat = (
            self.db.query(Category)
            .filter(Category.type == "income", Category.name.ilike(source))
            .first()
        )
        return cat.id if cat else None

    def list_income(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        source: str | None = None,
    ) -> list[Income]:
        return self.repo.list_for_user(
            user_id=user_id, start_date=start_date, end_date=end_date, source=source
        )

    def create_income(self, user_id: int, payload: IncomeCreate) -> Income:
        source_clean = payload.source.strip()
        income = Income(
            user_id=user_id,
            category_id=self._resolve_category_id(source_clean),
            source=source_clean,
            amount=round(payload.amount, 2),
            description=payload.description,
            date=payload.date,
            is_recurring=payload.is_recurring,
        )
        created = self.repo.create(income)
        self.tx_repo.record(
            user_id=user_id,
            transaction_type="income",
            reference_id=created.id,
            title=f"{created.source} Income",
            category_name=created.source,
            amount=created.amount,
            tx_date=created.date,
            notes=created.description,
        )
        return created

    def update_income(self, user_id: int, income_id: int, payload: IncomeUpdate) -> Income:
        income = self.repo.get_by_id_for_user(income_id, user_id)
        if not income:
            raise NotFoundError("Income record not found.")

        if payload.source is not None:
            income.source = payload.source.strip()
            income.category_id = self._resolve_category_id(income.source)
        if payload.amount is not None:
            income.amount = round(payload.amount, 2)
        if payload.description is not None:
            income.description = payload.description
        if payload.date is not None:
            income.date = payload.date
        if payload.is_recurring is not None:
            income.is_recurring = payload.is_recurring

        updated = self.repo.save(income)
        self.tx_repo.sync_update(
            user_id=user_id,
            transaction_type="income",
            reference_id=updated.id,
            title=f"{updated.source} Income",
            category_name=updated.source,
            amount=updated.amount,
            tx_date=updated.date,
            notes=updated.description,
        )
        return updated

    def delete_income(self, user_id: int, income_id: int) -> dict:
        income = self.repo.get_by_id_for_user(income_id, user_id)
        if not income:
            raise NotFoundError("Income record not found.")
        self.tx_repo.delete_by_reference(user_id, "income", income_id)
        self.repo.delete(income)
        return {"message": "Income deleted successfully."}

    def get_summary(self, user_id: int) -> IncomeSummary:
        records = self.repo.list_for_user(user_id)
        monthly_map: dict[str, float] = defaultdict(float)
        source_map: dict[str, float] = defaultdict(float)
        total = 0.0

        for item in records:
            total += item.amount
            monthly_map[item.date.strftime("%Y-%m")] += item.amount
            source_map[item.source] += item.amount

        monthly_totals = [
            {"month": k, "total": round(v, 2)} for k, v in sorted(monthly_map.items())
        ]
        by_source = [
            {"source": k, "total": round(v, 2)}
            for k, v in sorted(source_map.items(), key=lambda x: x[1], reverse=True)
        ]
        return IncomeSummary(
            total_income=round(total, 2),
            monthly_totals=monthly_totals,
            by_source=by_source,
            count=len(records),
        )
