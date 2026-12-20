from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Account, Budget, BudgetCategory, Category, SavingsContribution, SavingsGoal, Transaction, UserProfile


class FinanceService:
    def __init__(self, db: Session):
        self.db = db

    def currency_for_user(self, user_id: UUID) -> str:
        return self.db.scalar(select(UserProfile.currency).where(UserProfile.user_id == user_id)) or "INR"

    def list_transactions(self, user_id: UUID, limit: int = 50, offset: int = 0, kind: str | None = None, search: str | None = None, start: date | None = None, end: date | None = None, sort_by: str = "date", descending: bool = True) -> list[Transaction]:
        statement = select(Transaction).where(Transaction.user_id == user_id)
        if kind:
            statement = statement.where(Transaction.kind == kind)
        if search:
            statement = statement.where(Transaction.description.ilike(f"%{search.strip()}%"))
        if start:
            statement = statement.where(Transaction.occurred_at >= datetime.combine(start, time.min, tzinfo=timezone.utc))
        if end:
            statement = statement.where(Transaction.occurred_at < datetime.combine(end + timedelta(days=1), time.min, tzinfo=timezone.utc))
        sort_column = Transaction.amount if sort_by == "amount" else Transaction.occurred_at
        return list(self.db.scalars(statement.order_by(sort_column.desc() if descending else sort_column.asc()).limit(min(max(limit, 1), 100)).offset(max(offset, 0))))

    def create_transaction(self, user_id: UUID, *, kind: str, amount: Decimal, currency: str, description: str, occurred_at: datetime, category_id: UUID | None = None, merchant: str | None = None, payment_method: str | None = None) -> Transaction:
        if amount <= 0:
            raise ValueError("Amount must be greater than zero")
        if kind not in {"income", "expense"}:
            raise ValueError("Transaction type must be income or expense")
        if category_id:
            category = self.db.get(Category, category_id)
            if not category or category.user_id not in {None, user_id}:
                raise ValueError("Category not found")
            if category.kind != kind:
                raise ValueError("Category type must match transaction type")
        transaction = Transaction(user_id=user_id, kind=kind, amount=amount, currency=currency.upper(), description=description.strip(), occurred_at=occurred_at, category_id=category_id, merchant=merchant, payment_method=payment_method)
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def delete_transaction(self, user_id: UUID, transaction_id: UUID) -> bool:
        transaction = self.db.scalar(select(Transaction).where(Transaction.id == transaction_id, Transaction.user_id == user_id))
        if not transaction:
            return False
        self.db.delete(transaction)
        self.db.commit()
        return True

    def update_transaction(self, user_id: UUID, transaction_id: UUID, **changes: object) -> Transaction:
        transaction = self.db.scalar(select(Transaction).where(Transaction.id == transaction_id, Transaction.user_id == user_id).with_for_update())
        if not transaction:
            raise ValueError("Transaction not found")
        if "amount" in changes and changes["amount"] is not None:
            amount = changes["amount"]
            if not isinstance(amount, Decimal) or amount <= 0:
                raise ValueError("Amount must be greater than zero")
            transaction.amount = amount
        if "kind" in changes and changes["kind"] is not None:
            kind = changes["kind"]
            if kind not in {"income", "expense"}:
                raise ValueError("Transaction type must be income or expense")
            transaction.kind = str(kind)
        if "category_id" in changes and changes["category_id"] is not None:
            category_id = changes["category_id"]
            category = self.db.get(Category, category_id)
            if not category or category.user_id not in {None, user_id} or category.kind != transaction.kind:
                raise ValueError("Category not found or does not match transaction type")
            transaction.category_id = category.id
        for field in ("description", "currency", "merchant", "payment_method", "occurred_at"):
            value = changes.get(field)
            if value is not None:
                setattr(transaction, field, value.strip() if field == "description" and isinstance(value, str) else value)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def dashboard(self, user_id: UUID, start: date | None = None, end: date | None = None) -> dict[str, Decimal | int]:
        today = date.today()
        start = start or today.replace(day=1)
        end = end or today
        start_dt = datetime.combine(start, time.min, tzinfo=timezone.utc)
        end_dt = datetime.combine(end + timedelta(days=1), time.min, tzinfo=timezone.utc)
        currency = self.currency_for_user(user_id)
        rows = self.db.execute(select(Transaction.kind, func.sum(Transaction.amount)).where(Transaction.user_id == user_id, Transaction.currency == currency, Transaction.occurred_at >= start_dt, Transaction.occurred_at < end_dt).group_by(Transaction.kind)).all()
        totals = {kind: amount or Decimal("0") for kind, amount in rows}
        income, expenses = totals.get("income", Decimal("0")), totals.get("expense", Decimal("0"))
        opening_balance = self.db.scalar(select(func.sum(Account.opening_balance)).where(Account.user_id == user_id, Account.currency == currency)) or Decimal("0")
        lifetime_rows = self.db.execute(select(Transaction.kind, func.sum(Transaction.amount)).where(Transaction.user_id == user_id, Transaction.currency == currency).group_by(Transaction.kind)).all()
        lifetime = {kind: amount or Decimal("0") for kind, amount in lifetime_rows}
        total_balance = opening_balance + lifetime.get("income", Decimal("0")) - lifetime.get("expense", Decimal("0"))
        budget = self.db.scalar(select(func.sum(Budget.amount)).where(Budget.user_id == user_id, Budget.currency == currency, Budget.period_start <= today, Budget.period_end >= today)) or Decimal("0")
        return {"total_balance": total_balance, "total_income": income, "total_expenses": expenses, "monthly_savings": income - expenses, "savings_rate": ((income - expenses) / income * 100) if income else Decimal("0"), "budget_amount": budget, "budget_utilization": (expenses / budget * 100) if budget else Decimal("0"), "transaction_count": int(self.db.scalar(select(func.count(Transaction.id)).where(Transaction.user_id == user_id, Transaction.occurred_at >= start_dt, Transaction.occurred_at < end_dt)) or 0)}

    def monthly_trends(self, user_id: UUID, months: int = 6) -> list[dict[str, str]]:
        today = date.today()
        first_month = today.replace(day=1)
        for _ in range(max(0, min(months, 24)) - 1):
            first_month = (first_month - timedelta(days=1)).replace(day=1)
        start = datetime.combine(first_month, time.min, tzinfo=timezone.utc)
        currency = self.currency_for_user(user_id)
        rows = self.db.scalars(select(Transaction).where(Transaction.user_id == user_id, Transaction.currency == currency, Transaction.occurred_at >= start).order_by(Transaction.occurred_at.asc()))
        grouped: dict[str, dict[str, Decimal]] = {}
        cursor = first_month
        for _ in range(max(0, min(months, 24))):
            grouped[cursor.strftime("%Y-%m")] = {"income": Decimal("0"), "expense": Decimal("0")}
            cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        for row in rows:
            month_key = row.occurred_at.strftime("%Y-%m")
            if month_key in grouped and row.kind in {"income", "expense"}:
                grouped[month_key][row.kind] += row.amount
        return [{"month": month, "income": str(values["income"]), "expenses": str(values["expense"])} for month, values in grouped.items()]

    def create_budget(self, user_id: UUID, name: str, amount: Decimal, period_start: date, period_end: date, currency: str = "INR") -> Budget:
        if amount <= 0 or period_end < period_start:
            raise ValueError("Budget amount and date range are invalid")
        budget = Budget(user_id=user_id, name=name.strip(), amount=amount, currency=currency.upper(), period_start=period_start, period_end=period_end)
        self.db.add(budget)
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def budgets(self, user_id: UUID) -> list[Budget]:
        return list(self.db.scalars(select(Budget).where(Budget.user_id == user_id).order_by(Budget.period_start.desc())))

    def budget_spending(self, user_id: UUID, budget: Budget) -> Decimal:
        start = datetime.combine(budget.period_start, time.min, tzinfo=timezone.utc)
        end = datetime.combine(budget.period_end + timedelta(days=1), time.min, tzinfo=timezone.utc)
        return self.db.scalar(select(func.sum(Transaction.amount)).where(Transaction.user_id == user_id, Transaction.kind == "expense", Transaction.currency == budget.currency, Transaction.occurred_at >= start, Transaction.occurred_at < end)) or Decimal("0")

    def create_goal(self, user_id: UUID, name: str, target_amount: Decimal, target_date: date | None, currency: str = "INR") -> SavingsGoal:
        if target_amount <= 0:
            raise ValueError("Target amount must be greater than zero")
        goal = SavingsGoal(user_id=user_id, name=name.strip(), target_amount=target_amount, currency=currency.upper(), target_date=target_date)
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def goals(self, user_id: UUID) -> list[SavingsGoal]:
        return list(self.db.scalars(select(SavingsGoal).where(SavingsGoal.user_id == user_id).order_by(SavingsGoal.created_at.desc())))

    def add_contribution(self, user_id: UUID, goal_id: UUID, amount: Decimal, note: str | None = None) -> SavingsGoal:
        goal = self.db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id).with_for_update())
        if not goal:
            raise ValueError("Savings goal not found")
        if amount <= 0 or goal.is_completed:
            raise ValueError("Contribution is invalid for this goal")
        goal.current_amount += amount
        goal.is_completed = goal.current_amount >= goal.target_amount
        self.db.add(SavingsContribution(goal_id=goal.id, amount=amount, contributed_at=datetime.now(timezone.utc), note=note))
        self.db.commit()
        self.db.refresh(goal)
        return goal
