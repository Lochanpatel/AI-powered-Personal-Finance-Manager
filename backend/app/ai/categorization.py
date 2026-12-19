from dataclasses import dataclass


@dataclass(frozen=True)
class CategorizationSuggestion:
    category: str
    confidence: float
    requires_confirmation: bool = True


_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Food": ("restaurant", "cafe", "grocery", "food", "swiggy", "zomato"),
    "Transportation": ("uber", "ola", "metro", "fuel", "transport", "taxi"),
    "Subscriptions": ("subscription", "netflix", "spotify", "prime"),
    "Utilities": ("electricity", "internet", "water", "mobile"),
    "Healthcare": ("pharmacy", "hospital", "clinic", "medical"),
    "Shopping": ("store", "shopping", "amazon", "flipkart"),
}


def suggest_expense_category(description: str) -> CategorizationSuggestion | None:
    """Suggest, but never silently persist, a category from merchant text."""
    normalized = description.casefold()
    for category, terms in _KEYWORDS.items():
        if any(term in normalized for term in terms):
            return CategorizationSuggestion(category=category, confidence=0.72)
    return None
