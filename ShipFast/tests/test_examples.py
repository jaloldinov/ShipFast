"""A few public examples. The hidden tests are many more, on a different dataset. Run:  pytest -q"""
import datetime as dt
from decimal import Decimal

import pytest

from shipfast.parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight

def test_amount():
    assert parse_amount("1 250,50") == Decimal("1250.50")
    assert parse_amount("$12.50") == Decimal("12.50")
    assert parse_amount("N/A") is None


def test_amount_formats():
    assert parse_amount("125 000") == Decimal("125000.00")
    assert parse_amount("1,250.50") == Decimal("1250.50")
    assert parse_amount("1.250,50") == Decimal("1250.50")
    assert parse_amount("98 000 so'm") == Decimal("98000.00")
    assert parse_amount("12,5") == Decimal("12.50")
    assert parse_amount("125,000") == Decimal("125000.00")
    assert parse_amount("1.250.000") == Decimal("1250000.00")
    assert parse_amount("-5") == Decimal("-5.00")

def test_amount_numbers():
    assert parse_amount(5) == Decimal("5.00")
    assert parse_amount(Decimal("1.5")) == Decimal("1.50")

def test_amount_empty():
    assert parse_amount(None) is None
    assert parse_amount("") is None
    assert parse_amount("   ") is None
    assert parse_amount("-") is None
    assert parse_amount("null") is None

def test_amount_invalid():
    with pytest.raises(ValueError):
        parse_amount("abc")
    with pytest.raises(ValueError):
        parse_amount("1,2345")
    with pytest.raises(ValueError):
        parse_amount("12.345,678")
    with pytest.raises(ValueError):
        parse_amount(True)


# def test_datetime():
#     assert parse_datetime("03.11.2026 14:22") == dt.datetime(2026, 11, 3, 14, 22)
#     assert parse_datetime("2026-11-03T09:22:05Z") == dt.datetime(2026, 11, 3, 14, 22, 5)
#     assert parse_date("11/05/2026") == dt.date(2026, 11, 5)


# def test_phone_and_weight():
#     assert normalize_phone("90-123-45-67") == "+998901234567"
#     assert parse_weight("1500g") == 1.5