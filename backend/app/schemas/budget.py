"""Pydantic schemas for monthly budget management."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class BudgetCreate(BaseModel):
    category_name: str = Field(..., min_length=1, max_length=80)
    month: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    amount_limit: float = Field(..., gt=0)
    alert_threshold: float = Field(default=0.8, ge=0.1, le=1.0)


class BudgetUpdate(BaseModel):
    category_name: str | None = Field(default=None, min_length=1, max_length=80)
    month: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    amount_limit: float | None = Field(default=None, gt=0)
    alert_threshold: float | None = Field(default=None, ge=0.1, le=1.0)


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category_id: int | None
    category_name: str
    month: str
    amount_limit: float
    alert_threshold: float
    spent: float = 0.0
    remaining: float = 0.0
    utilization_pct: float = 0.0
    status: str = "healthy"
    created_at: datetime
