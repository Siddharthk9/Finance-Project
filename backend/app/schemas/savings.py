"""Pydantic schemas for savings goals management."""

from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field


class SavingsCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    target_amount: float = Field(..., gt=0)
    current_amount: float = Field(default=0.0, ge=0)
    target_date: date | None = None
    monthly_contribution: float = Field(default=0.0, ge=0)
    notes: str | None = Field(default=None, max_length=500)


class SavingsUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    target_amount: float | None = Field(default=None, gt=0)
    current_amount: float | None = Field(default=None, ge=0)
    target_date: date | None = None
    monthly_contribution: float | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, pattern="^(active|completed|paused)$")
    notes: str | None = Field(default=None, max_length=500)


class SavingsContribution(BaseModel):
    amount: float = Field(..., gt=0)
    notes: str | None = Field(default=None, max_length=250)


class SavingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    target_amount: float
    current_amount: float
    target_date: date | None
    monthly_contribution: float
    status: str
    notes: str | None
    remaining_amount: float = 0.0
    progress_pct: float = 0.0
    required_monthly_savings: float = 0.0
    estimated_completion_date: date | None = None
    created_at: datetime
