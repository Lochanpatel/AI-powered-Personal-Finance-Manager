from datetime import datetime, timezone
from decimal import Decimal

from app.ai.assistant import ask_financial_assistant
from app.graphql.schema import schema
from app.models.entities import User
from app.services.auth import hash_password
from app.services.finance import FinanceService


def test_graphql_schema_requires_an_authenticated_user(db):
    result = schema.execute_sync("query { me { id email } }", context_value={"db": db, "user": None})
    assert result.data is None
    assert result.errors
    assert "Authentication required" in str(result.errors[0])


def test_assistant_answers_only_from_the_authenticated_user_data(db):
    owner = User(email="assistant-owner@example.com", password_hash=hash_password("correct-horse-battery"))
    other = User(email="assistant-other@example.com", password_hash=hash_password("correct-horse-battery"))
    db.add_all([owner, other])
    db.commit()
    FinanceService(db).create_transaction(owner.id, kind="expense", amount=Decimal("125.50"), currency="INR", description="Dining", occurred_at=datetime.now(timezone.utc))
    FinanceService(db).create_transaction(other.id, kind="expense", amount=Decimal("90000"), currency="INR", description="Private expense", occurred_at=datetime.now(timezone.utc))

    result = ask_financial_assistant(db, owner.id, "How much did I spend this month?")
    assert "125.5000" in result.answer
    assert "90000" not in result.answer
    assert result.source == "deterministic"
