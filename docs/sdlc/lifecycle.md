# Жизненный цикл AI-разработки

Процесс от запроса до эксплуатации. Этапы 0–7 имеют вход, артефакт, gate и evidence; этапы 8–9 дают evidence и цикл обучения без отдельного gate. Если этап нельзя проверить, он остаётся `pending`, даже если агент считает работу завершённой.

## Обзор

| Этап | Цель | Основной артефакт | Gate |
|---|---|---|---|
| 0. Intake | Понять запрос и границы | task-contract | intake |
| 1. Discovery | Собрать факты, ограничения и baseline | task-contract, context-pack, decision-log | — (уточняет intake) |
| 2. Design | Выбрать решение и описать риски | design, system-card | design |
| 3. Plan | Разбить работу и определить stop conditions | task-contract, context-pack | plan |
| 4. Implementation | Внести минимальный проверяемый diff | diff/commit, decision-log | implementation |
| 5. Verification | Доказать соответствие критериям | eval-plan | verification |
| 6. Review | Проверить код, безопасность и privacy независимо | risk-register, review notes | review |
| 7. Release | Подготовить rollout, rollback и владельца | release-checklist | release |
| 8. Operate | Наблюдать качество, drift, latency и стоимость | monitoring notes | — |
| 9. Learn | Разобрать инциденты и обновить guidance | postmortem, decision-log | — |

## 0. Intake

**Вход:** запрос пользователя, тикет или инцидент.

**Действия:**

1. Сформулируйте пользовательскую задачу и ожидаемый результат.
2. Определите пользователей, затронутых лиц и владельца решения.
3. Зафиксируйте non-goals и что не будет автоматизировано.
4. Оцените риск: `low`, `medium`, `high`. Для `high` нужен human approval.
5. Отделите известные факты от assumptions и открытых вопросов.

**Выход:** `task-contract.md` с goal, users, acceptance criteria, non-goals, risks и stop conditions.

**Gate intake:** задача, границы, критерии и владелец зафиксированы. Evidence — заполненный task contract.

## 1. Discovery

**Вход:** task contract.

**Действия:**

1. Найдите существующие решения, документацию и ограничения в репозитории.
2. Проверьте baseline без ИИ: правило, поиск, workflow или ручной процесс.
3. Соберите данные о качестве, доступности, privacy, лицензиях и стоимости ошибки.
4. Определите, какие факты нужно проверить у первоисточника.
5. Запишите решения и отвергнутые варианты в decision log.

**Выход:** обновлённые task contract, context pack и decision log.

**Провал:** если ценность не доказана или baseline достаточен, остановите работу и верните решение.

## 2. Design

**Вход:** task contract и результаты discovery.

**Действия:**

1. Опишите контекст, выбранное решение и альтернативы.
2. Определите компоненты: модель, retrieval, tools, данные, permissions.
3. Нарисуйте trust boundaries и data flows.
4. Опишите fallback, отказ и rollback.
5. Заполните system card и `autonomy-plan.md`: назначение, данные, eval, разрешённые действия, scope, бюджеты, approval points и kill switch.

**Выход:** `design.md`, `system-card.md`, `autonomy-plan.md` и структурированный `autonomy` policy в `task.json`.

**Gate design:** решение, альтернативы, риски и rollback описаны; system card и autonomy plan заполнены, неизвестное отмечено. Скрипт проверяет структуру policy, не enforcement runtime-бюджетов.

## 3. Plan

**Вход:** design.

**Действия:**

1. Разбейте работу на небольшие проверяемые шаги.
2. Для каждого шага задайте критерий pass/fail.
3. Определите, какие проверки и approvals нужны.
4. Задайте stop conditions: когда агент обязан остановиться и спросить.
5. Ограничьте scope и не добавляйте «полезные» изменения без критерия.

**Выход:** раздел Plan и Stop conditions в task contract; обновлённый context pack.

**Gate plan:** шаги, критерии, владельцы и stop conditions определены.

## 4. Implementation

**Вход:** утверждённый план.

**Действия:**

1. Для субагента подготовьте [task brief](templates/task-brief.md) с границами и критериями.
2. Внесите минимальный diff, достаточный для критериев.
3. Не меняйте несвязанные файлы и не расширяйте permissions.
4. Сохраняйте решения и компромиссы в decision log.
5. После неудачной попытки остановитесь, пересмотрите гипотезу и diff.
6. Запускайте узкие проверки по мере изменения.

**Выход:** diff/commit, заметки о проверках.

**Gate implementation:** изменение ограничено, воспроизводимо и не содержит секретов или локальных путей.

## 5. Verification

**Вход:** реализованный diff.

**Действия:**

1. Проверьте каждый acceptance criterion отдельно.
2. Запустите тесты, eval, статические проверки и security-проверки.
3. Для subjective-критериев используйте rubric и независимого проверяющего.
4. Зафиксируйте команды, результаты, версии и ограничения.
5. Отдельно проверьте негативные и граничные случаи.

**Выход:** `eval-plan.md` с criteria, evidence и results.

**Gate verification:** evidence воспроизводится; failures и ограничения перечислены; нет подмены пользовательского результата proxy-метрикой.

## 6. Review

**Вход:** diff и результаты verification.

**Действия:**

1. Подготовьте [review package](templates/review-package.md) с brief, diff, tests и ограничениями.
2. Проведите независимый code review.
3. Проверьте security: permissions, secrets, injection, supply chain, egress.
4. Проверьте privacy: данные, retention, logs, tenant isolation.
5. Проверьте, что риски и остаточный риск приняты владельцем.
6. Для high-risk решений привлеките профильного специалиста.

**Выход:** `risk-register.md` и review notes.

**Gate review:** findings обработаны; остаточный риск имеет владельца и срок пересмотра; критичные риски не скрыты.

## 7. Release

**Вход:** проверенный diff и risk register.

**Действия:**

1. Проверьте release checklist: тесты, rollback, мониторинг, on-call.
2. Определите rollout: canary, limited или full.
3. Подготовьте rollback и kill switch.
4. Назначьте владельца и канал эскалации.
5. Убедитесь, что legal/compliance вопросы с высоким риском не остаются без ответа.

**Выход:** `release-checklist.md`.

**Gate release:** предыдущие gates закрыты; rollback и мониторинг проверены; владелец готов. Для high-risk задача должна содержать human approver и evidence approval в `task.json`; runtime должен enforce-ить declared policy.

## 8. Operate

**Действия:**

1. Наблюдайте качество, drift, latency, ошибки и стоимость.
2. Следите за override rate и human review.
3. Реагируйте на инциденты по runbook и заполняйте [incident report](templates/incident-report.md).
4. Обновляйте модель, prompt, индекс и конфигурацию только через повторную оценку.

**Evidence:** monitoring notes, incident reports, измерения.

## 9. Learn

**Действия:**

1. Проведите postmortem без поиска виноватых.
2. Создайте [learning record](templates/learning-record.md) командой `python3 scripts/sdlc.py learn <task-dir>`, если есть повторяемый урок.
3. Обновите guidance, eval set, skill или шаблон в минимальном подходящем месте.
4. Удалите устаревшие данные вместо сохранения рядом с актуальными.
5. Проверьте, не стал ли контроль формальным.

**Evidence:** postmortem, decision log, learning record, обновлённые документы.

Правила выбора, когда учиться и когда нет, описаны в [самообучении агентов](../agent-engineering/self-learning.md).

## Правила остановки

Остановитесь и запросите решение, если:

- нужно удалить или перезаписать пользовательские данные;
- требуется необратимое действие, публикация или production-доступ;
- нужен новый credential или расширение permissions;
- критерии приёмки противоречат друг другу;
- high-risk решение не имеет владельца или профильного review;
- evidence нельзя воспроизвести.

## Связанные материалы

- [Слабости ИИ и контроли](weaknesses.md).
- [Роли и skills](roles.md).
- [Шаблоны](templates/README.md).
- [Пример](../../examples/sdlc-demo/README.md).
