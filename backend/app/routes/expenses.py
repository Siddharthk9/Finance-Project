"""Expense API routes."""

from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.schemas.expense import ExpenseCreate, ExpenseOut, ExpenseSummary, ExpenseUpdate
from app.services.expense_service import ExpenseService
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/expenses", tags=["Expenses"])


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category_name: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).list_expenses(
        current_user.id,
        start_date=start_date,
        end_date=end_date,
        category_name=category_name,
        search=search,
    )


@router.get("/summary", response_model=ExpenseSummary)
def expense_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).get_summary(current_user.id)


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).create_expense(current_user.id, payload)


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    payload: ExpenseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).update_expense(current_user.id, expense_id, payload)


@router.delete("/{expense_id}")
def delete_expense(
    expense_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).delete_expense(current_user.id, expense_id)
