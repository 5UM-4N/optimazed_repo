# План развития

Цель — создать практический, проверяемый справочник по полному ML lifecycle: от постановки задачи и данных до обучения, интеграции, оценки, эксплуатации и governance AI-систем. Coding agents и оптимизация ресурсов — одна из областей, а не весь предмет репозитория.

## Этапы

### 1. Основа репозитория

- [x] Добавить навигацию и определить область проекта.
- [x] Разнести имеющиеся заметки по тематическим разделам, сохранив их содержание.
- [x] Разделить технические основы LLM и практику выбора agent workflow.
- [x] Разметить быстро устаревающие сведения и проверить ссылки: реестр актуальности и проверка якорей.
- [x] Расширить карту проекта до полного цикла разработки и эксплуатации ИИ-систем.
- [x] Добавить базовый процесс управления данными для AI-систем.
- [x] Добавить процесс выбора и проверки обучения/адаптации моделей.
- [x] Углубить обучение: PEFT/LoRA, preference optimization и RLHF, synthetic data, distillation и speculative decoding без цен.
- [x] Добавить архитектурный и эксплуатационный цикл RAG/retrieval-систем.
- [x] Добавить руководство по model serving, rollout, observability и production-эксплуатации.
- [x] Добавить методику eval AI-систем, отдельно от coding-agent benchmark.
- [x] Добавить риск-ориентированное руководство по безопасности и governance AI-систем.
- [x] Добавить единый шаблон risk register для угроз, controls, evidence и остаточного риска.
- [x] Добавить шаблон system card для release review и эксплуатации.
- [x] Добавить руководство по human oversight и UX проверки.
- [x] Добавить критерии постановки AI-задачи и выбора модели/архитектуры.
- [x] Описать измеряемый model routing/escalation с budget и сохранением safety/privacy gates.
- [x] Описать контроль allowance подписки/Go и безопасный fallback без обхода privacy/safety gates.
- [x] Добавить общие практики prompting, context engineering и измеряемой оптимизации prompt.
- [x] Описать agentic orchestration, границы tool use, state и human handoff в AI-продуктах.
- [x] Добавить проверки и operational considerations для мультимодальных AI-систем.
- [x] Углубить мультимодальные материалы: понимание vs генерация, последовательности кадров, голос и real-time, privacy и типовые ограничения.
- [x] Добавить базовый predictive/classical ML workflow, чтобы охват не ограничивался генеративными моделями.
- [x] Описать оценку полной стоимости и защиту от runaway cost для AI-систем.
- [x] Добавить privacy-проверки и runbook реагирования на AI-инциденты.
- [x] Сформировать InfoSec controls и legal/compliance checklist для профильного review.
- [x] Подготовить legal intake и tracker для вопросов профильному специалисту.
- [ ] Получить review применимых отраслевых и региональных compliance-требований у профильного специалиста.

### 2. Рабочий цикл агента

- [x] Задача и критерии готовности: план, минимальный diff, проверки.
- [x] Выбор модели и харнеса по типу задачи.
- [x] Работа с Git, review и восстановление после неудачных попыток.
- [x] Безопасность: песочница, минимальные права, секреты и недоверенный код.
- [x] Добавить read-only code-review agent с явными запретами edit и shell.

### 3. Измерение токенов и ресурсов

- [x] Описать воспроизводимый baseline и формат набора задач.
- [x] Считать стоимость завершённой задачи, включая cache read/write, reasoning и повторы.
- [x] Учитывать время, качество, память, CPU/GPU и сетевые вызовы в оценке эффективности AI-систем.
- [x] Добавить шаблон записи прогона и правила сравнения «до/после».

### 4. Skills и инструкции

- [x] Определить критерии хорошего skill: узкая задача, явный вход/выход, проверяемые шаги.
- [x] Добавить первый набор skills для исследования, курации знаний, оценки эффективности и MCP.
- [x] Описать сравнение общего `AGENTS.md` с подключаемыми по требованию процедурами.
- [x] Зафиксировать eval повторяемости и полной стоимости skills.
- [x] Добавить custom skills для bounded code change и security-focused review.
- [x] Добавить custom skill для legal intake без юридических заключений.
- [x] Добавить skill agent-learning и процесс самообучения в проекте.

### 5. MCP и интеграции

- [x] Разделить MCP, CLI и встроенные инструменты; сравнивать полную стоимость владения.
- [x] Описать права доступа, сетевые границы, обработку секретов и доверие к результатам.
- [x] Описать добавление интеграций только под конкретный сценарий и измеряемую пользу.
- [x] Поддерживать реестр интеграций с датой проверки, рисками и способом удаления.

### 6. AI SDLC Control Plane

- [x] Описать этапы, gates и критерии остановки для полного цикла.
- [x] Закрыть карту слабостей ИИ контролями и evidence.
- [x] Добавить шаблоны task contract, design, system card, risk register, eval plan, release checklist и decision log.
- [x] Добавить CLI для создания workspace, status и проверки gates.
- [x] Добавить skills intake/verify/release и read-only release reviewer.
- [x] Добавить демонстрационный пример артефактов, pass/waived gates и CI-проверку.
- [x] Добавить optional learning record и CLI `learn` для самообучения.
- [x] Добавить autonomy plan, structured autonomy policy и high-risk release approval check.
- [x] Описать runtime safety для автономных агентов и проверять autonomy policy в CLI.

### 7. Agent tooling patterns

- [x] Добавить subagent workflow с task brief, review package и fix loop.
- [x] Добавить verification-before-completion и cannot-verify правила.
- [x] Добавить локальную repo map без LLM и внешнего индекса.
- [x] Описать MCP tool contract, lifecycle, bounds и evidence.
- [x] Описать agent gateway: сессии, tenant, capacity, metering и borders.
- [x] Добавить research pipeline с source status, relevance и citations.
- [x] Усилить provenance и source coverage в QUALITY.
- [x] Добавить безопасное сжатие контекста и измерение savings в token plan.
- [x] Автоматизировать сводный отчёт, weekly CI audit и human review queue.
- [x] Описать автономных агентов: capability boundaries, budgets, approval points, kill switch и audit.
- [x] Добавить RED/GREEN методику behavioral eval skills с учетом model allowance и human approval.

### 8. Поддержка актуальности

- [x] Ввести единый формат проверки фактов и дат актуализации.
- [x] Настроить еженедельную синхронизацию первичных источников в отдельные generated-файлы.
- [x] Автоматически сравнивать fingerprints с review baseline и показывать очередь изменений.
- [x] Провести review источников и обновить авторские руководства: все 14 текущих sources проверены 02.12.2026; OWASP registry направлен на страницу 2026, version-specific API claims отсутствуют.
- [x] Удалить остатки неподтверждённых исторических данных из актуальных страниц: аудит 30.11.2026 не нашёл цен, рейтингов и исторических таблиц; даты в README/MCP — даты проверки.
- [x] Настроить лёгкую проверку Markdown, ссылок и структуры.
- [x] Запускать документационные проверки и unit tests в CI на push/pull request.
- [x] Публиковать изменения с кратким обоснованием и результатами измерений: PR template и раздел в QUALITY.
- [x] Сравнить практики в близких репозиториях и перенести только проверяемые подходы.

### 9. Публикация preview 0.1.0

- [x] Зафиксировать позиционирование и статус: preview, без обещания обратной совместимости до `1.0.0`.
- [x] Упаковать CLI: `pyproject.toml`, entry point `sdlc`, `--version`, `CHANGELOG.md`.
- [x] Добавить обязательные документы репозитория: лицензия, участие, безопасность, поддержка, governance, шаблоны issue.
- [x] Проверять установку CLI отдельным CI job.
- [ ] Опубликовать тег и release после явного разрешения владельца.
- [ ] Привлечь внешнего reviewer и второго maintainer.
- [ ] Закрыть legal review или явно ограничить scope материалов.

### 10. Доказательства и case studies

- [x] Воспроизводимый case study покрытия локальных quality gates: метрики, ограничения и сохранённый артефакт.
- [ ] Измерить эффект AI SDLC gates на реальной задаче: before/after по времени, дефектам и стоимости.

### 11. Запускаемые примеры

- [x] Офлайн RAG-пример: hybrid retrieval, rerank, access filtering, graph expansion по явным связям, eval и тесты.
- [ ] Добавить реальные embeddings/vector DB и entity GraphRAG вместо toy-proxy.
- [x] Офлайн agent/eval-пример: fake read-only tools, allowlist, отказ, prompt injection и harness с метриками.
- [x] Добавить harness измерения tokens/time/retries по JSONL-трассам без цен и валют.

### 12. Тренды и протоколы

- [x] A2A: обнаружение, задачи, аутентификация, мультиарендность и наблюдаемость.
- [x] Computer use: петля шага, песочница, injection, eval и стоимость.
- [ ] SLM/on-device и long context/memory.
- [x] SLM/on-device: квантование, рантаймы, память, приватность и eval на устройстве.
- [x] Long context и память: окно, память, сжатие и безопасность.
- [ ] Observability и guardrails/red team.
- [ ] Spec-driven разработка и AI product UX.

## Правило приоритета

Сначала воспроизводимость и безопасность, затем качество результата, после — стоимость и скорость. Снижение токенов, приводящее к ошибкам или повторной работе, не считается оптимизацией.
