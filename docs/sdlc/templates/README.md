# Шаблоны артефактов

Основные шаблоны, включая `autonomy-plan.md`, создаются командой `python3 scripts/sdlc.py init` (`new` — совместимый псевдоним) и могут заполняться вручную. `learning-record.md` создаётся командой `python3 scripts/sdlc.py learn`; `incident-report.md` добавляется при инциденте. `task-brief.md` и `review-package.md` копируются вручную по необходимости.

Плейсхолдеры вида `{{id}}` заменяются при создании через `new` или `learn`. При ручном копировании замените их самостоятельно: `check` отклоняет незаменённые `{{...}}` в артефактах.

- [task-contract.md](task-contract.md) — задача, пользователи, критерии, non-goals, план и stop conditions.
- [context-pack.md](context-pack.md) — минимальный контекст, ограничения, команды и триггеры обновления.
- [design.md](design.md) — контекст, решение, альтернативы, риски и rollback.
- [system-card.md](system-card.md) — компактная карточка системы для gates.
- [autonomy-plan.md](autonomy-plan.md) — уровень автономности, scope, лимиты, approvals и kill switch.
- [risk-register.md](risk-register.md) — риски, контроли, evidence и владельцы.
- [eval-plan.md](eval-plan.md) — критерии, evidence, результаты и ограничения.
- [release-checklist.md](release-checklist.md) — task-level проверки, rollback и владелец; политики release остаются в профильных документах.
- [decision-log.md](decision-log.md) — журнал решений и компромиссов.
- [learning-record.md](learning-record.md) — запись обучения: trigger, evidence, lesson, target и проверка; создаётся по необходимости.
- [task-brief.md](task-brief.md) — brief для implementer-субагента: контекст, границы, критерии и stop conditions.
- [review-package.md](review-package.md) — пакет для независимого review: diff, tests, фокус и ограничения.
- [skill-eval-case.md](skill-eval-case.md) — сценарий оценки skill при фиксированных условиях; behavioral results требуют реального прогона и human review.
- [incident-report.md](incident-report.md) — инцидент, containment, root cause и follow-up; используется по необходимости.

Шаблон не является доказательством. Gate закрывается только заполненным evidence, которое можно воспроизвести.
