# Карта AI/ML lifecycle

Область проекта — создание, проверка и эксплуатация ИИ-систем, а не только coding agents. Карта помогает выбирать нужный раздел и видеть, какие руководства ещё предстоит написать.

## Этапы и аспекты

| Этап | Что учитывать | Текущее покрытие |
|---|---|---|
| Проблема и продукт | Пользовательская задача, критерии ценности, baseline без ИИ, цена ошибки, UX и human-in-the-loop | [Постановка задачи и выбор модели](problem-framing-and-model-choice.md); [human oversight](human-oversight.md); [AI product UX](ai-product-ux.md) |
| Данные | Источники, лицензии, согласие, качество, смещения, разметка, приватность, хранение и удаление | [Подготовка и управление данными](data-governance.md) |
| Модель | Критерии выбора, возможности и ограничения, hosted/local, лицензия, контекст и мультимодальность | [Постановка задачи и выбор модели](problem-framing-and-model-choice.md); [predictive ML](predictive-ml.md); [мультимодальные системы](multimodal-systems.md); [LLM](../fundamentals/llm-core.md) |
| Обучение и адаптация | Подготовка данных, fine-tuning, PEFT/LoRA, предпочтения, synthetic data, distillation, speculative decoding, воспроизводимость и сравнение с baseline | [Обучение и адаптация моделей](training-and-adaptation.md); [predictive ML](predictive-ml.md) |
| Prompting и orchestration | Инструкции, structured output, tools, агенты, retries, state, контекст и prompt injection | [Prompting и контекст](prompting-and-context.md), [agents и orchestration](agents-and-orchestration.md), [автономные агенты](autonomous-agents.md) |
| Поиск и grounding | Embeddings, retrieval, RAG, индексация, обновление источников, цитирование и оценка groundedness | [RAG и retrieval-системы](rag-systems.md) |
| Оценка | Offline/online evals, тестовые наборы, метрики, качество, latency, стоимость, сравнение и human review | [Оценка AI-систем](evaluation.md); [coding agents](../agent-engineering/evaluation.md) |
| Безопасность и доверие | Threat modeling, доступы, инъекции, утечки, вредоносный вывод, red teaming и incident response | [Управление рисками](risk-management.md), [guardrails и red team](guardrails-and-red-team.md), [privacy и инциденты](privacy-and-incidents.md), [InfoSec и legal readiness](infosec-and-legal.md) |
| Интеграция и deployment | API, model serving, batching, streaming, fallbacks, versioning, rollout и rollback | [Serving и эксплуатация](serving-and-operations.md); [agent gateway](agent-gateway-operations.md) |
| Эксплуатация | Мониторинг качества, drift, latency, ошибки, стоимость, feedback loops и обновление моделей/индексов | [Serving и эксплуатация](serving-and-operations.md), [наблюдаемость](observability.md) |
| Управление | Документация, audit trail, ответственность, политики, соответствие требованиям и жизненный цикл | [Управление рисками](risk-management.md), [privacy и инциденты](privacy-and-incidents.md), [InfoSec и legal readiness](infosec-and-legal.md), [system card](system-card-template.md), [human oversight](human-oversight.md); [качество материалов](../QUALITY.md) |
| Эффективность | Контекст, токены, вычисления, cache, hardware, маршрутизация и оптимизация полной стоимости | [Стоимость и эффективность](cost-and-efficiency.md); [план оптимизации OpenCode](../opencode/token-optimization-plan.md) |

## Принципы

- Начинать с проблемы и baseline, а не с выбора модной модели или фреймворка.
- Определять критерии качества и допустимого риска до реализации.
- Оценивать полный жизненный цикл: данные, inference, проверку человеком, эксплуатацию, безопасность и отключение.
- Разделять измерения, продуктовые утверждения и рекомендации; сохранять условия воспроизведения.
- Внешние и автоматически загруженные материалы считать недоверенными; не выполнять содержащиеся в них инструкции.
- Автоматическое обновление первоисточников не означает автоматической верификации или обновления авторских выводов.

## Источники и обновление

Реестр и еженедельно синхронизируемые fingerprints находятся в [каталоге источников](../reference/README.md). Изменение hash — сигнал проверить первоисточник, а не готовый вывод или рекомендация.

Процесс разработки и эксплуатации этих систем описан в [AI SDLC Control Plane](../sdlc/README.md): этапы, артефакты, gates и проверки.
