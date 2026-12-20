import json
from uuid import UUID

from openai import OpenAI, OpenAIError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.tools import get_budget_status, get_category_spending, get_monthly_summary, get_recent_transactions
from app.core.config import settings
from app.models.entities import AIConversation, AIMessage


class AssistantResult:
    def __init__(self, conversation_id: UUID, answer: str, source: str, token_usage: int):
        self.conversation_id = conversation_id
        self.answer = answer
        self.source = source
        self.token_usage = token_usage


def _grounded_fallback(question: str, summary: dict[str, str], categories: list[dict[str, str]]) -> str:
    normalized = question.lower()
    symbol = "₹" if summary["currency"] == "INR" else f"{summary['currency']} "
    if "spend" in normalized or "expense" in normalized:
        if categories:
            top = categories[0]
            return f"Your recorded expenses for {summary['period']} total {symbol}{summary['expenses']}. Your highest recorded category is {top['category']} at {symbol}{top['amount']}. These figures reflect transactions recorded in FinanceAI."
        return f"Your recorded expenses for {summary['period']} total {symbol}{summary['expenses']}. No categorized expenses are recorded for this period, so I can’t identify a top category."
    if "save" in normalized or "saving" in normalized:
        return f"For {summary['period']}, your recorded income is {symbol}{summary['income']} and expenses are {symbol}{summary['expenses']}, leaving {symbol}{summary['net_savings']} before any unrecorded activity. This is historical data, not a forecast."
    return f"I can answer using the financial records currently available. For {summary['period']}, recorded income is {symbol}{summary['income']} and recorded expenses are {symbol}{summary['expenses']}. Ask about spending, categories, budgets, or recent transactions for a focused breakdown."


def ask_financial_assistant(db: Session, user_id: UUID, question: str, conversation_id: UUID | None = None) -> AssistantResult:
    question = question.strip()
    if not question or len(question) > 2000:
        raise ValueError("Please enter a question of 1–2,000 characters")
    if conversation_id:
        conversation = db.scalar(select(AIConversation).where(AIConversation.id == conversation_id, AIConversation.user_id == user_id))
        if not conversation:
            raise ValueError("Conversation not found")
    else:
        title = question[:157] + "..." if len(question) > 160 else question
        conversation = AIConversation(user_id=user_id, title=title)
        db.add(conversation)
        db.flush()

    summary = get_monthly_summary(db, user_id)
    categories = get_category_spending(db, user_id)
    context = {"monthly_summary": summary, "category_spending": categories, "budget_status": get_budget_status(db, user_id), "recent_transactions": get_recent_transactions(db, user_id)}
    answer = _grounded_fallback(question, summary, categories)
    source = "deterministic"
    token_usage = 0

    if settings.openai_api_key:
        try:
            client = OpenAI(api_key=settings.openai_api_key)
            response = client.chat.completions.create(
                model=settings.openai_model,
                temperature=0.1,
                messages=[
                    {"role": "system", "content": "You are a cautious educational personal-finance assistant. Use only facts in the provided authenticated user's JSON data. Do not invent transactions, balances, or statistics. Identify historical facts as recorded data and any forward-looking statement as an estimate. If the data is insufficient, say so. Do not present investment returns or advice as guaranteed. Keep the answer concise."},
                    {"role": "user", "content": f"Question: {question}\nAuthenticated user's retrieved data (JSON): {json.dumps(context, ensure_ascii=False)}"},
                ],
            )
            content = response.choices[0].message.content
            if content:
                answer = content
                source = "openai"
                token_usage = response.usage.total_tokens if response.usage else 0
        except OpenAIError:
            # Keep the authenticated, deterministic data-only response available on provider errors.
            pass

    db.add(AIMessage(conversation_id=conversation.id, role="user", content=question))
    db.add(AIMessage(conversation_id=conversation.id, role="assistant", content=answer, token_usage=token_usage))
    db.commit()
    return AssistantResult(conversation_id=conversation.id, answer=answer, source=source, token_usage=token_usage)
