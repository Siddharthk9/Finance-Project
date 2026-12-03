"""Pydantic schemas for user authentication and profile management."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    currency: str = Field(default="INR", max_length=10)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    currency: str | None = Field(default=None, max_length=10)
    monthly_budget_limit: float | None = Field(default=None, ge=0)
    alert_threshold: float | None = Field(default=None, ge=0.1, le=1.0)
    theme_preference: str | None = Field(default=None, pattern="^(dark|light)$")


class PasswordUpdate(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    currency: str
    monthly_budget_limit: float
    alert_threshold: float
    theme_preference: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
