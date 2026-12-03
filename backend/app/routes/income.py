"""Income API routes."""

from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.schemas.income import IncomeCreate, IncomeOut, IncomeSummary, IncomeUpdate
from app.services.income_service import IncomeService
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/income", tags=["Income"])


@router.get("", response_model=list[IncomeOut])
def list_income(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    source: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return IncomeService(db).list_income(
        current_user.id, start_date=start_date, end_date=end_date, source=source
    )


@router.get("/summary", response_model=IncomeSummary)
def income_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return IncomeService(db).get_summary(current_user.id)


@router.post("", response_model=IncomeOut, status_code=status.HTTP_201_CREATED)
def create_income(
    payload: IncomeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return IncomeService(db).create_income(current_user.id, payload)


@router.put("/{income_id}", response_model=IncomeOut)
def update_income(
    income_id: int,
    payload: IncomeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return IncomeService(db).update_income(current_user.id, income_id, payload)


@router.delete("/{income_id}")
def delete_income(
    income_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return IncomeService(db).delete_income(current_user.id, income_id)
