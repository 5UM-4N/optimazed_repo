# Decision log: Проверка длины входного значения

- ID: sdlc-demo
- Owner: demo-owner
- Date: 2026-11-30

## Decisions

| Date | Decision | Rationale | Owner | Evidence |
|---|---|---|---|---|
| 2026-11-30 | Проверять длину на сервере | Клиентскую проверку можно обойти | demo-owner | design.md |
| 2026-11-30 | Считать длину в Unicode code points | Предсказуемо для пользователя | demo-owner | design.md |
| 2026-11-30 | Вернуть код `invalid_name_length` | Стабильный контракт для клиентов | demo-owner | task-contract.md |
| 2026-11-30 | Не использовать ML | Задача детерминированная | demo-owner | system-card.md |
