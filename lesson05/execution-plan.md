**План**

**Шаги**
1. Создать `app/backend/wallet/daily_limit.py`: docstring модуля, `from __future__ import annotations`, импорт `Decimal` и `money` из `wallet.money`, константы `DAILY_LIMITS = {"BASIC": Decimal("150000.00"), "FREE": Decimal("30000.00")}` и `ZERO = Decimal("0.00")`.
2. Реализовать `operation_day(created_at: str) -> str` — вернуть первые 10 символов метки UTC (`"2026-09-08T12:04:11Z"` → `"2026-09-08"`).
3. Реализовать `daily_spent(operations, day: str) -> Decimal` — сумма `money(op["amount"])` только по операциям с `type == "WITHDRAW"` и `operation_day(op["created_at"]) == day`; пустой результат — `ZERO`.
4. Реализовать `daily_limit(tariff: str) -> Decimal` — вернуть значение из `DAILY_LIMITS`; неизвестный тариф — `KeyError` (регистр важен, `"basic"` не равно `"BASIC"`).
5. Реализовать `remaining_limit(operations, day: str, tariff: str) -> Decimal` — `max(daily_limit(tariff) - daily_spent(operations, day), ZERO)`, результат через `money()`.
6. Реализовать `withdraw_allowed(operations, day: str, tariff: str, amount) -> bool` — `money(amount) <= remaining_limit(operations, day, tariff)`; баланс кошелька и лимит одной операции не проверять.
7. Создать `app/backend/tests/daily_limit_test.py`: константа `OPERATIONS` — история из раздела 1 спецификации (шесть операций с `operation_id`, `type`, `amount`, `created_at`), суммы как строки `"400.00"`, чтобы не заводить `float`.
8. Добавить тесты daily_spent на четыре суток: 2026-09-08 → Decimal("100000.00"), 2026-09-07 → Decimal("20000.00"), 2026-09-09 → Decimal("1000.50"), 2026-09-10 → Decimal("0.00").
9. Добавить тесты `daily_limit` на `BASIC` → `Decimal("150000.00")` и `FREE` → `Decimal("30000.00")`.
10. Добавить тесты `remaining_limit` и `withdraw_allowed` на шесть строк раздела 3: `BASIC` 50 000,00 → `True`, `BASIC` 50 000,01 → `False`, `FREE` 0,01 при расходе 100 000,00 → остаток `0.00` и `False`, `FREE` 30 000,00 на пустых сутках → `True`, `FREE` 30 000,01 → `False`.
11. Добавить тест `operation_day` на граничные метки `00:00:00Z` и `23:59:59Z` и тест, что результат — `Decimal`, а не `float`.

**Проверка**
1. Импорт из `app/backend`: `python3 -c "import sys; sys.path.insert(0,'.'); import wallet.daily_limit"` — без ошибок.
2. Прогон только новых тестов: `python3 -m pytest tests/daily_limit_test.py -v` из `app/backend` — все passed, skipped 0.
3. Проверить, что в модуле нет импортов `db`, `config`, `os`, `datetime` и обращений к окружению: `grep_search` по `daily_limit.py`.
