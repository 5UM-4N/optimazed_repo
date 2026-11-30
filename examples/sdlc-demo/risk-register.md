# Risk register: Проверка длины входного значения

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Risks

| ID | Risk | Impact | Likelihood | Control | Evidence | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-001 | Клиентская проверка обходится | Medium | Medium | Серверная проверка после `strip()` | n/a: синтетический пример | demo-owner | planned |
| R-002 | Неоднозначная Unicode-длина | Low | Medium | Явно выбрать code points и покрыть тестами | design.md | demo-owner | planned |
| R-003 | Новый отказ ломает клиентов | Medium | Low | Код ошибки, документация, staged rollout | release-checklist.md | demo-owner | planned |

## Open questions

- Нужно ли отдельное ограничение для конкретных языков или письменностей? В текущем scope нет.
