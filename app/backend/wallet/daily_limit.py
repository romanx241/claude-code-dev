"""Дневной лимит списаний: правила из DAILY_LIMIT.md.

Модуль — чистые функции: на вход список операций, сутки и тариф, на выход
`str`, `Decimal` или `bool`. В базу не ходит, окружение не читает, часовой
пояс пользователя не учитывает — сутки операции берутся по метке UTC.
Баланс кошелька и лимит одной операции здесь не проверяются.
"""
from __future__ import annotations

from decimal import Decimal

from wallet.money import money

DAILY_LIMITS = {
    "BASIC": Decimal("150000.00"),
    "FREE": Decimal("30000.00"),
}

ZERO = Decimal("0.00")


def operation_day(created_at: str) -> str:
    """Сутки операции по метке UTC: `2026-09-08T12:04:11Z` → `2026-09-08`."""
    return created_at[:10]


def daily_spent(operations, day: str) -> Decimal:
    """Расход за сутки: сумма только списаний `WITHDRAW` этого дня."""
    total = ZERO
    for op in operations:
        if op["type"] != "WITHDRAW":
            continue
        if operation_day(op["created_at"]) != day:
            continue
        total += money(op["amount"])
    return money(total)


def daily_limit(tariff: str) -> Decimal:
    """Лимит суток по тарифу; неизвестный тариф — `KeyError`."""
    return DAILY_LIMITS[tariff]


def remaining_limit(operations, day: str, tariff: str) -> Decimal:
    """Остаток суток: лимит минус расход, но не меньше нуля."""
    left = daily_limit(tariff) - daily_spent(operations, day)
    return money(max(left, ZERO))


def withdraw_allowed(operations, day: str, tariff: str, amount) -> bool:
    """Списание разрешено, если сумма не больше остатка (граница включительно)."""
    return money(amount) <= remaining_limit(operations, day, tariff)
