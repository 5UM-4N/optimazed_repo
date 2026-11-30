# Слабости ИИ и контроли

Продукт снижает не «риски ИИ в целом», а конкретные режимы отказа. Для каждой слабости нужен preventive или detective control, артефакт и evidence. Один prompt, фильтр или benchmark не устраняет ни одну строку полностью.

| Слабость | Контроль | Evidence | Где |
|---|---|---|---|
| Галлюцинации и ложная уверенность | Отделять факт от предположения; проверять первоисточник; требовать тест или цитату из разрешённого источника | Ссылка на источник, результат теста, отметка `неизвестно` | task contract, eval plan |
| Потеря контекста и дрейф инструкций | Короткий task contract, context pack, decision log, повторное чтение ограничений перед изменением | Актуальный contract, список прочитанных файлов, diff против критериев | task contract, decision log |
| Неспособность доказать корректность | Независимая verification, тесты, негативные случаи, воспроизводимые команды | Команды, версии, результаты, failures | eval plan |
| Поверхностное планирование | Разбиение на шаги с pass/fail, stop conditions, WIP limit | План, критерии, владельцы | task contract |
| Преждевременное завершение | Gate не закрывается без evidence; verifier проверяет критерии по одному | Отчёт verifier, статусы gates | verification, review |
| Небезопасный код и зависимости | Threat model, least privilege, sandbox, dependency review, static checks | Findings, исправления, остаточный риск | design, risk register |
| Утечки секретов и данных | Классификация данных, redaction, egress control, secret manager, запрет секретов в prompt | Data flow, проверка логов, policy | system card, security review |
| Tool misuse и runaway loops | Allowlist, schema validation, approvals, лимиты, kill switch | Permissions, лимиты, audit trail | design, release checklist |
| Хрупкие eval и proxy-метрики | Representative eval set, holdout, rubric, калибровка judge, regression gate | Eval plan, результаты по сегментам | eval plan |
| Скрытая стоимость | Полная стоимость задачи: retries, cache, human review, инфраструктура | Measurement record, budget, `н/д` для недоступного | cost review |
| Невоспроизводимость | Версии модели, harness, данных и окружения; seeds; сохранение артефактов | Версии, команды, environment notes | eval plan, release checklist |
| Юридические и лицензионные пробелы | License inventory, provider terms, legal intake, release gate | Tracker, ответ специалиста, дата и область | system card, legal tracker |
| Эрозия human oversight | Уровни автономии, review UX, override metrics, независимая проверка | Метрики review, решения и причины | system card, human oversight |
| Vendor lock-in и устаревание | Абстракция границ, sync источников, review cadence, exit plan | Fingerprints, review log, migration notes | maintenance, reference review |

## Как пользоваться таблицей

1. На intake отметьте, какие слабости релевантны задаче.
2. На design назначьте контроль и владельца для каждой релевантной строки.
3. На verification проверьте, что evidence действительно существует.
4. На review убедитесь, что остаточная слабость не скрыта.
5. На release перенесите открытые пункты в release checklist.

## Чего недостаточно

- Одного сильного prompt.
- Одного benchmark или красивого demo.
- Ссылки на модель или провайдера.
- Формального `approved`, если проверяющий не видел evidence.
- Автоматически обновлённого источника без проверки содержания.

Связанные материалы: [жизненный цикл](lifecycle.md), [роли и skills](roles.md), [system card](../ai-engineering/system-card-template.md), [human oversight](../ai-engineering/human-oversight.md), [управление рисками](../ai-engineering/risk-management.md).
