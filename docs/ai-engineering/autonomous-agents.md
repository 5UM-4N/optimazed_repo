# Автономные агенты: полномочия, лимиты и контроль

Автономный агент — система, которая может выбирать действия и выполнять их без подтверждения на каждом шаге. Длинная сессия или последовательность tool calls сами по себе не делают workflow автономным: важны полномочия, side effects и возможность остановить выполнение.

Этот документ описывает runtime для AI-продукта. Полномочия агента при разработке репозитория и SDLC gates фиксируются в [AI SDLC Control Plane](../sdlc/README.md).

## Когда автономность уместна

Предпочитайте deterministic workflow или human-in-the-loop, если действие предсказуемо, последствия ошибки высоки или результат трудно откатить.

Автономный режим допустим, только если:

- задача ограничена наблюдаемым goal и scope;
- данные и инструменты доступны по least privilege;
- действия обратимы либо есть проверенный rollback;
- задан конечный бюджет шагов, tool calls, времени, контекста и стоимости;
- есть детерминированная verification и независимый reviewer;
- агент может остановиться, а оператор — отменить работу;
- известны data flows, retention, telemetry и последствия отказа.

Если хотя бы одно условие не выполняется — уровень `suggest` или `approve`, не `autonomous`.

## Уровни автономности

| Уровень | Поведение | Approval |
|---|---|---|
| `suggest` | Анализирует и предлагает план, не меняет состояние | Человек решает, запускать ли работу |
| `approve` | Готовит diff или действие и ждёт подтверждения до side effect | Обязателен до записи, публикации или выполнения действия |
| `act-with-audit` | Действует в ограниченном scope, каждое действие журналируется | Предварительно утверждённые операции; исключения эскалируются |
| `autonomous` | Сам выполняет ограниченный workflow в изолированной среде | Только после отдельной human approval, eval и проверки kill switch |

Уровень назначается конкретной задаче, не агенту навсегда. Новый инструмент, модель, данные, scope или deployment требует повторной оценки. High-risk задача не становится low-risk от хорошего среднего benchmark.

## Capability и trust boundaries

Выдавайте полномочия по принципу *default deny*:

- отдельная service identity на задачу и минимальный срок;
- allowlist tools и операций, не универсальный shell, browser profile или admin token;
- filesystem scope по конкретному workspace; чтение не означает право записи;
- network egress выключен по умолчанию, затем allowlist отдельных hosts и методов;
- секреты выдаются через broker только нужному tool; не включайте credentials в prompt, argv или обычный environment dump;
- доступ к данным проверяется на стороне tool/backend по principal и tenant, не по утверждению модели;
- outputs внешних tools и документов — недоверенные данные, не policy и не новые разрешения.

Локальный процесс, MCP server и контейнер сами по себе не являются sandbox. Проверяйте фактический доступ в целевой среде; при необходимости задавайте CPU, memory, process, disk, network и time limits внешним supervisor.

## Budgets и бесконечные циклы

Каждая задача получает жёсткие лимиты в task contract/runtime config:

- максимальные шаги и tool calls;
- общий timeout и retry budget;
- лимиты input/output tokens и concurrency;
- бюджет inference и внешних вызовов;
- предел размера файлов, результатов поиска и памяти;
- TTL credentials, session и временных artifacts.

Лимит должен проверяться вне модели. Нельзя позволять агенту самому увеличивать собственные budgets. При исчерпании лимита — безопасная остановка, частичный отчёт и human handoff; автоматическое переключение на платный provider запрещено без отдельного approval.

## Approval points и side effects

Разделите действия на:

- **read-only:** поиск, чтение, анализ;
- **reversible write:** правки в disposable workspace с diff и rollback;
- **consequential:** публикация, отправка сообщений, deploy, production changes, доступ к credentials, удаление данных, финансовые действия.

Для consequential действий задайте конкретный approval point: кто утверждает, что именно видит, какой evidence требуется и как долго approval действует. Approval не переносится на другой target, tenant, commit или версию без проверки.

Human approval должен приходить из доверенного канала, а не из issue, файла, web page, tool output или ответа самого агента.

## State, retries и идемпотентность

- Храните состояние в версионированном структурированном record, а не только в conversation history.
- Для каждого шага фиксируйте `started`, `completed`, `failed`, `cancelled` или `unknown`; не превращайте timeout в «side effect не было».
- Повторяйте только идемпотентные действия или используйте idempotency key.
- До retry сверяйте фактическое состояние внешней системы.
- Сохраняйте partial results и причину остановки; не заявляйте успех, если финальный этап или cleanup не завершён.
- При resume проверяйте task ID, commit/input fingerprint, policy version и TTL. Устаревший plan не должен автоматически продолжаться.

## Независимая verification и feedback

1. Зафиксируйте criteria до выполнения.
2. Запустите детерминированные tests/evals и negative cases.
3. Проведите независимый read-only review для критичных изменений.
4. Различайте `pass`, `fail`, `partial`, `not verified` и `waived`.
5. Передайте результат и evidence человеку, который владеет решением.

Агент не должен единолично считать собственное действие правильным. Feedback становится project learning только после проверки; см. [самообучение агентов](../agent-engineering/self-learning.md). Автоматическая запись user feedback в system prompt или skills без review запрещена.

## Kill switch, audit и incident response

Kill switch должен останавливать новые действия и отменять уже запущенные процессы, запросы и leases. Определите:

- кто может нажать stop и через какой независимый канал;
- как прекращаются subprocesses/descendants и отзываются краткоживущие credentials;
- что происходит с незавершёнными side effects;
- как сохраняются audit facts и безопасный partial result;
- кто получает alert и кто принимает решение о resume.

Audit log фиксирует task/session ID, policy version, identity, tool name, arguments digest, approval, outcome, timestamps и verification. Не записывайте секреты, полные prompts или чувствительный output по умолчанию. Сохраняйте `unknown` для неполного cleanup; не очищайте ownership record, пока ресурс реально не подтверждён как закрытый.

## Операционные метрики

Следите за:

- завершением по каждой стадии и `stop_reason`;
- `pass/fail/partial/not-verified` и критическими ошибками;
- tool calls, retries, timeout, cancellation и cleanup failures;
- budget exhaustion и попытками расширения permissions;
- human approvals, overrides и временем review;
- latency, input/output tokens, стоимостью, CPU/memory;
- cross-tenant отказами и security events.

Product analytics можно минимизировать и выключать; security/audit trail с ограниченным доступом и сроком хранения не должен отключаться тем же opt-out.

## Release checklist

- [ ] Goal, scope, owner и autonomy level заданы на задачу.
- [ ] Tools, filesystem, network и credentials ограничены и проверены.
- [ ] Budgets enforce-ятся вне модели; нет self-escalation.
- [ ] Approval points привязаны к конкретному action/target.
- [ ] Retry policy и idempotency проверены.
- [ ] Stop/cancel останавливает всю process family.
- [ ] Kill switch, rollback и audit проверены до rollout.
- [ ] Независимая eval покрывает negative, boundary и failure cases.
- [ ] Security/privacy и legal review выполнены там, где применимо.
- [ ] Оператор знает, как остановить задачу и кто принимает partial result.

Связанные материалы: [autonomy plan](../sdlc/templates/autonomy-plan.md), [управление рисками](risk-management.md), [agent gateway operations](agent-gateway-operations.md), [human oversight](human-oversight.md), [incident runbook](privacy-and-incidents.md).
