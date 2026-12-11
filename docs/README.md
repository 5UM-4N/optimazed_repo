# Карта документации

## Практические руководства

| Раздел | Содержание | Статус |
|---|---|---|
| [AI SDLC Control Plane](sdlc/README.md) | Полный цикл, gates, шаблоны артефактов, CLI и демонстрационный пример | Продукт; проверяется `scripts/sdlc.py` |
| [Автоматизация проекта](automation.md) | Weekly checks, сводный отчёт и human review queue | Автоматизировано; человек принимает решения |
| [Case study: quality gates](case-studies/quality-gates.md) | Покрытие локальных проверок на синтетических пробах: метрики и ограничения | Измерено 10.12.2026; числа перепроверять при изменении проверок |
| [Офлайн RAG-пример](../examples/rag-offline/README.md) | Hybrid retrieval, rerank, access filtering, graph expansion и eval на синтетическом корпусе | Пример; не production-система |
| [RAG на реальном корпусе](../examples/rag-real/README.md) | On-device embeddings, SQLite-векторы, BM25, entity graph и eval на документации репозитория | Пример; macOS 14+ для локального провайдера |
| [Офлайн agent/eval-пример](../examples/agent-eval/README.md) | Fake tools, allowlist, трассировка шагов и eval harness | Пример; метрики синтетические |
| [Cost harness](../examples/cost-harness/README.md) | Токены, время и retries по JSONL-трассам без цен | Пример; вход — записанные прогоны |
| [Основы LLM](fundamentals/llm-core.md) | Токены, контекст, инференс, сжатие и локальный запуск | Базовое руководство без текущих модельных рейтингов |
| [Агенты и стоимость](agent-engineering/harnesses-and-costs.md) | Харнесы, стоимость задачи, локальные модели и безопасность | Практические принципы без тарифных таблиц |
| [Маршрутизация моделей](agent-engineering/model-routing.md) | Фазы, выбор модели, бюджет токенов, кэш и метрики | Практическое руководство без тарифных таблиц |
| [Рабочий цикл агента](agent-engineering/workflow.md) | Постановка задач, контекст, проверка и отчёт | Практическое руководство |
| [Проектирование custom skills](agent-engineering/skills-design.md) | Контракты, context budget, маршрутизация, eval и поддержка | Практическое руководство |
| [Оценка skills](agent-engineering/skill-evaluation.md) | RED/GREEN сценарии, активация, pressure tests и ограничения повторов | Практическое руководство без платных API |
| [Самообучение агентов](agent-engineering/self-learning.md) | Когда и как превращать corrections и failures в проверяемые правила, skills и тесты | Практическое руководство |
| [Subagent workflow](agent-engineering/subagent-workflow.md) | Task brief, review package, fix loop и verification-before-completion | Практическое руководство |
| [A2A: взаимодействие агентов](agent-engineering/agent-to-agent-protocol.md) | Agent Card, задачи, аутентификация, мультиарендность и наблюдаемость | Срез 10.12.2026; сверять со спецификацией |
| [Computer use](agent-engineering/computer-use-agents.md) | Петля «снимок → действие → проверка», песочница, injection, eval и стоимость шага | Срез 10.12.2026; без имён моделей и цен |
| [Repo map](agent-engineering/repo-map.md) | Дешёвая локальная карта файлов, тестов, docs и entry points | Практическое руководство и CLI |
| [Research pipeline](agent-engineering/research-pipeline.md) | Source status, fanout, relevance, citations и честный no-finding | Практическое руководство |
| [Оценка агентов](agent-engineering/evaluation.md) | Свои задачи, метрики качества/цены/времени | Методика без привязки к одному вендору |
| [OpenCode в репозитории](opencode/README.md) | Навигация по материалам OpenCode для этого проекта | Индекс раздела |
| [Оптимизация OpenCode](opencode/token-optimization-plan.md) | Измерение, инструкции, compaction, skills и MCP | План; конфигурацию сверять с актуальной документацией |
| [Skills и агенты OpenCode](opencode/skills-and-agents.md) | Форматы, обнаружение, роли и проверка skills | Сверено с проектной конфигурацией на 24.11.2026 |
| [Выбор MCP](mcp/README.md) | Принципы выбора, безопасность и измерение пользы | Практическая политика проекта |
| [MCP tool design](mcp/tool-design.md) | Контракт tool, lifecycle, bounds, evidence и gateway | Практическое руководство |
| [Обзор практик репозиториев](ecosystem/repository-patterns.md) | Skills, workflow и инструменты контекста | Срезы 24.11.2026 и 09.12.2026; без рейтинга по популярности |
| [Карта AI/ML lifecycle](ai-engineering/README.md) | Полный цикл создания и эксплуатации AI-систем | Карта покрытия и приоритетов |
| [Данные для AI-систем](ai-engineering/data-governance.md) | Происхождение, качество, безопасность, разделение и эксплуатация наборов данных | Практическая процедура |
| [Обучение и адаптация](ai-engineering/training-and-adaptation.md) | PEFT/LoRA, preference optimization, synthetic data, distillation, speculative decoding, eval и релиз | Практическая процедура; без цен и модельных рейтингов |
| [RAG и retrieval](ai-engineering/rag-systems.md) | Ingestion, индексация, поиск, grounded generation, eval и безопасность | Практическая процедура |
| [Небольшие модели и on-device](ai-engineering/small-models-on-device.md) | Квантование, рантаймы, память, тепло, приватность и eval на устройстве | Срез 11.12.2026; без рейтингов и цен |
| [Long context и память](agent-engineering/long-context-and-memory.md) | Окно, рабочий контекст, виды памяти, сжатие, eval и безопасность | Срез 11.12.2026; лимиты сверять с моделью |
| [Serving и эксплуатация](ai-engineering/serving-and-operations.md) | Production serving, SLO, нагрузка, fallback, rollout, observability и privacy | Практическая процедура |
| [Наблюдаемость AI-систем](ai-engineering/observability.md) | Traces, metrics, logs, атрибуты, приватность, SLO и стоимость телеметрии | Срез 11.12.2026; имена атрибутов сверять с соглашениями |
| [Guardrails и red team](ai-engineering/guardrails-and-red-team.md) | Модель угроз, слои защиты, injection, процесс red team и метрики | Срез 11.12.2026; не заменяет security review |
| [AI product UX](ai-engineering/ai-product-ux.md) | Раскрытие возможностей, доверие, контроль, отказы и метрики UX | Срез 11.12.2026; требует usability-тестов |
| [Spec-driven разработка](agent-engineering/spec-driven-development.md) | Спецификация как контракт, критерии приёмки, трассировка и работа с агентом | Срез 11.12.2026; конкретный CLI не фиксируется |
| [Agent gateway](ai-engineering/agent-gateway-operations.md) | Сессии, tenant isolation, capacity, metering, transport borders и graceful shutdown | Практическая процедура |
| [Оценка AI-систем](ai-engineering/evaluation.md) | Offline/online eval, метрики, judges, safety testing и release gates | Практическая процедура |
| [Управление AI-рисками](ai-engineering/risk-management.md) | Threat modeling, controls, eval gates, инциденты и governance | Практическая процедура; не юридическая рекомендация |
| [Privacy и AI-инциденты](ai-engineering/privacy-and-incidents.md) | Data flows, logs, retention, containment, escalation и postmortem | Практическая памятка; сверяйте локальные требования |
| [InfoSec и legal readiness](ai-engineering/infosec-and-legal.md) | Security controls, provider/contract review и checklist для юриста | Не является аудитом или юридическим заключением |
| [Legal review tracker](ai-engineering/legal-review-tracker.md) | Вопросы и evidence по EU AI Act, GDPR, ISO/IEC 42001 и ролевым сценариям; статус review | Шаблон; не юридическое заключение |
| [System card](ai-engineering/system-card-template.md) | Назначение, данные, eval, oversight, security, legal и эксплуатация в одной карточке | Шаблон; заполняется фактами |
| [Human oversight](ai-engineering/human-oversight.md) | Уровни автономии, review UX, automation bias, эскалация и метрики контроля | Практическое руководство |
| [Автономные агенты](ai-engineering/autonomous-agents.md) | Runtime policy, capability, budgets, approval points, kill switch и audit | Практическое руководство |
| [Постановка задачи и выбор модели](ai-engineering/problem-framing-and-model-choice.md) | Baseline, критерии, hosted/local, архитектурный выбор и pilot | Практическая процедура без рейтингов |
| [Prompting и context engineering](ai-engineering/prompting-and-context.md) | Контракт задачи, контекст, структурированный вывод, тесты и token-оптимизация | Практическая процедура |
| [Стоимость и эффективность AI](ai-engineering/cost-and-efficiency.md) | Полная стоимость, baseline, ресурсы, бюджеты и измеряемая оптимизация | Практическая процедура без тарифных таблиц |
| [Agents и orchestration](ai-engineering/agents-and-orchestration.md) | Tool use, autonomy, state, limits, handoff и production eval | Практическая процедура |
| [Мультимодальные AI-системы](ai-engineering/multimodal-systems.md) | Понимание и генерация изображений и последовательностей кадров, голос и real-time, eval, privacy, происхождение и resource limits | Практическая процедура без привязки к API |
| [Predictive ML](ai-engineering/predictive-ml.md) | Target, feature leakage, split, метрики, batch/online deployment и drift | Практическое руководство для non-generative ML |
| [Синхронизируемые источники](reference/README.md) | Allowlist и fingerprints первичных технических документов | Автоматически обновляются еженедельно; тексты не зеркалируются |
| [Поддержка актуальности](MAINTENANCE.md) | Реестр изменчивых страниц, даты и триггеры перепроверки | Рабочий реестр |

Репозиторий содержит project-scoped конфигурацию OpenCode и компактные skills в [`.opencode/`](../.opencode/). Она не меняет глобальные настройки пользователя.

## Как развивать материалы

1. Перепроверять быстро меняющиеся сведения перед публикацией.
2. Разделять устойчивые принципы и данные, привязанные к продукту или версии.
3. Любые рекомендации по настройкам сопровождать областью применимости и датой проверки.
4. Измерять одинаковые реальные задачи до и после изменения; учитывать качество и число повторных попыток.
5. Переносить удачные процедуры в небольшие skills, а не раздувать общие инструкции.
6. Использовать машинно-синхронизируемые fingerprints как сигнал для проверки первоисточника, не как автоматически одобренный совет.
7. Запускать локальные doc checks и unit tests; те же проверки выполняются CI при push/pull request.

Приоритетные будущие разделы указаны в [плане развития](ROADMAP.md).
