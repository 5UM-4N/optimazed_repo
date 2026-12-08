# Agent gateway: сессии, capacity и metering

Agent gateway принимает сообщения из нескольких поверхностей (web, chat, CLI, scheduler), связывает их с сессией и запускает turn агента. Ошибка в gateway может смешать tenant, потерять историю, обойти approval или создать неограниченную нагрузку. Поэтому gateway — отдельный продукт с контрактами, а не «тонкая обёртка» вокруг модели.

## 1. Разделите поверхности и producer

- **Surface** принимает внешний ввод: web, Slack, Telegram, Discord, CLI. Surface отвечает за аутентификацию, парсинг и доставку ответа.
- **Producer** запускает фоновые задачи: digest, scheduled job, PR runner. Producer не должен притворяться чат-поверхностью.
- **Turn runner** — единая точка запуска turn: capacity gate, session, tools, approvals, timeout, cancellation и terminal outcome.
- **Session resolver** создаёт, находит, ротирует и восстанавливает сессию; surface не хранит её самостоятельно.

Один turn contract лучше нескольких самодельных путей. Если каждый транспорт вызывает агент по-своему, approval и лимиты легко обойти.

## 2. Identity и tenancy

- Аутентифицируйте пользователя до чтения данных и вызова модели.
- Проверяйте principal и tenant на каждом turn, а не только при открытии соединения.
- Храните сессии и artifacts в namespace tenant; не допускайте cross-tenant resume.
- Разделяйте роли: пользователь, оператор, admin, service identity.
- Для action tools проверяйте права на конкретное действие, а не только на чат.
- Отзыв доступа должен прекращать новые turn и делать старые handles недействительными.

## 3. Capacity и очередь

- Задайте глобальный и per-tenant лимит concurrent turns.
- Ограничьте очередь, время ожидания и turn timeout; при перегрузке возвращайте явный отказ.
- Останавливайте in-flight turn по cancel, не теряя состояние сессии.
- Не запускайте неограниченные retries; учитывайте уже выполненные side effects.
- Для длинных задач используйте job/handle и status, а не удержание HTTP-соединения.
- Отделяйте capacity модели от capacity gateway и downstream tools.

## 4. Turn dispatch

Каждый turn должен иметь:

- input и нормализованную роль;
- session/thread ID и tenant;
- выбранные tools и permissions на этот turn;
- approval policy для consequential actions;
- timeout, token/cost budget и cancellation;
- output sink, который владеет transport-деталями;
- terminal outcome: completed, failed, cancelled, at-capacity.

Не включайте `chat_id` или токен транспорта в общий tool contract. Output adapter должен сам знать, куда доставлять ответ.

## 5. Metering и стоимость

- Считайте usage по turn, а не только по входящему сообщению.
- Учитывайте model input/output, cache, tools, retries и human review.
- Отделяйте `answered` от `not_run`, `error` и `cancelled`; неудачный вызов модели не должен выглядеть как успешный ответ.
- Храните агрегаты по tenant и сценарию, но не логируйте полные prompt и персональные данные.
- Настройте budget alerts и hard stop; при исчерпании квоты возвращайте безопасный отказ.

## 6. Транспорты и границы пакетов

- Транспорты не должны импортировать друг друга или общий composition root.
- Общие зависимости выносите в core, а не копируйте между Slack/Telegram/Discord.
- Surface может запускать, останавливать или запрашивать gateway, но не управлять внутренним agent pool.
- Border tests должны проверять правила импорта, а не только поведение.
- Health endpoint, readiness и graceful shutdown должны быть отдельными от business turn.

## 7. Наблюдаемость и privacy

- Correlation ID, tenant, session, turn outcome, latency, tokens/cost и тип ошибки.
- Не пишите полные сообщения, документы и tool output по умолчанию.
- Redaction выполняйте до записи; ограничьте retention и доступ.
- Product analytics должны иметь opt-out, минимизацию и агрегацию; не отправляйте содержимое сессии без необходимости.
- Security/audit logs (auth failures, cross-tenant attempts, admin actions, инциденты) обязательны для расследования и compliance. Product opt-out не должен их отключать; задайте отдельные retention, доступ и redaction.
- Алерты: рост error rate, at-capacity, timeout, стоимости, auth failures и cross-tenant попыток.

## 8. Deployment

- Разделяйте stateless gateway и shared state (БД/queue); иначе replica не сможет продолжить сессию.
- Для нескольких реплик нужны sticky routing или общее хранилище сессий.
- Секреты — через secret manager; не в env-дампах и не в логах.
- Проверьте graceful shutdown: новые turn не принимаются, in-flight завершаются или отменяются с записанным outcome.
- Rollback должен сохранять совместимость схемы состояния или иметь план миграции.

## 9. Локальный прокси: безопасные defaults

Локальный прокси удобен, когда один роутер обслуживает несколько harness и провайдеров. Но он видит credentials и содержимое запросов, поэтому его defaults — часть security boundary, а не деталь удобства. Пример разбора конкретной реализации — в [обзоре практик репозиториев](../ecosystem/repository-patterns.md).

- **Слушайте loopback по умолчанию.** `127.0.0.1`/`::1`, а не все интерфейсы. Доступ из LAN — отдельный явный флаг, а не поведение после установки.
- **Требуйте auth при любом не-loopback bind.** Не полагайтесь на то, что пользователь включит её сам. Если bind не loopback, отказ без токена безопаснее, чем предупреждение в логе.
- **Генерируйте токен, не задавайте дефолт.** Случайный токен при первом запуске, хранение с правами `0600`, ротация и передача клиентам по защищённому каналу. Статический токен вроде `freecc` — публичный пароль.
- **Отделяйте admin surface от API.** Admin UI — loopback, проверка `Host` и `Origin`, защита от CSRF; API-токен не должен давать admin-права.
- **Храните секреты вне plaintext-конфига.** Keychain/secret manager; dotenv — только fallback для headless с правами `0600`, без синхронизации и бэкапов в облако.
- **Ограничивайте egress.** Allowlist провайдеров и web-tools, запрет localhost и непубличных адресов для fetch, явная обработка proxy-переменных. Прокси не должен становиться универсальным релеем.
- **Задавайте retention и purge.** История сессий и логи содержат код и промпты; нужны срок хранения, команда удаления, redaction до записи и, при необходимости, шифрование at rest.
- **Ограничивайте удалённые поверхности.** Боты и webhooks по умолчанию выключены, allowlist пользователей и каналов, sandbox для разрешённых каталогов, approval на запись и отдельная identity для бота.
- **Проверяйте установку и обновление.** Checksums/подписи, lockfile и воспроизводимая сборка; неподписанный install script не должен быть единственным путём.
- **Логируйте границу, а не секреты.** При старте фиксируйте bind-адрес и режим auth; маскируйте `Authorization`, API-ключи и OAuth-токены; не пишите тела запросов по умолчанию.

## 10. Чеклист

- [ ] Surface, producer и turn runner разделены.
- [ ] Principal/tenant проверяются на каждом turn.
- [ ] Session resolver владеет create/resolve/rotate/restore.
- [ ] Capacity, queue, timeout и cancel проверены.
- [ ] Metering отличает answered от not_run/error/cancelled.
- [ ] Transport-детали не протекают в общий tool contract.
- [ ] Прокси слушает loopback, auth включена при не-loopback bind, дефолтного токена нет.
- [ ] Border tests и health/readiness есть.
- [ ] Логи redacted, retention ограничен, telemetry opt-out.
- [ ] Graceful shutdown и rollback проверены.

Связанные материалы: [serving и эксплуатация](serving-and-operations.md), [управление рисками](risk-management.md), [privacy и инциденты](privacy-and-incidents.md), [MCP tool design](../mcp/tool-design.md).
