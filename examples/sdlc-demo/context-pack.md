# Context pack: Проверка длины входного значения

- ID: sdlc-demo
- Owner: demo-owner
- Date: 2026-11-30

## Task

Серверная проверка длины имени пользователя в API: 1–80 Unicode code points, код ошибки `invalid_name_length`.

## Relevant context

- `task-contract.md`, `design.md`, `risk-register.md`, `eval-plan.md`.
- Внешние источники не используются; пример синтетический.

## Constraints

- Проверка на сервере, не только на клиенте.
- Длина в Unicode code points.
- Значение не логируется.
- Не менять формат хранения.

## Commands

- `python3 scripts/sdlc.py check examples/sdlc-demo`

## Out of scope

- Реализация production API.
- Оценка качества имени.
- Миграция данных.

## Refresh triggers

- Изменение semantics длины, API-контракта или политики логирования.
