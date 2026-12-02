# Self-review: модуль дневного лимита

## Мои замечания

1. **[Граница]** `app/backend/tests/daily_limit_test.py:47` — Тест `test_operation_day_takes_utc_date_from_created_at` проверяет внутреннюю деталь реализации (`created_at[:10]`) изолированно, хотя поведение суточных границ (`23:59:59Z` и `00:00:00Z`, включая операцию на `2026-09-08T23:59:59Z` в строке 25) уже покрыто через публичный контракт `daily_spent` в `test_daily_spent_matches_control_table` (строки 33–47).
2. **[Корректность]** `app/backend/wallet/daily_limit.py:41` (и `app/backend/tests/daily_limit_test.py:60-67`) — В тесте `test_daily_limit_matches_control_table` отсутствует проверка исключения `KeyError` при передаче неизвестного тарифа, хотя это поведение явно задокументировано в docstring (`daily_limit.py:40`). Если заменить `DAILY_LIMITS[tariff]` на `DAILY_LIMITS.get(tariff, ZERO)`, ни один тест не упадёт.
3. **[Читаемость]** `app/backend/wallet/daily_limit.py:46` — Локальная переменная `left` хранит промежуточный необрезанный результат `daily_limit - daily_spent` (который может быть отрицательным, прежде чем обрежется на строке 48 через `max(left, ZERO)`). Имя `left` («осталось») вводит в заблуждение, так как по спецификации `DAILY_LIMIT.md` остаток не бывает меньше нуля; понятнее переименовать переменную в `raw_remaining` или `unclamped_remaining`.
  
## Замечания агента

1. `app/backend/tests/daily_limit_test.py:60-66` — Отсутствует тест на `KeyError` для неизвестного тарифа, хотя `daily_limit.py:40` явно документирует это поведение; замена `DAILY_LIMITS[tariff]` на `.get(tariff, ZERO)` пройдёт незамеченной.
2. `app/backend/wallet/daily_limit.py:35, 48, 52` — Вызовы `money()` применяются только к уже квантованным значениям (все суммы в `HISTORY` и параметрах `withdraw_allowed` имеют два знака), поэтому удаление `money()` в любой из этих строк не сломает тесты; предлагается добавить тест с неквантованной суммой (например, `Decimal("100.505")`).
3. `app/backend/wallet/daily_limit.py:24` — Функция `operation_day` берёт срез `created_at[:10]` без валидации UTC-формата и молча вернёт некорректную строку при передаче даты в другом формате.
   - **Статус:** **отклонено** — По спецификации `app/backend/DAILY_LIMIT.md` (раздел 1, строки 31–33) и постановке `lesson02/task-brief.md` (раздел «Граница» → «Чего задача не делает совсем»), модуль работает как чистая функция с метками времени в фиксированном UTC-формате `YYYY-MM-DDTHH:MM:SSZ` и не учитывает часовые пояса пользователя; валидация и парсинг произвольных форматов дат выходят за границы задачи.
4. `app/backend/wallet/daily_limit.py:46` — Переменная `left` хранит необрезанный остаток до `max(left, ZERO)` на строке 48; имя `left` двусмысленно.

tests\daily_limit_test.py ................                                [100%]

   - **Закрыто коммитом:** `c62c311` (`refactor(wallet): rename left to raw_remaining in remaining_limit`)
   - **Прогон тестов:** `============================== 16 passed in 0.05s ==============================`



