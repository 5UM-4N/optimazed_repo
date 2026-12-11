# Release audit: 0.1.0-preview

- Статус: release выполнен 2026-12-11 (tag и GitHub release); аудит сохраняется как evidence.
- Дата: 2026-12-11.
- Владелец решения: `vampsolja`.
- Риск: medium; tag и GitHub release без публикации пакета и deploy.
- Связанная задача: `T29` в [реестре ремедиации](remediation.md).

## Границы релиза

Релиз `0.1.0-preview` означает Git tag и GitHub release для текущего состояния `main`. В него не входят:

- публикация в PyPI;
- deploy docs site (`T23` заблокирована);
- tag `v1.0.0` и внешний review (`T27`);
- юридические выводы по `T06`.

## Идентичность версии

| Проверка | Значение | Результат |
|---|---|---|
| `pyproject.toml` | dynamic version из `sdlc.__version__` | корректно |
| `scripts/sdlc.py` | `0.1.0` | корректно |
| `CHANGELOG.md` | `0.1.0` от 2026-12-09 и раздел Unreleased | требует release notes |
| README | preview `0.1.0` | корректно |
| Python | `requires-python >=3.12` | локально проверено на 3.12.16 |
| Entry point | `sdlc` | CI собрал editable wheel и выполнил `sdlc --version` |

## Локальные gates

Проверки выполнены на commit `0879771` до audit-правок; после исправления CI smoke их нужно повторить.

| Gate | Команда | Результат |
|---|---|---|
| Docs | `python3 scripts/check_docs.py` | 123 Markdown-файла, pass |
| Markdown | `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` | 121 файл, 0 issues |
| Tests | `python3 -m unittest discover -s tests -p 'test_*.py'` | 200 тестов, OK |
| Tests on 3.12 | то же через Python 3.12.16 | 200 тестов, OK |
| SDLC | `python3 scripts/sdlc.py check --all` | gates pass/waived |
| Secrets | `python3 scripts/secret_scan.py` | 209 файлов, 0 находок |
| References | `python3 scripts/reference_review.py --check` | 32 fingerprints, 0 changed/new/missing, 13 pending content review |
| Automation | `python3 scripts/automate.py` | pass |
| RAG eval | `python3 examples/rag-real/rag.py eval` | hybrid hit@1 0.79, hit@3 1.00, MRR 0.89 |

## CI

Актуальный статус:

| Workflow | Результат | Комментарий |
|---|---|---|
| Quality | success | packaging smoke проверяет `status` с кодом `3` и `check --json` с кодом `1` |
| CodeQL | success | code scanning включён; открытых предупреждений нет, первые 5 найденных закрыты правками кода |

На `0879771` Quality падал на packaging: smoke не ожидал документированный код `3`; исправление проверено зелёным запуском. CodeQL падал из-за того, что code scanning недоступен приватному репозиторию без GitHub Advanced Security; репозиторий стал публичным, code scanning включён, workflow CodeQL перезапущен и завершён успешно.

## P0 readiness

| Задача | Статус | Комментарий |
|---|---|---|
| T00 | done | реестр и baseline |
| T01 | done | MIT, copyright holder `vampsolja` |
| T02 | done | reference review, baseline |
| T03 | done | packaging и entry point |
| T04 | done | product scaffolding |
| T05 | done | README и positioning preview |
| T06 | done с ограничением | вопросы counsel подготовлены; ответы не получены |
| T29 | in progress | аудит готов; tag и release ждут разрешения |

## Блокеры выпуска

1. **Разрешение владельца.** Нужно явное разрешение на tag `v0.1.0-preview` и GitHub release.
2. **Юридическая граница.** `T06` остаётся `pending counsel`; release notes и документация не должны создавать впечатление юридической оценки.
3. **Docs site.** `T23` не входит в preview; deploy требует отдельных зависимостей и разрешения.
4. **Публичный репозиторий.** С 2026-12-11 репозиторий публичный; история коммитов доступна всем, поэтому перед tag нельзя коммитить секреты и личные материалы.

## Release notes (черновик)

### Added

- AI SDLC control plane: этапы, gates, evidence, шаблоны и CLI `sdlc`.
- JSON Schema `task.json`, структурная валидация и миграция schema v1 → v2.
- CLI-контракт: `init`, `check`, `status`, `learn`, `migrate`, `--json` и стабильные коды выхода.
- Офлайн RAG-пример с hybrid retrieval, rerank, access filtering и eval.
- RAG-пример на реальном корпусе: on-device embeddings, SQLite-векторы, BM25 и entity graph.
- Офлайн agent/eval-пример с fake tools, allowlist и трассировкой.
- Cost harness без цен и валют.
- Case study покрытия quality gates на синтетических пробах.

### Documentation

- Практические руководства по training/PEFT, multimodal, A2A, computer use, SLM/on-device, long context, observability, guardrails, spec-driven разработке и AI product UX.
- Реестр 32 первичных источников с fingerprints и журналом review.
- Legal/compliance tracker с вопросами для counsel без юридических выводов.

### Quality

- Supply chain: SHA-пины GitHub Actions, Dependabot, CodeQL workflow, локальный secret scan.
- Markdownlint, docs check, tests и детерминированная автоматизация.
- MIT license и third-party inventory.

## Rollback

До публикации: удалить tag и GitHub release, вернуть `T29` в `todo`. Код не меняется.

После ошибочного tag: создать новый patch/preview tag; не переписывать историю `main`. Пакет в PyPI не публикуется, поэтому отзыв версии не требуется.

## Вердикт

Разрешение владельца получено 2026-12-11. Перед tag выполнен полный прогон по репозиторию: compileall на Python 3.9 и 3.12, 200 тестов на обеих версиях, check_docs, markdownlint, secret scan, reference review, automate, SDLC check и smoke всех примеров. Tag и GitHub release созданы после зелёного CI. Для `v1.0.0` проект не готов: нет внешнего reviewer, docs site, ответов counsel и полного CI-истории.
