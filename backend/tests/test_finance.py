from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.entities import User
from app.services.auth import hash_password
from app.services.finance import FinanceService


def make_user(db, email: str) -> User:
    user = User(email=email, password_hash=hash_password("correct-horse-battery"))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_transaction_and_dashboard_calculations_are_decimal_and_user_scoped(db):
    owner = make_user(db, "owner@example.com")
    other = make_user(db, "other@example.com")
    service = FinanceService(db)
    now = datetime.now(timezone.utc)
    service.create_transaction(owner.id, kind="income", amount=Decimal("125000.10"), currency="INR", description="Salary", occurred_at=now)
    service.create_transaction(owner.id, kind="expense", amount=Decimal("25000.05"), currency="INR", description="Rent", occurred_at=now)
    service.create_transaction(other.id, kind="income", amount=Decimal("999999.00"), currency="INR", description="Private", occurred_at=now)

    dashboard = service.dashboard(owner.id, date.today().replace(day=1), date.today())
    assert dashboard["total_income"] == Decimal("125000.1000")
    assert dashboard["total_expenses"] == Decimal("25000.0500")
    assert dashboard["monthly_savings"] == Decimal("100000.0500")
    assert dashboard["total_balance"] == Decimal("100000.0500")
    assert [row.description for row in service.list_transactions(owner.id)] == ["Rent", "Salary"]


def test_budget_and_savings_goal_contribution(db):
    user = make_user(db, "saver@example.com")
    service = FinanceService(db)
    budget = service.create_budget(user.id, "April plan", Decimal("50000"), date(2026, 4, 1), date(2026, 4, 30))
    goal = service.create_goal(user.id, "Emergency fund", Decimal("10000"), date(2026, 12, 31))
    contributed = service.add_contribution(user.id, goal.id, Decimal("10000"), "first milestone")

    assert budget.amount == Decimal("50000.0000")
    assert contributed.current_amount == Decimal("10000.0000")
    assert contributed.is_completed is True
    with pytest.raises(ValueError):
        service.add_contribution(user.id, goal.id, Decimal("1"))


def test_users_cannot_delete_each_others_transactions(db):
    owner = make_user(db, "one@example.com")
    attacker = make_user(db, "two@example.com")
    transaction = FinanceService(db).create_transaction(owner.id, kind="expense", amount=Decimal("40.00"), currency="INR", description="Lunch", occurred_at=datetime.now(timezone.utc))

    assert FinanceService(db).delete_transaction(attacker.id, transaction.id) is False
    assert FinanceService(db).list_transactions(owner.id)[0].id == transaction.id
