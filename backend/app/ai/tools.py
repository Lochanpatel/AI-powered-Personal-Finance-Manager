from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Budget, Category, Transaction, UserProfile


def get_monthly_summary(db: Session, user_id: UUID, month: date | None = None) -> dict[str, str]:
    selected = month or date.today()
    currency = db.scalar(select(UserProfile.currency).where(UserProfile.user_id == user_id)) or "INR"
    start = selected.replace(day=1)
    next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    rows = db.execute(select(Transaction.kind, func.sum(Transaction.amount)).where(Transaction.user_id == user_id, Transaction.currency == currency, Transaction.occurred_at >= datetime.combine(start, time.min, tzinfo=timezone.utc), Transaction.occurred_at < datetime.combine(next_month, time.min, tzinfo=timezone.utc)).group_by(Transaction.kind)).all()
    totals = {kind: amount or Decimal("0") for kind, amount in rows}
    income, expenses = totals.get("income", Decimal("0")), totals.get("expense", Decimal("0"))
    return {"period": start.strftime("%B %Y"), "income": str(income), "expenses": str(expenses), "net_savings": str(income - expenses), "currency": currency}


def get_category_spending(db: Session, user_id: UUID, month: date | None = None) -> list[dict[str, str]]:
    selected = month or date.today()
    currency = db.scalar(select(UserProfile.currency).where(UserProfile.user_id == user_id)) or "INR"
    start = selected.replace(day=1)
    next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    rows = db.execute(select(Category.name, func.sum(Transaction.amount)).join(Transaction, Transaction.category_id == Category.id).where(Transaction.user_id == user_id, Transaction.currency == currency, Transaction.kind == "expense", Transaction.occurred_at >= datetime.combine(start, time.min, tzinfo=timezone.utc), Transaction.occurred_at < datetime.combine(next_month, time.min, tzinfo=timezone.utc)).group_by(Category.name).order_by(func.sum(Transaction.amount).desc()).limit(10)).all()
    return [{"category": name, "amount": str(amount), "currency": currency} for name, amount in rows]


def get_recent_transactions(db: Session, user_id: UUID, limit: int = 5) -> list[dict[str, str]]:
    rows = db.scalars(select(Transaction).where(Transaction.user_id == user_id).order_by(Transaction.occurred_at.desc()).limit(min(max(limit, 1), 20)))
    return [{"type": row.kind, "amount": str(row.amount), "currency": row.currency, "description": row.description, "date": row.occurred_at.date().isoformat()} for row in rows]


def get_budget_status(db: Session, user_id: UUID) -> list[dict[str, str]]:
    today = date.today()
    budgets = db.scalars(select(Budget).where(Budget.user_id == user_id, Budget.period_start <= today, Budget.period_end >= today))
    status: list[dict[str, str]] = []
    for budget in budgets:
        start = datetime.combine(budget.period_start, time.min, tzinfo=timezone.utc)
        end = datetime.combine(budget.period_end + timedelta(days=1), time.min, tzinfo=timezone.utc)
        spent = db.scalar(select(func.sum(Transaction.amount)).where(Transaction.user_id == user_id, Transaction.kind == "expense", Transaction.currency == budget.currency, Transaction.occurred_at >= start, Transaction.occurred_at < end)) or Decimal("0")
        status.append({"name": budget.name, "budget": str(budget.amount), "spent": str(spent), "currency": budget.currency, "period_end": budget.period_end.isoformat()})
    return status
