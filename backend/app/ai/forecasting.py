from decimal import Decimal


def project_next_month_expenses(monthly_expenses: list[Decimal]) -> Decimal | None:
    """Return a simple historical mean as an estimate; require at least three months."""
    if len(monthly_expenses) < 3 or any(amount < 0 for amount in monthly_expenses):
        return None
    return sum(monthly_expenses, Decimal("0")) / Decimal(len(monthly_expenses))
