"""Pydantic schemas for expense tracking."""

from datetime import date as DateType, datetime
from pydantic import BaseModel, ConfigDict, Field


class ExpenseCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    category_name: str = Field(..., min_length=1, max_length=80)
    amount: float = Field(..., gt=0)
    description: str | None = Field(default=None, max_length=500)
    date: DateType
    payment_method: str = Field(default="UPI", max_length=50)


class ExpenseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    category_name: str | None = Field(default=None, min_length=1, max_length=80)
    amount: float | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=500)
    date: DateType | None = None
    payment_method: str | None = Field(default=None, max_length=50)


class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category_id: int | None
    title: str
    category_name: str
    amount: float
    description: str | None
    date: DateType
    payment_method: str
    is_anomaly: bool
    anomaly_score: float
    created_at: datetime


class ExpenseSummary(BaseModel):
    total_expenses: float
    daily_total: float
    weekly_total: float
    monthly_total: float
    by_category: list[dict]
    monthly_totals: list[dict]
    count: int
