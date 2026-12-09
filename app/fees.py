"""Fee calculation for Wiremit transfers.

Rule: fee = 3% of the amount, with a minimum fee of USD 2.00.
Money is handled with Decimal, never float, and rounded to whole cents.
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
MIN_AMOUNT = Decimal("10.00")
MAX_AMOUNT = Decimal("1000.00")
CENT = Decimal("0.01")


def to_decimal(amount) -> Decimal:
    """Convert user input to a finite Decimal, or raise ValueError."""
    if isinstance(amount, bool) or amount is None:
        raise ValueError("amount must be a number")
    try:
        value = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    except InvalidOperation:
        raise ValueError("amount must be a number") from None
    if not value.is_finite():
        raise ValueError("amount must be a finite number")
    return value


def calculate_fee(amount) -> Decimal:
    """Return the fee in USD, rounded to cents (half up), never below USD 2.00."""
    value = to_decimal(amount)
    if value <= 0:
        raise ValueError("amount must be greater than zero")
    fee = (value * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)
