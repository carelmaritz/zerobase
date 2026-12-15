from collections.abc import Iterator
from datetime import date

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .models import Account, Category, Transaction, User

# Session key: scheduled transactions entered since the last full page was shown.
ENTERED_KEY = "scheduled_entered"


class NotAuthenticated(Exception):
    """Raised when a page needs a signed-in user."""


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as db:
        yield db


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("uid")
    user = db.get(User, user_id) if isinstance(user_id, int) else None
    if user is None:
        request.session.clear()
        raise NotAuthenticated
    # Scheduled transactions are entered when the user next opens the app (TASK-M002).
    from .schedules import enter_due  # here: schedules → entry → deps would be circular

    entered = enter_due(db, user.id, date.today())
    if entered:
        db.commit()
        request.session[ENTERED_KEY] = request.session.get(ENTERED_KEY, 0) + entered
    return user


def parse_id(value: object) -> int | None:
    """A database ID typed or posted as text, or None if it isn't one.

    Only ASCII digits ("²".isdigit() is true, but int() refuses it), and at most nine
    significant ones, so it fits a PostgreSQL integer.
    """
    text = str(value or "").strip()
    if not (text.isascii() and text.isdigit()) or len(text.lstrip("0")) > 9:
        return None
    return int(text)


def owned_category(db: Session, user: User, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None or category.user_id != user.id:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


def owned_account(db: Session, user: User, account_id: int) -> Account:
    account = db.get(Account, account_id)
    if account is None or account.user_id != user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


def owned_transaction(db: Session, user: User, transaction_id: int) -> Transaction:
    transaction = db.get(Transaction, transaction_id)
    if transaction is None or transaction.user_id != user.id:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction
