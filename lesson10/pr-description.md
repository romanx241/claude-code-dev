### 1. Что было сломано или чего не хватало

В `app/backend/wallet/` отсутствовал модуль расчёта и проверки дневного лимита списаний: правила были описаны в спецификации `app/backend/DAILY_LIMIT.md` (разделы 1–4), но в коде проекта не были реализованы.

### 2. Что изменено и почему именно так

* Добавлен модуль `app/backend/wallet/daily_limit.py` с набором чистых функций (согласно разделу 4 `app/backend/DAILY_LIMIT.md`, без обращений к БД и окружению, с использованием `wallet.money.money` для округления до двух знаков):
  * `operation_day(created_at)` — извлекает календарные сутки по метке UTC без учёта часового пояса (`app/backend/DAILY_LIMIT.md`, раздел 1; проверяется тестом `test_operation_day_takes_utc_date_from_created_at`).
  * `daily_spent(operations, day)` — суммирует за указанные сутки только операции типа `WITHDRAW`, игнорируя `TOPUP`, `FEE` и операции других дней (`app/backend/DAILY_LIMIT.md`, раздел 1; проверяется тестом `test_daily_spent_matches_control_table`).
  * `daily_limit(tariff)` — возвращает суточный лимит по тарифу (`150000.00` для `BASIC`, `30000.00` для `FREE`; `app/backend/DAILY_LIMIT.md`, раздел 2; проверяется тестом `test_daily_limit_matches_control_table`).
  * `remaining_limit(operations, day, tariff)` — вычисляет остаток лимита (`лимит − расход`) и возвращает `0.00`, если расход превышает лимит (`app/backend/DAILY_LIMIT.md`, раздел 3; проверяется тестом `test_remaining_limit_matches_control_table`).
  * `withdraw_allowed(operations, day, tariff, amount)` — разрешает списание, если сумма не превышает остаток, включая граничное равенство (`app/backend/DAILY_LIMIT.md`, раздел 3; проверяется тестом `test_withdraw_allowed_matches_control_table`).
* Добавлены модульные тесты `app/backend/tests/daily_limit_test.py` (16 параметризованных и единичных кейсов по контрольным таблицам из разделов 1–3 `app/backend/DAILY_LIMIT.md`).
* Добавлены артефакты передачи задачи: `lesson10/handover.md` и `lesson10/pr-description.md`.

### 3. Чем это проверено

Команда запуска из директории `app/backend` (БД и флаг `WALLET_ALLOW_DESTRUCTIVE_TESTS=1` не требуются согласно `CONTRIBUTING.md`, раздел «Тесты»):

```bash
python -m pytest tests/daily_limit_test.py
```

Результат выполнения:
 ```text
   collected 16 items                                                 

   tests\daily_limit_test.py ................                   [100%]

   ======================= 16 passed in 0.04s ========================
   ```

### 4. Что тестировать

Проверка выполняется без поднятия БД (через вызов функций `wallet.daily_limit` или прогон `pytest tests/daily_limit_test.py`) по контрольной истории операций `HISTORY` из раздела 1 `app/backend/DAILY_LIMIT.md`:

1. **Определение суток по UTC (`operation_day`):**
   * *Шаги:* передать метки `"2026-09-08T00:00:00Z"`, `"2026-09-08T12:04:11Z"`, `"2026-09-08T23:59:59Z"` и `"2026-09-09T00:00:00Z"`.
   * *Ожидаемый результат:* первые три возвращают `"2026-09-08"`, четвёртая — `"2026-09-09"` (`test_operation_day_takes_utc_date_from_created_at`).
2. **Подсчёт расхода за сутки (`daily_spent`):**
   * *Шаги:* передать контрольный список `HISTORY` и поочерёдно даты `"2026-09-08"`, `"2026-09-07"`, `"2026-09-09"`, `"2026-09-10"`.
   * *Ожидаемый результат:* для `"2026-09-08"` сумма равна `Decimal("100000.00")` (учтены только `WITHDRAW` 40 000 и 60 000; `FEE` 600 и `TOPUP` 5 000 не входят в расход); для `"2026-09-07"` — `Decimal("20000.00")`; для `"2026-09-09"` — `Decimal("1000.50")`; для пустых суток `"2026-09-10"` — `Decimal("0.00")` (`test_daily_spent_matches_control_table`).
3. **Лимиты по тарифам (`daily_limit`):**
   * *Шаги:* вызвать `daily_limit("BASIC")` и `daily_limit("FREE")`.
   * *Ожидаемый результат:* `Decimal("150000.00")` и `Decimal("30000.00")` соответственно (`test_daily_limit_matches_control_table`).
4. **Остаток лимита, включая нулевой порог (`remaining_limit`):**
   * *Шаги:* вызвать функцию на контрольной истории `HISTORY` для комбинаций `("2026-09-08", "BASIC")`, `("2026-09-08", "FREE")` и `("2026-09-10", "FREE")`.
   * *Ожидаемый результат:* `Decimal("50000.00")`, `Decimal("0.00")` (расход 100 000 больше лимита 30 000, отрицательный остаток не возвращается) и `Decimal("30000.00")` (`test_remaining_limit_matches_control_table`).
5. **Разрешение списания на границе остатка (`withdraw_allowed`):**
   * *Шаги:* на истории `HISTORY` проверить суммы `0.01`, `50000.00` и `50000.01` для `("2026-09-08", "BASIC")`; сумму `0.01` для `("2026-09-08", "FREE")`; суммы `30000.00` и `30000.01` для `("2026-09-10", "FREE")`.
   * *Ожидаемый результат:* `True` при сумме меньше или строго равной остатку (`0.01`, `50000.00`, `30000.00`); `False` при превышении остатка на одну копейку (`50000.01`, `30000.01`) или при нулевом остатке (`0.01` на тарифе `FREE`) (`test_withdraw_allowed_matches_control_table`).
