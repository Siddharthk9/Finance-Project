"""Export all ORM models so SQLAlchemy metadata discovers them."""

from app.models.budget import Budget
from app.models.category import Category
from app.models.chat_history import ChatHistory
from app.models.expense import Expense
from app.models.income import Income
from app.models.savings_goal import SavingsGoal
from app.models.transaction import Transaction
from app.models.uploaded_document import UploadedDocument
from app.models.user import User

__all__ = [
    "User",
    "Category",
    "Income",
    "Expense",
    "Budget",
    "SavingsGoal",
    "Transaction",
    "ChatHistory",
    "UploadedDocument",
]
