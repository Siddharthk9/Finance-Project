"""Dashboard summary, analytics, and ML insights service."""

from collections import defaultdict
from datetime import date
from sqlalchemy.orm import Session

from app.ml.anomaly_detection import ExpenseAnomalyDetector
from app.ml.expense_prediction import ExpensePredictor
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.income_repository import IncomeRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.dashboard import DashboardAnalytics, DashboardSummary
from app.services.budget_service import BudgetService
from app.services.savings_service import SavingsService


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.income_repo = IncomeRepository(db)
        self.expense_repo = ExpenseRepository(db)
        self.tx_repo = TransactionRepository(db)
        self.budget_service = BudgetService(db)
        self.savings_service = SavingsService(db)
        self.predictor = ExpensePredictor()
        self.detector = ExpenseAnomalyDetector()

    def get_summary(self, user_id: int) -> DashboardSummary:
        incomes = self.income_repo.list_for_user(user_id)
        expenses = self.expense_repo.list_for_user(user_id)
        current_month = date.today().strftime("%Y-%m")
        budgets = self.budget_service.list_budgets(user_id, month=current_month)
        if not budgets:
            budgets = self.budget_service.list_budgets(user_id)
        goals = self.savings_service.list_goals(user_id)
        recent_txs = self.tx_repo.list_recent(user_id, limit=8)

        total_income = sum(i.amount for i in incomes)
        total_expenses = sum(e.amount for e in expenses)
        available_balance = total_income - total_expenses
        total_savings = sum(g.current_amount for g in goals)
        total_savings_target = sum(g.target_amount for g in goals)

        current_month_income = sum(
            i.amount for i in incomes if i.date.strftime("%Y-%m") == current_month
        )
        current_month_expenses = sum(
            e.amount for e in expenses if e.date.strftime("%Y-%m") == current_month
        )

        # Prefer Overall budget if set; otherwise sum category budgets
        overall = next((b for b in budgets if b.category_name.lower() == "overall"), None)
        if overall:
            total_budget_limit = overall.amount_limit
            budget_utilization_pct = overall.utilization_pct
        else:
            total_budget_limit = sum(b.amount_limit for b in budgets)
            total_spent_in_budgets = sum(b.spent for b in budgets)
            budget_utilization_pct = (
                round((total_spent_in_budgets / total_budget_limit) * 100, 1)
                if total_budget_limit > 0
                else 0.0
            )

        savings_progress_pct = (
            min(100.0, round((total_savings / total_savings_target) * 100, 1))
            if total_savings_target > 0
            else 0.0
        )

        budget_alerts = [
            {
                "id": b.id,
                "category_name": b.category_name,
                "month": b.month,
                "utilization_pct": b.utilization_pct,
                "status": b.status,
                "spent": b.spent,
                "amount_limit": b.amount_limit,
            }
            for b in budgets
            if b.status in {"warning", "exceeded"}
        ]

        anomaly_count = sum(1 for e in expenses if e.is_anomaly)

        return DashboardSummary(
            total_income=round(total_income, 2),
            total_expenses=round(total_expenses, 2),
            available_balance=round(available_balance, 2),
            total_savings=round(total_savings, 2),
            current_month_income=round(current_month_income, 2),
            current_month_expenses=round(current_month_expenses, 2),
            budget_utilization_pct=budget_utilization_pct,
            total_budget_limit=round(total_budget_limit, 2),
            savings_progress_pct=savings_progress_pct,
            total_savings_target=round(total_savings_target, 2),
            anomaly_count=anomaly_count,
            recent_transactions=[
                {
                    "id": tx.id,
                    "type": tx.transaction_type,
                    "title": tx.title,
                    "category_name": tx.category_name,
                    "amount": tx.amount,
                    "date": tx.date.isoformat(),
                    "notes": tx.notes,
                }
                for tx in recent_txs
            ],
            budget_alerts=budget_alerts,
        )

    def get_analytics(self, user_id: int) -> DashboardAnalytics:
        incomes = self.income_repo.list_for_user(user_id)
        expenses = self.expense_repo.list_for_user(user_id)
        current_month = date.today().strftime("%Y-%m")
        budgets = self.budget_service.list_budgets(user_id, month=current_month)
        if not budgets:
            budgets = self.budget_service.list_budgets(user_id)
        goals = self.savings_service.list_goals(user_id)

        monthly_income: dict[str, float] = defaultdict(float)
        monthly_expense: dict[str, float] = defaultdict(float)
        cat_expense: dict[str, float] = defaultdict(float)
        source_income: dict[str, float] = defaultdict(float)

        for i in incomes:
            monthly_income[i.date.strftime("%Y-%m")] += i.amount
            source_income[i.source] += i.amount

        expense_dicts = []
        for e in expenses:
            monthly_expense[e.date.strftime("%Y-%m")] += e.amount
            cat_expense[e.category_name] += e.amount
            expense_dicts.append(
                {
                    "id": e.id,
                    "title": e.title,
                    "category_name": e.category_name,
                    "amount": e.amount,
                    "date": e.date.isoformat(),
                }
            )

        all_months = sorted(set(monthly_income.keys()) | set(monthly_expense.keys()))
        income_vs_expense = [
            {
                "month": m,
                "income": round(monthly_income[m], 2),
                "expense": round(monthly_expense[m], 2),
                "net": round(monthly_income[m] - monthly_expense[m], 2),
            }
            for m in all_months
        ]

        expense_by_category = [
            {"name": k, "value": round(v, 2)}
            for k, v in sorted(cat_expense.items(), key=lambda x: x[1], reverse=True)
        ]

        income_by_source = [
            {"name": k, "value": round(v, 2)}
            for k, v in sorted(source_income.items(), key=lambda x: x[1], reverse=True)
        ]

        budget_comparison = [
            {
                "category": b.category_name,
                "limit": b.amount_limit,
                "spent": b.spent,
                "utilization_pct": b.utilization_pct,
                "status": b.status,
            }
            for b in budgets
        ]

        savings_goals_progress = [
            {
                "id": g.id,
                "title": g.title,
                "current_amount": g.current_amount,
                "target_amount": g.target_amount,
                "progress_pct": g.progress_pct,
                "remaining_amount": g.remaining_amount,
            }
            for g in goals
        ]

        prediction = self.predictor.predict(expense_dicts, horizon_months=3)
        anomalies = self.detector.detect(expense_dicts)

        return DashboardAnalytics(
            income_vs_expense=income_vs_expense,
            expense_by_category=expense_by_category,
            income_by_source=income_by_source,
            budget_comparison=budget_comparison,
            savings_goals_progress=savings_goals_progress,
            expense_prediction=prediction,
            anomaly_detection=anomalies,
        )
