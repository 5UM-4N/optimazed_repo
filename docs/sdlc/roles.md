# Роли, skills и автономность

Роль отвечает за решение и evidence, а не за «написать побольше». Один человек или агент может совмещать роли в небольшой задаче, но высокорисковые решения требуют независимой проверки.

## Роли

| Роль | Решение | Артефакты | Ограничения |
|---|---|---|---|
| Product owner | Зачем нужна система и что вне scope | task contract | Не утверждает security/legal без специалиста |
| Architect | Какое решение и какие trade-offs | design, system card | Не расширяет permissions молча |
| Implementer | Как внести минимальный diff | code, decision log | Не меняет несвязанные файлы |
| Verifier | Доказано ли соответствие критериям | eval plan, verification notes | Не редактирует проверяемый код |
| Security reviewer | Какие угрозы и остаточный риск | risk register, findings | Не заменяет профильный аудит |
| Release owner | Готово ли к rollout и откату | release checklist | Не выпускает с открытым критичным риском |
| Incident owner | Как остановить, локализовать и восстановить | [incident report](templates/incident-report.md), postmortem | Не скрывает инцидент |
| Knowledge curator | Актуально ли guidance и нет ли дублей | docs, maintenance, [learning record](templates/learning-record.md) | Не переписывает историю без даты |

## Skills

| Skill | Когда использовать | Результат |
|---|---|---|
| [sdlc-intake](../../.opencode/skills/sdlc-intake/SKILL.md) | Новый запрос, тикет или неясная задача | Task contract, риск, открытые вопросы |
| [sdlc-verify](../../.opencode/skills/sdlc-verify/SKILL.md) | Нужно доказать соответствие критериям | Verification notes и evidence |
| [sdlc-release](../../.opencode/skills/sdlc-release/SKILL.md) | Перед rollout или передачей | Release readiness и открытые риски |
| [code-change](../../.opencode/skills/code-change/SKILL.md) | Bounded изменение кода | Минимальный diff и проверки |
| [secure-review](../../.opencode/skills/secure-review/SKILL.md) | Security-sensitive diff | Findings без редактирования |
| [knowledge-curation](../../.opencode/skills/knowledge-curation/SKILL.md) | Новая документация или обновление | Размещение без дублей |
| [legal-intake](../../.opencode/skills/legal-intake/SKILL.md) | Нужны вопросы юристу | Intake без юридических выводов |

Skill не заменяет роль. Если skill возвращает рекомендацию, решение и evidence остаются за владельцем роли.

## Уровни автономности

| Уровень | Что разрешено | Когда |
|---|---|---|
| `suggest` | Только предложение, без изменений | Неясная задача, high-risk, незнакомый репозиторий |
| `approve` | Подготовить diff, ждать подтверждения | Изменения кода, конфигурации, публикации |
| `act-with-audit` | Действовать в ограниченном scope с логом | Повторяемая задача с тестами и rollback |
| `autonomous` | Полный цикл в sandbox | Низкий риск, изолированная среда, есть kill switch |

Повышайте автономность только после успешных прогонов и проверки, что ограничения работают. High-risk решение не становится low-risk от того, что агент уверен в ответе. Для каждой SDLC-задачи фиксируйте конкретный runtime contract в [autonomy plan](templates/autonomy-plan.md): уровень, tools/actions, scope, budgets, approval points, stop conditions, kill switch и audit.

Детальная процедура управления автономными агентами: [автономные агенты](../ai-engineering/autonomous-agents.md). Структуру policy валидирует `scripts/sdlc.py`, но enforcement budgets и permissions должен выполнять harness/runtime.

## Stop conditions

Канонический список условий остановки находится в [жизненном цикле](lifecycle.md#правила-остановки). Не дублируйте его здесь: при изменении правил обновляйте один источник.

## Release reviewer

Для независимой проверки readiness используйте read-only агента [sdlc-release-reviewer](../../.opencode/agents/sdlc-release-reviewer.md). Он не редактирует файлы и не выполняет shell; его задача — проверить gates, evidence и остаточные риски.

Связанные материалы: [жизненный цикл](lifecycle.md), [слабости ИИ](weaknesses.md), [шаблоны](templates/README.md).
