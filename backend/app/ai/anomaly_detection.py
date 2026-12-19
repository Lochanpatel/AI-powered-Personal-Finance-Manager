from decimal import Decimal


def is_unusual_expense(amount: Decimal, historical_amounts: list[Decimal]) -> bool:
    """Flag unusually large purchases using a conservative median multiple rule."""
    if amount <= 0 or len(historical_amounts) < 5:
        return False
    values = sorted(value for value in historical_amounts if value > 0)
    if len(values) < 5:
        return False
    median = values[len(values) // 2]
    return amount >= median * Decimal("3")
