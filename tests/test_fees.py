from decimal import Decimal

import pytest

from app.fees import calculate_fee


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),       # 3% = 0.30, so the minimum applies
        ("50.00", "2.00"),       # 3% = 1.50, so the minimum applies
        ("66.67", "2.00"),       # 3% = 2.0001, rounds to 2.00
        ("100.00", "3.00"),      # exactly 3%
        ("1000.00", "30.00"),    # top of the allowed range
    ],
)
def test_brief_examples(amount, expected):
    assert calculate_fee(Decimal(amount)) == Decimal(expected)


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("66.66", "2.00"),       # 1.9998 is below the minimum, so USD 2.00
        ("66.70", "2.00"),       # 2.001 rounds down to 2.00
        ("75.50", "2.27"),       # 2.265 is exactly halfway, so it rounds half up to 2.27
        ("250.00", "7.50"),      # keeps the cents; the old code rounded to whole dollars
        ("333.33", "10.00"),     # 9.9999 rounds up to 10.00
    ],
)
def test_rounding_and_cents(amount, expected):
    assert calculate_fee(Decimal(amount)) == Decimal(expected)


def test_accepts_float_and_string_input():
    assert calculate_fee(66.67) == Decimal("2.00")
    assert calculate_fee("100") == Decimal("3.00")


def test_returns_decimal_with_two_places():
    fee = calculate_fee(Decimal("100"))
    assert isinstance(fee, Decimal)
    assert fee.as_tuple().exponent == -2


@pytest.mark.parametrize("bad", [0, -1, "-10", "abc", "", None, True, "NaN", "Infinity"])
def test_rejects_invalid_amounts(bad):
    with pytest.raises(ValueError):
        calculate_fee(bad)
