"""Savings goals API routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User
from app.schemas.savings import SavingsContribution, SavingsCreate, SavingsOut, SavingsUpdate
from app.services.savings_service import SavingsService
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/savings", tags=["Savings"])


@router.get("", response_model=list[SavingsOut])
def list_savings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SavingsService(db).list_goals(current_user.id)


@router.post("", response_model=SavingsOut, status_code=status.HTTP_201_CREATED)
def create_savings(
    payload: SavingsCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SavingsService(db).create_goal(current_user.id, payload)


@router.put("/{goal_id}", response_model=SavingsOut)
def update_savings(
    goal_id: int,
    payload: SavingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SavingsService(db).update_goal(current_user.id, goal_id, payload)


@router.post("/{goal_id}/contribute", response_model=SavingsOut)
def contribute_savings(
    goal_id: int,
    payload: SavingsContribution,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SavingsService(db).add_contribution(current_user.id, goal_id, payload)


@router.delete("/{goal_id}")
def delete_savings(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SavingsService(db).delete_goal(current_user.id, goal_id)
