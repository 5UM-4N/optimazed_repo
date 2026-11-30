# Автоматизация проекта

Автоматизация запускает детерминированные проверки и собирает отчёт для человека. Она не принимает продуктовых, security, legal или release-решений вместо человека.

## Что автоматизировано

- проверка Markdown, ссылок, якорей и структуры;
- проверка SDLC-артефактов и gates;
- сравнение fingerprints с review baseline;
- unit tests;
- локальная repo map;
- inventory prompt/config-файлов;
- сводный отчёт `reports/status.md`.

## Что остаётся человеку

- review findings и оценка их серьёзности;
- принятие остаточного риска;
- legal/compliance review;
- утверждение release/rollout для high-risk изменений;
- продуктовые решения и приоритеты roadmap;
- проверка, что автоматический `pass` не скрывает содержательную проблему.

Автоматика делает пробелы видимыми, но не заменяет judgement.

## Локальный запуск

```bash
python3 scripts/automate.py
python3 scripts/automate.py --write reports/status.md
python3 scripts/automate.py --json
```

`--write` создаёт Markdown-отчёт. Каталог `reports/` не коммитится. `--json` печатает machine-readable результат. Exit code `0` означает, что автоматические проверки прошли; `1` — есть failed check или отчёт не записан.

## CI

Workflow `Project automation` запускается еженедельно и вручную:

- выполняет `python3 scripts/automate.py --write reports/status.md`;
- публикует отчёт в job summary;
- загружает `reports/status.md` как artifact;
- завершает job с ошибкой, если автоматическая проверка не прошла.

Человек смотрит summary/artifact, разбирает `Human review queue` и принимает решение. Отдельный issue не создаётся, чтобы не засорять трекер при повторяющихся сбоях.

## Структура отчёта

- **Automated checks** — pass/fail и время выполнения.
- **Repository map** — файлы, языки, tests, docs.
- **Human review queue** — открытые gates, изменения источников, compliance/legal, release approval, открытые пункты roadmap.
- **Command output** — фактический вывод проверок для диагностики.

Скрипт передаёт дочерним процессам только базовые runtime-переменные, не credentials провайдера. Но stdout/stderr проверок — недоверенные данные: ошибка или тест может вывести приватное содержимое. Перед публикацией отчёта вне CI просмотрите его; не добавляйте персональные данные и секреты в тестовый вывод.

## Как добавить проверку

1. Добавьте команду в `CHECKS` внутри `scripts/automate.py` (или в список `checks` в `main`).
2. Убедитесь, что команда детерминирована, не требует сети и не меняет файлы.
3. Для структурированного результата используйте `--json` и добавьте parser в `collect_human_items`.
4. Обновите этот документ и `README`.
5. Проверьте `python3 scripts/automate.py --write reports/status.md`.

## Ограничения

- Автоматика не запускает sync внешних источников и не делает сетевых запросов.
- Она не редактирует код, skills, permissions или CI.
- Она не подтверждает безопасность, качество или legal compliance.
- Отчёт не коммитится по умолчанию. Он не гарантированно очищен от секретов, если сами проверки выводят их; просмотрите его перед публикацией.
- `pending_review` источников и открытые roadmap-пункты могут быть в human queue при общем `PASS`; это нормально.

Связанные материалы: [AI SDLC Control Plane](sdlc/README.md), [качество](QUALITY.md), [поддержка актуальности](MAINTENANCE.md), [subagent workflow](agent-engineering/subagent-workflow.md).
