"""Дневной лимит: правила из DAILY_LIMIT.md.

Базы здесь нет — модуль считает по списку операций, поэтому тесты идут
обычным `pytest` без Postgres и без флага разрушительных тестов.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from wallet.daily_limit import (
    daily_limit,
    daily_spent,
    operation_day,
    remaining_limit,
    withdraw_allowed,
)

OPERATIONS = [
    {"operation_id": 1, "type": "WITHDRAW", "amount": "40000.00", "created_at": "2026-09-08T00:00:00Z"},
    {"operation_id": 2, "type": "FEE", "amount": "600.00", "created_at": "2026-09-08T00:00:00Z"},
    {"operation_id": 3, "type": "TOPUP", "amount": "5000.00", "created_at": "2026-09-08T09:00:00Z"},
    {"operation_id": 4, "type": "WITHDRAW", "amount": "60000.00", "created_at": "2026-09-08T23:59:59Z"},
    {"operation_id": 5, "type": "WITHDRAW", "amount": "20000.00", "created_at": "2026-09-07T23:59:59Z"},
    {"operation_id": 6, "type": "WITHDRAW", "amount": "1000.50", "created_at": "2026-09-09T00:00:00Z"},
]


@pytest.mark.parametrize(
    "day, expected",
    [
        ("2026-09-08", "100000.00"),
        ("2026-09-07", "20000.00"),
        ("2026-09-09", "1000.50"),
        ("2026-09-10", "0.00"),
    ],
)
def test_daily_spent_counts_only_withdrawals_of_the_day(day, expected):
    """Комиссия и пополнение в расход не идут, чужие сутки — тоже."""
    assert daily_spent(OPERATIONS, day) == Decimal(expected)


@pytest.mark.parametrize(
    "tariff, expected",
    [
        ("BASIC", "150000.00"),
        ("FREE", "30000.00"),
    ],
)
def test_daily_limit_by_tariff(tariff, expected):
    assert daily_limit(tariff) == Decimal(expected)


@pytest.mark.parametrize(
    "day, tariff, amount, expected_left, expected_allowed",
    [
        ("2026-09-08", "BASIC", "50000.00", "50000.00", True),
        ("2026-09-08", "BASIC", "50000.01", "50000.00", False),
        ("2026-09-08", "FREE", "0.01", "0.00", False),
        ("2026-09-10", "FREE", "30000.00", "30000.00", True),
        ("2026-09-10", "FREE", "30000.01", "30000.00", False),
    ],
)
def test_remaining_limit_and_withdraw_allowed(day, tariff, amount, expected_left, expected_allowed):
    """Граница включительно: сумма, равная остатку, разрешена."""
    assert remaining_limit(OPERATIONS, day, tariff) == Decimal(expected_left)
    assert withdraw_allowed(OPERATIONS, day, tariff, Decimal(amount)) is expected_allowed


def test_remaining_limit_never_goes_negative():
    """Расход 100 000,00 ₽ больше лимита FREE 30 000,00 ₽ — остаток 0.00."""
    assert remaining_limit(OPERATIONS, "2026-09-08", "FREE") == Decimal("0.00")


def test_operation_day_takes_utc_date():
    assert operation_day("2026-09-08T00:00:00Z") == "2026-09-08"
    assert operation_day("2026-09-08T23:59:59Z") == "2026-09-08"


def test_results_are_decimal_not_float():
    assert isinstance(daily_spent(OPERATIONS, "2026-09-08"), Decimal)
    assert isinstance(remaining_limit(OPERATIONS, "2026-09-08", "BASIC"), Decimal)
