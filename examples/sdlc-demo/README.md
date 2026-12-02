# SDLC demo

Синтетический пример задачи, проведённой через gates продукта. Он не является production-системой и не подтверждает поведение реального API.

## Состав

- `task.json` — манифест, владелец, риск, этап и статусы gates.
- `task-contract.md` — задача, критерии, non-goals и stop conditions.
- `context-pack.md` — минимальный контекст, ограничения и команды.
- `design.md` — решение, альтернативы и rollback.
- `system-card.md` — границы, данные, оценка, oversight и security.
- `autonomy-plan.md` — консервативный `approve`, scope и stop conditions; это документация, не работающая sandbox.
- `autonomy-plan.md` — уровень `approve`, scope, ограничения, approvals и stop conditions.
- `risk-register.md` — риски и контроли.
- `eval-plan.md` — критерии, evidence и ограничения.
- `release-checklist.md` — release readiness.
- `decision-log.md` — журнал решений.
- `learning-record.md` — необязательная запись обучения: почему non-applicable gates стали `waived`, а не `pass`.

## Проверка

```bash
python3 scripts/sdlc.py status examples/sdlc-demo
python3 scripts/sdlc.py check examples/sdlc-demo
```

У каждого статуса `pass` или `waived` есть владелец и evidence. Гейты `implementation`, `verification`, `review` и `release` помечены `waived`, потому что пример не содержит production-кода, не выполняет eval и не делает реальный release; причина указана в `task.json`. Это показывает, как отличить выполненную проверку от сознательного исключения, а не выдаёт шаблон за готовый продукт.

Для новой задачи используйте `python3 scripts/sdlc.py new`.

Вернуться к продукту: [AI SDLC Control Plane](../../docs/sdlc/README.md).
