"""Database seed utilities for default categories."""

from sqlalchemy.orm import Session
from app.models.category import Category


DEFAULT_CATEGORIES = [
    # Income categories
    {"name": "Salary", "type": "income", "color": "#10b981", "icon": "briefcase"},
    {"name": "Freelancing", "type": "income", "color": "#06b6d4", "icon": "laptop"},
    {"name": "Business", "type": "income", "color": "#6366f1", "icon": "building"},
    {"name": "Investments", "type": "income", "color": "#8b5cf6", "icon": "trending-up"},
    {"name": "Other Income", "type": "income", "color": "#64748b", "icon": "plus-circle"},
    # Expense categories
    {"name": "Food", "type": "expense", "color": "#f97316", "icon": "utensils"},
    {"name": "Transportation", "type": "expense", "color": "#3b82f6", "icon": "car"},
    {"name": "Shopping", "type": "expense", "color": "#ec4899", "icon": "shopping-bag"},
    {"name": "Education", "type": "expense", "color": "#8b5cf6", "icon": "graduation-cap"},
    {"name": "Rent", "type": "expense", "color": "#ef4444", "icon": "home"},
    {"name": "Healthcare", "type": "expense", "color": "#14b8a6", "icon": "heart-pulse"},
    {"name": "Entertainment", "type": "expense", "color": "#eab308", "icon": "film"},
    {"name": "Utilities", "type": "expense", "color": "#06b6d4", "icon": "zap"},
    {"name": "Other", "type": "expense", "color": "#64748b", "icon": "tag"},
]


def seed_default_categories(db: Session) -> None:
    """Populate system-default income and expense categories if missing."""
    existing = {
        (cat.name.lower(), cat.type)
        for cat in db.query(Category).filter(Category.is_default.is_(True)).all()
    }
    added = False
    for item in DEFAULT_CATEGORIES:
        if (item["name"].lower(), item["type"]) not in existing:
            db.add(
                Category(
                    user_id=None,
                    name=item["name"],
                    type=item["type"],
                    color=item["color"],
                    icon=item["icon"],
                    is_default=True,
                )
            )
            added = True
    if added:
        db.commit()
