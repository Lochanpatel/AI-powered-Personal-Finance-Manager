from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

import strawberry
from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from strawberry.fastapi import GraphQLRouter

from app.db.session import get_db
from app.ai.assistant import ask_financial_assistant
from app.ai.tools import get_category_spending
from app.models.entities import Category, Transaction, User
from app.services.auth import AuthenticationError, authenticate_user, issue_tokens, register_user, revoke_refresh_token, rotate_refresh_token, user_from_access_token
from app.services.finance import FinanceService


@strawberry.type
class UserType:
    id: UUID
    email: str
    is_email_verified: bool


@strawberry.type
class TransactionType:
    id: UUID
    kind: str
    amount: str
    currency: str
    description: str
    merchant: str | None
    payment_method: str | None
    occurred_at: datetime
    category_id: UUID | None


@strawberry.type
class CategoryType:
    id: UUID
    name: str
    kind: str
    icon: str
    color: str


@strawberry.type
class BudgetType:
    id: UUID
    name: str
    amount: str
    spent: str
    utilization: str
    currency: str
    period_start: date
    period_end: date


@strawberry.type
class SavingsGoalType:
    id: UUID
    name: str
    target_amount: str
    current_amount: str
    currency: str
    target_date: date | None
    is_completed: bool


@strawberry.type
class DashboardType:
    total_balance: str
    total_income: str
    total_expenses: str
    monthly_savings: str
    savings_rate: str
    budget_amount: str
    budget_utilization: str
    transaction_count: int


@strawberry.type
class TrendPointType:
    month: str
    income: str
    expenses: str


@strawberry.type
class CategorySpendingType:
    category: str
    amount: str
    currency: str


@strawberry.type
class AIAnswerType:
    conversation_id: UUID
    answer: str
    source: str
    token_usage: int


@strawberry.type
class AuthPayload:
    access_token: str
    refresh_token: str
    token_type: str
    user: UserType


def _decimal(value: str) -> Decimal:
    try:
        parsed = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("Amount must be a valid decimal number") from error
    if not parsed.is_finite():
        raise ValueError("Amount must be finite")
    return parsed


def _authenticated(info: strawberry.Info) -> tuple[Session, User]:
    context: dict[str, Any] = info.context
    db = context["db"]
    user = context.get("user")
    if not user:
        raise AuthenticationError("Authentication required")
    return db, user


def _user_type(user: User) -> UserType:
    return UserType(id=user.id, email=user.email, is_email_verified=user.is_email_verified)


def _transaction_type(row: Transaction) -> TransactionType:
    return TransactionType(id=row.id, kind=row.kind, amount=str(row.amount), currency=row.currency, description=row.description, merchant=row.merchant, payment_method=row.payment_method, occurred_at=row.occurred_at, category_id=row.category_id)


def _budget_type(row: Any, spent: Decimal) -> BudgetType:
    utilization = (spent / row.amount * Decimal("100")) if row.amount else Decimal("0")
    return BudgetType(id=row.id, name=row.name, amount=str(row.amount), spent=str(spent), utilization=str(utilization), currency=row.currency, period_start=row.period_start, period_end=row.period_end)


@strawberry.type
class Query:
    @strawberry.field
    def me(self, info: strawberry.Info) -> UserType:
        _, user = _authenticated(info)
        return _user_type(user)

    @strawberry.field
    def dashboard(self, info: strawberry.Info, start_date: date | None = None, end_date: date | None = None) -> DashboardType:
        db, user = _authenticated(info)
        values = FinanceService(db).dashboard(user.id, start_date, end_date)
        return DashboardType(**{key: str(value) for key, value in values.items() if key != "transaction_count"}, transaction_count=int(values["transaction_count"]))

    @strawberry.field
    def financial_analytics(self, info: strawberry.Info, months: int = 6) -> list[TrendPointType]:
        db, user = _authenticated(info)
        return [TrendPointType(**item) for item in FinanceService(db).monthly_trends(user.id, months)]

    @strawberry.field
    def transactions(self, info: strawberry.Info, limit: int = 50, offset: int = 0, kind: str | None = None, search: str | None = None, start_date: date | None = None, end_date: date | None = None, sort_by: str = "date", descending: bool = True) -> list[TransactionType]:
        db, user = _authenticated(info)
        if kind and kind not in {"income", "expense"}:
            raise ValueError("Invalid transaction type")
        if sort_by not in {"date", "amount"}:
            raise ValueError("Invalid transaction sort field")
        return [_transaction_type(row) for row in FinanceService(db).list_transactions(user.id, limit, offset, kind, search, start_date, end_date, sort_by, descending)]

    @strawberry.field
    def categories(self, info: strawberry.Info, kind: str | None = None) -> list[CategoryType]:
        db, user = _authenticated(info)
        statement = select(Category).where((Category.user_id == user.id) | (Category.user_id.is_(None)))
        if kind:
            statement = statement.where(Category.kind == kind)
        return [CategoryType(id=row.id, name=row.name, kind=row.kind, icon=row.icon, color=row.color) for row in db.scalars(statement.order_by(Category.kind, Category.name))]

    @strawberry.field
    def budgets(self, info: strawberry.Info) -> list[BudgetType]:
        db, user = _authenticated(info)
        service = FinanceService(db)
        return [_budget_type(row, service.budget_spending(user.id, row)) for row in service.budgets(user.id)]

    @strawberry.field
    def expense_categories(self, info: strawberry.Info) -> list[CategorySpendingType]:
        db, user = _authenticated(info)
        return [CategorySpendingType(**item) for item in get_category_spending(db, user.id)]

    @strawberry.field
    def savings_goals(self, info: strawberry.Info) -> list[SavingsGoalType]:
        db, user = _authenticated(info)
        return [SavingsGoalType(id=row.id, name=row.name, target_amount=str(row.target_amount), current_amount=str(row.current_amount), currency=row.currency, target_date=row.target_date, is_completed=row.is_completed) for row in FinanceService(db).goals(user.id)]


@strawberry.type
class Mutation:
    @strawberry.mutation
    def register(self, info: strawberry.Info, email: str, password: str, full_name: str | None = None) -> AuthPayload:
        db: Session = info.context["db"]
        user = register_user(db, email, password, full_name)
        access, refresh = issue_tokens(db, user)
        db.commit()
        return AuthPayload(access_token=access, refresh_token=refresh, token_type="bearer", user=_user_type(user))

    @strawberry.mutation
    def login(self, info: strawberry.Info, email: str, password: str) -> AuthPayload:
        db: Session = info.context["db"]
        user = authenticate_user(db, email, password)
        access, refresh = issue_tokens(db, user)
        db.commit()
        return AuthPayload(access_token=access, refresh_token=refresh, token_type="bearer", user=_user_type(user))

    @strawberry.mutation
    def refresh_token(self, info: strawberry.Info, refresh_token: str) -> AuthPayload:
        db: Session = info.context["db"]
        user, access, refresh = rotate_refresh_token(db, refresh_token)
        return AuthPayload(access_token=access, refresh_token=refresh, token_type="bearer", user=_user_type(user))

    @strawberry.mutation
    def logout(self, info: strawberry.Info, refresh_token: str) -> bool:
        db: Session = info.context["db"]
        revoke_refresh_token(db, refresh_token)
        return True

    @strawberry.mutation
    def create_transaction(self, info: strawberry.Info, kind: str, amount: str, description: str, occurred_at: datetime, currency: str = "INR", category_id: UUID | None = None, merchant: str | None = None, payment_method: str | None = None) -> TransactionType:
        db, user = _authenticated(info)
        transaction = FinanceService(db).create_transaction(user.id, kind=kind, amount=_decimal(amount), currency=currency, description=description, occurred_at=occurred_at, category_id=category_id, merchant=merchant, payment_method=payment_method)
        return _transaction_type(transaction)

    @strawberry.mutation
    def delete_transaction(self, info: strawberry.Info, transaction_id: UUID) -> bool:
        db, user = _authenticated(info)
        return FinanceService(db).delete_transaction(user.id, transaction_id)

    @strawberry.mutation
    def update_transaction(self, info: strawberry.Info, transaction_id: UUID, kind: str | None = None, amount: str | None = None, description: str | None = None, occurred_at: datetime | None = None, currency: str | None = None, category_id: UUID | None = None, merchant: str | None = None, payment_method: str | None = None) -> TransactionType:
        db, user = _authenticated(info)
        changes: dict[str, Any] = {"kind": kind, "description": description, "occurred_at": occurred_at, "currency": currency, "category_id": category_id, "merchant": merchant, "payment_method": payment_method}
        if amount is not None:
            changes["amount"] = _decimal(amount)
        row = FinanceService(db).update_transaction(user.id, transaction_id, **changes)
        return _transaction_type(row)

    @strawberry.mutation
    def create_budget(self, info: strawberry.Info, name: str, amount: str, period_start: date, period_end: date, currency: str = "INR") -> BudgetType:
        db, user = _authenticated(info)
        service = FinanceService(db)
        row = service.create_budget(user.id, name, _decimal(amount), period_start, period_end, currency)
        return _budget_type(row, service.budget_spending(user.id, row))

    @strawberry.mutation
    def create_savings_goal(self, info: strawberry.Info, name: str, target_amount: str, target_date: date | None = None, currency: str = "INR") -> SavingsGoalType:
        db, user = _authenticated(info)
        row = FinanceService(db).create_goal(user.id, name, _decimal(target_amount), target_date, currency)
        return SavingsGoalType(id=row.id, name=row.name, target_amount=str(row.target_amount), current_amount=str(row.current_amount), currency=row.currency, target_date=row.target_date, is_completed=row.is_completed)

    @strawberry.mutation
    def add_savings_contribution(self, info: strawberry.Info, goal_id: UUID, amount: str, note: str | None = None) -> SavingsGoalType:
        db, user = _authenticated(info)
        row = FinanceService(db).add_contribution(user.id, goal_id, _decimal(amount), note)
        return SavingsGoalType(id=row.id, name=row.name, target_amount=str(row.target_amount), current_amount=str(row.current_amount), currency=row.currency, target_date=row.target_date, is_completed=row.is_completed)

    @strawberry.mutation
    def ask_financial_assistant(self, info: strawberry.Info, question: str, conversation_id: UUID | None = None) -> AIAnswerType:
        db, user = _authenticated(info)
        result = ask_financial_assistant(db, user.id, question, conversation_id)
        return AIAnswerType(conversation_id=result.conversation_id, answer=result.answer, source=result.source, token_usage=result.token_usage)


schema = strawberry.Schema(query=Query, mutation=Mutation)


async def get_context(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    authorization = request.headers.get("authorization", "")
    token = authorization.removeprefix("Bearer ").strip() if authorization.lower().startswith("bearer ") else ""
    return {"request": request, "db": db, "user": user_from_access_token(db, token) if token else None}


graphql_router = GraphQLRouter(schema, context_getter=get_context)
