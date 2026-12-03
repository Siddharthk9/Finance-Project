"""Pydantic schemas for dashboard summary and analytics."""

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_income: float
    total_expenses: float
    available_balance: float
    total_savings: float
    current_month_income: float
    current_month_expenses: float
    budget_utilization_pct: float
    total_budget_limit: float
    savings_progress_pct: float
    total_savings_target: float
    anomaly_count: int
    recent_transactions: list[dict]
    budget_alerts: list[dict]


class DashboardAnalytics(BaseModel):
    income_vs_expense: list[dict]
    expense_by_category: list[dict]
    income_by_source: list[dict]
    budget_comparison: list[dict]
    savings_goals_progress: list[dict]
    expense_prediction: dict
    anomaly_detection: dict
