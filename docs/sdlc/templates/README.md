# Шаблоны артефактов

Основные шаблоны создаются командой `python3 scripts/sdlc.py new` и могут заполняться вручную. `learning-record.md` создаётся командой `python3 scripts/sdlc.py learn`; `incident-report.md` добавляется при инциденте. Оба не входят в обязательный workspace. Плейсхолдеры вида `{{id}}` заменяются при создании.

- [task-contract.md](task-contract.md) — задача, пользователи, критерии, non-goals, план и stop conditions.
- [context-pack.md](context-pack.md) — минимальный контекст, ограничения, команды и триггеры обновления.
- [design.md](design.md) — контекст, решение, альтернативы, риски и rollback.
- [system-card.md](system-card.md) — компактная карточка системы для gates.
- [risk-register.md](risk-register.md) — риски, контроли, evidence и владельцы.
- [eval-plan.md](eval-plan.md) — критерии, evidence, результаты и ограничения.
- [release-checklist.md](release-checklist.md) — task-level проверки, rollback и владелец; политики release остаются в профильных документах.
- [decision-log.md](decision-log.md) — журнал решений и компромиссов.
- [learning-record.md](learning-record.md) — запись обучения: trigger, evidence, lesson, target и проверка; создаётся по необходимости.
- [task-brief.md](task-brief.md) — brief для implementer-субагента: контекст, границы, критерии и stop conditions.
- [review-package.md](review-package.md) — пакет для независимого review: diff, tests, фокус и ограничения.
- [incident-report.md](incident-report.md) — инцидент, containment, root cause и follow-up; используется по необходимости.

Шаблон не является доказательством. Gate закрывается только заполненным evidence, которое можно воспроизвести.
