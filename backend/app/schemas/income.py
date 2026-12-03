"""Pydantic schemas for income tracking."""

from datetime import date as DateType, datetime
from pydantic import BaseModel, ConfigDict, Field


class IncomeCreate(BaseModel):
    source: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    description: str | None = Field(default=None, max_length=500)
    date: DateType
    is_recurring: bool = False


class IncomeUpdate(BaseModel):
    source: str | None = Field(default=None, min_length=1, max_length=100)
    amount: float | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=500)
    date: DateType | None = None
    is_recurring: bool | None = None


class IncomeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category_id: int | None
    source: str
    amount: float
    description: str | None
    date: DateType
    is_recurring: bool
    created_at: datetime


class IncomeSummary(BaseModel):
    total_income: float
    monthly_totals: list[dict]
    by_source: list[dict]
    count: int
