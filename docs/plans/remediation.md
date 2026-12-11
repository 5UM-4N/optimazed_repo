# План ремедиации репозитория

**Создан:** 2026-12-09
**Режим:** одна задача за запуск, один PR на задачу.
**Владелец процесса:** agent-assisted; решения человека фиксируются в колонке «Решение человека».
**Источник правил:** `AGENTS.md`, `docs/QUALITY.md`, `docs/MAINTENANCE.md`, `docs/ROADMAP.md`.

## Как пользоваться

1. `STATUS` — показать таблицу без изменений.
2. `NEXT` — выполнить задачу с минимальным ID, у которой `status: todo` и все зависимости `done` или `waived`.
3. `Txx` — выполнить конкретную задачу.
4. `AUDIT` — обновить baseline и факты без исправлений.
5. Один запуск — одна задача. Следующую задачу не начинать.

Статусы: `todo`, `in_progress`, `blocked`, `done`, `waived`.

- `waived` требует причину, владельца, дату и остаточный риск.
- `blocked` требует, чего ждём и кто разблокирует.
- `done` ставится только после проверок и записи evidence.
- Новые найденные пробелы добавляются как `T31+`, но не исправляются в текущем запуске.

## Baseline на 2026-12-09

Проверено в корне репозитория:

| Проверка | Результат |
|---|---|
| `git ls-files` | 131 отслеживаемый файл |
| Документы в `docs/` | 62 Markdown-файла, около 37 тыс. слов |
| `python3 scripts/check_docs.py` | PASS, 96 Markdown-файлов |
| `python3 -m unittest discover -s tests -p 'test_*.py'` | PASS, 92 теста |
| `python3 scripts/sdlc.py check --all` | PASS, 1 задача, gates pass/waived |
| `python3 scripts/reference_review.py --check` | PASS после T02: 4 источника reviewed 2026-12-09 |
| `python3 scripts/automate.py` | PASS после T02 |
| Теги git | отсутствуют |
| История | 35 коммитов, основной автор один, плюс bot |
| `pyproject.toml`, `SECURITY`, `CONTRIBUTING`, `CHANGELOG` | отсутствуют; `LICENSE` добавлена в `T01` |

Проверены 2026-12-09 и внесены в baseline: `google-genai`, `huggingface-transformers`, `langchain`, `vllm`.

Известные пробелы: нет runnable examples и измеренного эффекта; покрытие трендов неровное (A2A, computer use, voice/realtime, SLM/on-device, GraphRAG/vector DB, synthetic data, EU AI Act/GDPR/ISO 42001 и другие); нет docs site и English-версии; bus factor равен одному.

## Реестр задач

| ID | P | Задача | Зависит от | Статус | Владелец | Обновлено | Критерий готовности | Решение человека | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| T00 | P0 | Реестр ремедиации и baseline | — | done | agent-assisted | 2026-12-09 | Реестр и лог созданы; `check_docs` pass | — | `docs/plans/remediation.md`, `docs/plans/remediation-log.md` |
| T01 | P0 | Лицензия | T00 | done | agent-assisted | 2026-12-09 | `LICENSE`, `NOTICE`/third-party, раздел в README; `check_docs` pass | MIT (выбрано 2026-12-09) | `LICENSE`, `docs/reference/third-party.md`, README |
| T02 | P0 | Зелёный reference review | T00 | done | agent-assisted | 2026-12-09 | 4 источника проверены; baseline обновлён; `automate.py` PASS | Review подтверждён; advisory не потребовался | `docs/reference/review-log.json`, `automate.py` PASS |
| T03 | P0 | Упаковка и версия | T00 | done | agent-assisted | 2026-12-09 | `pyproject.toml`, entry point, `--version`, `CHANGELOG.md`; tests pass | Без dev deps: только stdlib, backend setuptools | `pyproject.toml`, `CHANGELOG.md`, CI job `packaging`, `automate.py` PASS |
| T04 | P0 | Product scaffolding | T00 | done | agent-assisted | 2026-12-09 | CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue templates, SUPPORT, GOVERNANCE | — | корневые документы, `.github/ISSUE_TEMPLATE/`, README |
| T05 | P0 | README и positioning | T01, T03, T04 | done | agent-assisted | 2026-12-09 | README отвечает на 5 вопросов; demo; ROADMAP обновлён | Preview 0.1.0 (выбрано 2026-12-09) | `README.md`, `docs/ROADMAP.md` |
| T06 | P0 | Legal/compliance map | T00 | done | agent-assisted | 2026-12-09 | EU AI Act/GDPR/ISO 42001 вопросы в tracker; no conclusions; release limitation | Вопросы подготовлены; ответы counsel остаются открытой зависимостью релиза | `docs/ai-engineering/legal-review-tracker.md`, `docs/MAINTENANCE.md`, `docs/README.md` |
| T07 | P1 | Политика цитирования | T05 | done | agent-assisted | 2026-12-10 | Решение по `AGENTS.md:4`; citations registry или inline links; QUALITY обновлён | Реестр ID без внешних ссылок (выбрано 2026-12-10) | `AGENTS.md`, `docs/QUALITY.md`, `docs/reference/README.md`, `docs/agent-engineering/research-pipeline.md` |
| T08 | P1 | Расширить источники | T02, T07 | done | agent-assisted | 2026-12-10 | +10–15 primary sources; sync; review log; reference green | Утверждены 13 источников (2026-12-10) | `docs/reference/sources.json` (27), `generated/`, `review-log.json`, `reference_review.py --check` 0 |
| T09 | P1 | Supply chain | T03, T04 | done | agent-assisted | 2026-12-10 | actions по SHA, Dependabot, CodeQL, secret scan, pin `@latest`, offline docs; CI green | Разрешён полный набор: CodeQL, Dependabot, локальный secret scan (2026-12-10) | `.github/workflows/*` (SHA-пины), `codeql.yml`, `dependabot.yml`, `scripts/secret_scan.py`, `tests/test_secret_scan.py` |
| T10 | P1 | Python quality | T03 | done | agent-assisted | 2026-12-11 | ruff, mypy/pyright, coverage, CI; violations fixed | venv-only: `.venv` с Python 3.12.16 (решение владельца) | `pyproject.toml` (ruff config, dev extra), `pyrightconfig.json`, `scripts/coverage_report.py`, шаги в `quality.yml` |
| T11 | P1 | Docs lint/link check | T03 | done | agent-assisted | 2026-12-10 | markdownlint + external link check; CI; no false positives | — | `.markdownlint-cli2.yaml`, `quality.yml` (lint step), formatted `remediation-log.md` |
| T12 | P1 | Evidence/case study | T02, T05 | done | agent-assisted | 2026-12-10 | reproducible before/after; metrics; limitations; tracked | — | `docs/case-studies/quality-gates.md`, `quality-gates.json`, `scripts/case_study_quality.py` |
| T13 | P1 | RAG example | T03, T12 | done | agent-assisted | 2026-12-10 | offline runnable RAG + tests + README + synthetic data | — | `examples/rag-offline/`, `tests/test_rag_example.py` |
| T14 | P1 | Agent/eval example | T03, T12 | done | agent-assisted | 2026-12-10 | runnable agent + fake tools + eval harness + tests | — | `examples/agent-eval/`, `tests/test_agent_eval.py` |
| T15 | P1 | Cost harness | T12 | done | agent-assisted | 2026-12-10 | script measures tokens/time/retries; tests; no prices | — | `examples/cost-harness/`, `tests/test_cost_harness.py` |
| T16 | P2 | Deepen RAG | T13 | done | agent-assisted | 2026-12-10 | vector DB/hybrid/rerank/GraphRAG; eval; security | Scope: toy hybrid/rerank/graph; real DB/GraphRAG → T31 | `examples/rag-offline/` (hybrid, eval, access), `tests/test_rag_example.py`, `tests/test_rag_eval.py` |
| T17 | P2 | Deepen training | T00 | done | agent-assisted | 2026-12-10 | PEFT/LoRA/DPO/RLHF/synthetic/distill/speculative; no prices | — | `docs/ai-engineering/training-and-adaptation.md`, `huggingface-peft`, `huggingface-trl` |
| T18 | P2 | Deepen multimodal | T00 | done | agent-assisted | 2026-12-10 | generation/understanding, voice/realtime, eval, privacy, limits | — | `docs/ai-engineering/multimodal-systems.md` |
| T19 | P2 | Trends: A2A + computer use | T07, T08 | done | agent-assisted | 2026-12-10 | 2 docs; sources; navigation | — | `docs/agent-engineering/agent-to-agent-protocol.md`, `computer-use-agents.md`, `google-computer-use` |
| T20 | P2 | Trends: SLM/on-device + long context/memory | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `small-models-on-device.md`, `long-context-and-memory.md`, `ollama`, `onnxruntime` |
| T21 | P2 | Trends: observability + guardrails/red team | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `observability.md`, `guardrails-and-red-team.md`, `opentelemetry-genai`, `owasp-genai` |
| T22 | P2 | Trends: spec-driven + AI product UX | T07, T08 | done | agent-assisted | 2026-12-11 | 2 docs; sources; navigation | — | `spec-driven-development.md`, `ai-product-ux.md`, `spec-kit`, `microsoft-hax` |
| T23 | P2 | Docs site | T05, T11 | done | agent-assisted | 2026-12-11 | Docs site: build + search + nav; CI build; deploy | MkDocs заменён stdlib-генератором `scripts/build_site.py` (PyPI недоступен); deploy разрешён владельцем | `scripts/build_site.py`, `.github/workflows/docs-site.yml`, Pages enabled (workflow build) |
| T24 | P2 | English | T05, T07 | done | agent-assisted | 2026-12-11 | EN summary + README; scope note; links | Scope: EN summary в `README.en.md`, глубокие руководства остаются русскими (решение владельца 2026-12-11) | `README.en.md`, ссылки в `README.md`, строка в `docs/MAINTENANCE.md` |
| T25 | P2 | JSON Schema | T03 | done | agent-assisted | 2026-12-11 | `task.schema.json`; `sdlc` validation; tests; migration | — | `docs/sdlc/task.schema.json`, `scripts/sdlc.py`, 6 schema tests |
| T26 | P2 | CLI UX | T03 | done | agent-assisted | 2026-12-11 | `--version`, `init`, help, exit codes, JSON consistency; tests | — | `scripts/sdlc.py`, `docs/sdlc/README.md`, 7 CLI tests |
| T27 | P2 | Governance/bus factor | T04 | done | agent-assisted | 2026-12-11 | GOVERNANCE, maintainers, labels, good-first-issues, review | Владелец поручил self-review вместо внешнего reviewer | `docs/plans/self-review-1.0.0.md`, labels `quality-gates`/`docs-site`, issues #2 и #3, обновлён `GOVERNANCE.md` |
| T28 | P2 | Product decision | T05 | done | agent-assisted | 2026-12-11 | positioning doc: methodology vs CLI vs SaaS | Позиционирование: методология + CLI (решение владельца 2026-12-11) | `docs/POSITIONING.md` |
| T29 | P0 | Release v0.1.0-preview | T01–T06 | done | agent-assisted | 2026-12-11 | full P0 audit, CHANGELOG, release notes, tag; all checks pass | Разрешение на tag/release получено 2026-12-11 | `docs/plans/release-audit-0.1.0-preview.md`, tag `v0.1.0-preview`, GitHub release, CHANGELOG `[0.1.0-preview]` |
| T30 | P2 | Release v1.0.0 | все P1/P2 | in_progress | agent-assisted | 2026-12-11 | full audit, all checks, docs site, evidence, tag | Разрешение на release получено 2026-12-11 | tag `v1.0.0`, GitHub release, `CHANGELOG.md` `[1.0.0]` |
| T31 | P2 | Real vector DB/GraphRAG | T16 | done | agent-assisted | 2026-12-11 | real embeddings/vector DB, entity graph, eval on a real corpus | Apple on-device провайдер; remote — по ключу | `examples/rag-real/`, `tests/test_rag_real.py`, eval 14 вопросов |

## Принятые решения

- **2026-12-09 — T01.** Выбрана лицензия MIT для кода и документации. Copyright holder: `vampsolja`.
- **2026-12-09 — T02.** 4 изменившихся источника проверены, baseline обновлён, advisory не потребовался.

## Блокеры

- **T06 — legal review.** Подготовка tracker не блокируется, но финальные выводы делает профильный специалист. До этого статус остаётся `pending counsel` или `not assessed`.
- **Публичный репозиторий.** История коммитов доступна всем; секреты и личные материалы в историю запрещены.
- **T23 — docs site.** Нужен доступ к PyPI (MkDocs и тема) и явное разрешение на deploy; без этого возможен только локальный статический build после установки зависимостей.
- **Публичный репозиторий (2026-12-11).** Репозиторий переведён в public владельцем; в историю нельзя добавлять секреты и личные материалы.

## Критерии готовности релиза

### v0.1.0-preview

- Все P0 закрыты или waived с владельцем и датой.
- Аудит и release notes: [release-audit-0.1.0-preview.md](release-audit-0.1.0-preview.md).
- `automate.py` PASS.
- Есть LICENSE, SECURITY, CONTRIBUTING, CHANGELOG.
- README отвечает на 5 вопросов.
- Нет секретов, локальных путей и красных проверок.
- Legal review либо закрыт, либо явно ограничивает release.

### v1.0.0

- Все P1/P2 закрыты или waived.
- CI зелёный, включая reference review, lint, типы и coverage.
- Есть runnable example и измеренный case study.
- Docs site собирается и деплоится; English summary доступен.
- JSON Schema и CLI UX готовы.
- Трендовые пробелы закрыты или явно вынесены за scope с владельцем.
- Review: self-review по чек-листу ([self-review-1.0.0](self-review-1.0.0.md)); внешнее review — рекомендация на следующий major.

## Правила выполнения задач

### Документация

- Русский язык, английские названия API и терминов сохраняются.
- Внутренние ссылки относительные; внешние адреса в Markdown не добавляются до `T07`.
- Нет меняющихся цен, рейтингов, модельных таблиц и тарифов.
- Утверждения маркируются по `docs/QUALITY.md`.
- Быстро меняющиеся страницы обновляются в `docs/MAINTENANCE.md`.
- После правок запускается `python3 scripts/check_docs.py`.

### Код

- Сохраняется стиль окружающего кода, добавляются тесты.
- Сначала узкие проверки, затем полный набор unit-тестов.
- Новые runtime-зависимости не добавляются.
- Dev-зависимости только pinned, документированные и после разрешения.
- Обновляются `--help`, README и CHANGELOG, если меняется поведение.

### CI и безопасность

- Минимальные `permissions`.
- Actions закрепляются по SHA.
- Секреты не попадают в логи и артефакты.
- Сетевые проверки выносятся в отдельный opt-in job; unit-тесты работают offline.
- Для новых actions и зависимостей нужно разрешение человека.

## Формат записи в журнал

После каждой задачи в `docs/plans/remediation-log.md` добавляется запись:

```text
## YYYY-MM-DD — Txx — done|blocked|waived

Что изменено:
- ...

Проверки:
- команда -> exit code -> ключевой вывод

Evidence:
- ...

Остаточный риск / ограничения:
- ...

Rollback:
- ...

Следующая задача:
- Tyy (не начинать в этом запуске)
```

## Следующий шаг

- `T29` закрыта: разрешение владельца получено, проведён полный прогон, созданы tag `v0.1.0-preview` и GitHub release.
- Аудит и release notes: [release-audit-0.1.0-preview.md](release-audit-0.1.0-preview.md).
- `T10`, `T23`, `T24`, `T27` и `T28` закрыты 2026-12-11; решения зафиксированы в журнале.
- `T30` в процессе: `v1.0.0` релизится после зелёных проверок и CI по решению владельца.
- Tag, GitHub release и публикация запрещены без отдельного разрешения.
