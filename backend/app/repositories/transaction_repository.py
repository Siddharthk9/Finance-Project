"""Unified Transaction ledger repository."""

from datetime import date
from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from app.repositories.base_repository import BaseRepository


class TransactionRepository(BaseRepository[Transaction]):
    def __init__(self, db: Session):
        super().__init__(Transaction, db)

    def list_recent(self, user_id: int, limit: int = 10) -> list[Transaction]:
        return (
            self.db.query(Transaction)
            .filter(Transaction.user_id == user_id)
            .order_by(Transaction.date.desc(), Transaction.id.desc())
            .limit(limit)
            .all()
        )

    def record(
        self,
        user_id: int,
        transaction_type: str,
        reference_id: int,
        title: str,
        category_name: str,
        amount: float,
        tx_date: date,
        notes: str | None = None,
    ) -> Transaction:
        tx = Transaction(
            user_id=user_id,
            transaction_type=transaction_type,
            reference_id=reference_id,
            title=title,
            category_name=category_name,
            amount=amount,
            date=tx_date,
            notes=notes,
        )
        self.db.add(tx)
        self.db.commit()
        self.db.refresh(tx)
        return tx

    def sync_update(
        self,
        user_id: int,
        transaction_type: str,
        reference_id: int,
        title: str,
        category_name: str,
        amount: float,
        tx_date: date,
        notes: str | None = None,
    ) -> None:
        tx = (
            self.db.query(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Transaction.transaction_type == transaction_type,
                Transaction.reference_id == reference_id,
            )
            .first()
        )
        if tx:
            tx.title = title
            tx.category_name = category_name
            tx.amount = amount
            tx.date = tx_date
            tx.notes = notes
            self.db.commit()

    def delete_by_reference(self, user_id: int, transaction_type: str, reference_id: int) -> None:
        (
            self.db.query(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Transaction.transaction_type == transaction_type,
                Transaction.reference_id == reference_id,
            )
            .delete()
        )
        self.db.commit()
