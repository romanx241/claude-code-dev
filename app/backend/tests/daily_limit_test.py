"""Дневной лимит списаний: правила из DAILY_LIMIT.md.

Ожидаемые значения взяты из контрольных таблиц документа, а не из прогона
кода. Базы здесь нет — модуль считает по списку операций, поэтому тесты идут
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

# Контрольная история одного кошелька из раздела 1.
HISTORY = [
    {"type": "WITHDRAW", "amount": Decimal("40000.00"), "created_at": "2026-09-08T00:00:00Z"},
    {"type": "FEE", "amount": Decimal("600.00"), "created_at": "2026-09-08T00:00:00Z"},
    {"type": "TOPUP", "amount": Decimal("5000.00"), "created_at": "2026-09-08T09:00:00Z"},
    {"type": "WITHDRAW", "amount": Decimal("60000.00"), "created_at": "2026-09-08T23:59:59Z"},
    {"type": "WITHDRAW", "amount": Decimal("20000.00"), "created_at": "2026-09-07T23:59:59Z"},
    {"type": "WITHDRAW", "amount": Decimal("1000.50"), "created_at": "2026-09-09T00:00:00Z"},
]


# --- Раздел 1: расход за сутки -------------------------------------------


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2026-09-08", Decimal("100000.00")),
        ("2026-09-07", Decimal("20000.00")),
        ("2026-09-09", Decimal("1000.50")),
        ("2026-09-10", Decimal("0.00")),
    ],
)
def test_daily_spent_matches_control_table(day, expected):
    """Контрольная таблица раздела 1: только WITHDRAW своих суток."""
    assert daily_spent(HISTORY, day) == expected


def test_operation_day_takes_utc_date_from_created_at():
    """Сутки операции — первые 10 символов метки UTC."""
    assert operation_day("2026-09-08T12:04:11Z") == "2026-09-08"
    assert operation_day("2026-09-08T00:00:00Z") == "2026-09-08"
    assert operation_day("2026-09-08T23:59:59Z") == "2026-09-08"
    assert operation_day("2026-09-09T00:00:00Z") == "2026-09-09"


# --- Раздел 2: лимит по тарифу -------------------------------------------


@pytest.mark.parametrize(
    ("tariff", "expected"),
    [
        ("BASIC", Decimal("150000.00")),
        ("FREE", Decimal("30000.00")),
    ],
)
def test_daily_limit_matches_control_table(tariff, expected):
    """Контрольная таблица раздела 2."""
    assert daily_limit(tariff) == expected


# --- Раздел 3: остаток и проверка суммы ----------------------------------


@pytest.mark.parametrize(
    ("day", "tariff", "expected"),
    [
        ("2026-09-08", "BASIC", Decimal("50000.00")),
        ("2026-09-08", "FREE", Decimal("0.00")),
        ("2026-09-10", "FREE", Decimal("30000.00")),
    ],
)
def test_remaining_limit_matches_control_table(day, tariff, expected):
    """Остаток из контрольной таблицы раздела 3, включая нулевой."""
    assert remaining_limit(HISTORY, day, tariff) == expected


@pytest.mark.parametrize(
    ("day", "tariff", "amount", "expected"),
    [
        ("2026-09-08", "BASIC", Decimal("0.01"), True),
        ("2026-09-08", "BASIC", Decimal("50000.00"), True),
        ("2026-09-08", "BASIC", Decimal("50000.01"), False),
        ("2026-09-08", "FREE", Decimal("0.01"), False),
        ("2026-09-10", "FREE", Decimal("30000.00"), True),
        ("2026-09-10", "FREE", Decimal("30000.01"), False),
    ],
)
def test_withdraw_allowed_matches_control_table(day, tariff, amount, expected):
    """Граница включительно: сумма, равная остатку, разрешена."""
    assert withdraw_allowed(HISTORY, day, tariff, amount) is expected
