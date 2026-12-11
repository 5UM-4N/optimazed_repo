# Changelog

Все заметные изменения проекта. Формат основан на Keep a Changelog; версии следуют SemVer.

## [0.1.0-preview] - 2026-12-11


### Added

- Реестр ремедиации и журнал выполнения в `docs/plans/`.
- Supply chain: actions закреплены по SHA, добавлены Dependabot и CodeQL, локальный `scripts/secret_scan.py`.
- `markdownlint-cli2` с правилами в `.markdownlint-cli2.yaml`; проверка запускается локально и в CI.
- Case study покрытия quality gates с воспроизводимым скриптом и артефактом метрик.
- Офлайн RAG-пример: hybrid retrieval, rerank, access filtering, graph expansion, eval-набор и тесты без runtime-зависимостей.
- Офлайн agent/eval-пример: fake read-only tools, allowlist, трассировка, отказ и eval harness на синтетических сценариях.
- Cost harness: разбор JSONL-трасс с токенами, временем и retries без цен и валют.
- Углублено руководство по обучению: PEFT/LoRA, preference optimization и RLHF, synthetic data, distillation и speculative decoding; добавлены источники `huggingface-peft` и `huggingface-trl`.
- Углублены мультимодальные материалы: понимание и генерация, последовательности кадров, голос и real-time, privacy и происхождение.
- Добавлены материалы по A2A и computer use; источники `a2a-protocol` и `google-computer-use`.
- Добавлены материалы по небольшим моделям на устройстве и по long context/памяти; источники `ollama` и `onnxruntime` проверены.
- Добавлены материалы по наблюдаемости AI-систем и по guardrails/red team; источники `opentelemetry-genai` и `owasp-genai`.
- Добавлены материалы по spec-driven разработке и AI product UX; источники `spec-kit` и `microsoft-hax`.
- Добавлена JSON Schema `task.json` и структурная валидация в `scripts/sdlc.py`; миграция v1 проверяется тестами.
- CLI получил `init` (алиас `new`), `--json` для `init`, `status`, `learn` и `migrate`, единые коды выхода и документированный контракт.
- Добавлен RAG-пример на реальном корпусе: on-device embeddings, SQLite-векторы, BM25, entity graph и eval на документации.

### Fixed

- Packaging smoke в CI проверяет документированный код выхода `3` для открытых gates и код `1` для `check`.

## [0.1.0] - 2026-12-09

### Added

- Лицензия MIT для кода и документации.
- Инвентаризация сторонних материалов в `docs/reference/third-party.md`.
- Упаковка `pyproject.toml` и console entry point `sdlc`.
- Флаг `sdlc --version`.
- Раздел установки CLI в README.

### Changed

- Baseline reference review обновлён после проверки четырёх изменившихся источников.
