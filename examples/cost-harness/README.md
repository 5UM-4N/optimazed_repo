# Cost harness: tokens, время и retry

Разбор записанных прогонов агента без цен и валют: сколько токенов, времени и повторов ушло на задачи. Скрипт работает офлайн, читает JSONL и не вызывает моделей.

Слово «cost» здесь означает ресурсы, а не деньги. Тарифы и цены намеренно не используются: они меняются и зависят от провайдера.

## Запуск

```bash
python3 examples/cost-harness/harness.py
python3 examples/cost-harness/harness.py --json
python3 examples/cost-harness/harness.py runs.jsonl --fail-under-success 0.9
```

Фактический результат на `runs.jsonl`:

```text
Tasks: 5  attempts: 6  retries: 1  retried tasks: 1
Success: 4/5 (0.80)  failed attempts: 2
Tokens: 6650 (prompt 5800, completion 850)  avg per task: 1330.00
Time: 3900.0 ms  avg per attempt: 650.0 ms
No prices or currency are computed.
```

`--fail-under-success RATE` возвращает exit 1, если доля успешных задач ниже порога. Некорректный файл или аргумент дают exit 2.

## Формат записи

Одна строка JSONL — одна попытка:

```json
{"run_id": "r1", "task_id": "task-1", "attempt": 1, "status": "failed", "prompt_tokens": 800, "completion_tokens": 100, "duration_ms": 500}
```

- `run_id` — уникальный идентификатор попытки.
- `task_id` — задача; попытки нумеруются с 1 без пропусков.
- `status` — `ok` или `failed`.
- `prompt_tokens`, `completion_tokens` — целые неотрицательные числа.
- `duration_ms` — неотрицательное время попытки.

Успех задачи определяется последней попыткой. `retries = attempts - tasks`, то есть каждый повтор сверх первой попытки.

## Что считается

- задачи, попытки, повторы и задачи с повторами;
- успешные и проваленные задачи, failed attempts и success rate;
- prompt, completion и total tokens, среднее на задачу;
- суммарное и среднее время попытки.

Отчёт не содержит денег, тарифов и валют. Проверка в тестах явно запрещает ценовые поля и символы валют.

## Ограничения

- Вход — уже записанные traces; harness не перехватывает реальные вызовы и не считает токены сам.
- Время берётся из поля `duration_ms`, а не измеряется заново; часы разных машин могут быть несопоставимы.
- Нет разбивки по фазам, кэшу, reasoning-токенам и стоимости; это следующий уровень детализации.
- Нет статистической значимости: несколько прогонов не доказывают различие конфигураций.
- Формат намеренно строгий; для реальных логов нужен адаптер, а не ослабление проверок.

## Проверка

```bash
python3 -m unittest tests.test_cost_harness -v
```

Связанные материалы: [харнесы и стоимость](../../docs/agent-engineering/harnesses-and-costs.md).

Вернуться к продукту: [AI SDLC Control Plane](../../docs/sdlc/README.md).
