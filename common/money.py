from decimal import ROUND_HALF_UP, Decimal

TWO_PLACES = Decimal("0.01")


def to_money(value) -> Decimal:
    """Normalize any numeric input to a 2dp Decimal for safe money math."""
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
