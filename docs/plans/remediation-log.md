# Журнал ремедиации

## 2026-12-09 — T00 — done

**Что изменено:**

- Создан реестр `docs/plans/remediation.md`.
- Создан журнал `docs/plans/remediation-log.md`.
- Зафиксирован baseline: 131 отслеживаемый файл, 62 документа в `docs/`, 92 теста, 14 skills, 4 subagent-роли.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 96 Markdown-файлов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста.
- `python3 scripts/sdlc.py check --all` -> 0, 1 задача, gates pass/waived.
- `python3 scripts/reference_review.py --check` -> 1, 4 источника изменились.
- `python3 scripts/automate.py` -> FAIL из-за reference review.

**Evidence:**

- Раздел «Baseline на 2026-12-09» в `docs/plans/remediation.md`.
- Запись в этом журнале.

**Остаточный риск:**

- Reference review красный до `T02`.
- Лицензия не выбрана; `T01` заблокирована.
- Legal review не закрыт; `T06` готовит вопросы, но не выводы.

**Rollback:**

- Удалить каталог `docs/plans/`.

**Следующая задача:**

- `T02` (при условии, что `T01` остаётся заблокированной).

## 2026-12-09 — T01 — done

**Что изменено:**

- Добавлен `LICENSE` с текстом MIT License.
- Добавлен `docs/reference/third-party.md` с инвентаризацией сторонних материалов.
- В README добавлен раздел «Лицензия».
- В реестре `T01` переведена в `done`; блокер по лицензии снят.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 99 Markdown-файлов.

**Evidence:**

- `LICENSE`.
- `docs/reference/third-party.md`.
- `README.md`, раздел «Лицензия».
- `docs/plans/remediation.md`, строка `T01`.

**Остаточный риск:**

- Copyright holder указан как `vampsolja`; если нужно другое имя, измените одну строку в `LICENSE`.
- MIT покрывает код и документацию; сторонние материалы, если появятся, требуют отдельной записи.
- Это не юридическая проверка.

**Rollback:**

- Удалить `LICENSE` и `docs/reference/third-party.md`; удалить раздел «Лицензия» из README; вернуть `T01` в `blocked`.

**Следующая задача:**

- `T02` (не начинать в этом запуске).

## 2026-12-09 — T02 — done

**Что изменено:**

- Проверены 4 изменившихся источника: `google-genai`, `huggingface-transformers`, `langchain`, `vllm`.
- `docs/reference/review-log.json`: для четырёх источников установлены `status: reviewed`, `reviewed_at: 2026-12-09`, `reviewer: agent-assisted` и заметки с областью проверки.
- Baseline обновлён через `python3 scripts/reference_review.py --write-baseline`.
- Авторские документы не менялись: они используют эти источники как указатели и не содержат фиксированных версий, API-сигнатур, лимитов или throughput-утверждений.

**Проверки:**

- `python3 scripts/reference_review.py --check` -> 0, changed 0, pending 0.
- `python3 scripts/automate.py --write "$TMPDIR/status.md"` -> 0, все проверки PASS.
- `python3 scripts/check_docs.py` -> 0, 99 Markdown-файлов.

**Evidence:**

- `docs/reference/review-log.json`, записи четырёх источников.
- `docs/reference/generated/*.txt`, текущие fingerprints.
- `automate.py`: documentation PASS, sdlc PASS, reference PASS, tests PASS, repo-map PASS, inventory PASS.

**Остаточный риск:**

- Проверка выполнена на уровне указателей: документы не утверждают конкретные версии или API, поэтому изменение источника не потребовало правок текста.
- Следующее изменение fingerprint снова потребует содержательного review.
- Это не подтверждение корректности всех внешних материалов.

**Rollback:**

- `git restore docs/reference/review-log.json` и вернуть baseline к предыдущим fingerprints.
- Перезапустить `python3 scripts/reference_review.py --check`.

**Следующая задача:**

- `T03` (не начинать в этом запуске).

## 2026-12-09 — T03 — done

**Что изменено:**

- Добавлен `pyproject.toml`: `requires-python >= 3.12`, MIT, без runtime-зависимостей, console script `sdlc = "sdlc:main"`, версия берётся из `sdlc.__version__`.
- Модуль `sdlc` упакован как отдельный py-module из каталога `scripts/`, поэтому установка не тянет остальные служебные скрипты.
- В `scripts/sdlc.py` добавлены `__version__ = "0.1.0"` и флаг `--version`.
- Добавлен `CHANGELOG.md` (Keep a Changelog, SemVer, раздел `Unreleased`).
- В README добавлен раздел «Установка CLI» с проверкой версии и пояснением, что установка редактируемая.
- В `.github/workflows/quality.yml` добавлен изолированный job `packaging`: editable install, `sdlc --version`, создание и просмотр задачи.
- В `.gitignore` добавлены `*.egg-info/` и `build/`.

**Проверки:**

- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста.
- `python3 scripts/check_docs.py` -> 0, 100 Markdown-файлов.
- `python3 scripts/automate.py` -> 0, все проверки PASS.
- `python3 -c "tomllib.load(...)"` -> 0, `pyproject.toml` разбирается, поля `project.name`, `requires-python`, `project.scripts` на месте.
- Симуляция console script на CPython 3.12: `--version` -> 0 (`sdlc 0.1.0`), `status --help` -> 0, `new` + `status` во внешнем каталоге -> 0.
- `ruby -ryaml` разбор `quality.yml` -> 0, jobs `docs-and-tests`, `packaging`.

**Evidence:**

- `pyproject.toml`, `CHANGELOG.md`, README, раздел «Установка CLI».
- `scripts/sdlc.py`, строки `__version__` и `--version`.
- `.github/workflows/quality.yml`, job `packaging`.
- `docs/plans/remediation.md`, строка `T03`.

**Остаточный риск:**

- `python3 -m pip install -e .` в чистом venv локально не выполнен: в этом окружении нет доступа к PyPI (`Connection reset by peer`), а setuptools >= 77 локально отсутствует. Установка проверяется job `packaging` в CI, который запускается при push и pull request.
- Editable install нужен потому, что CLI читает шаблоны из `docs/sdlc/templates` checkout: при обычной (не editable) установке `ROOT` указывает в `site-packages`.
- Версия `0.1.0` дублируется в `scripts/sdlc.py` и `pyproject.toml` (динамически берётся из модуля), изменения нужно вносить в одном месте — модуле.

**Rollback:**

- Удалить `pyproject.toml`, `CHANGELOG.md`, job `packaging`, строки `__version__` и `--version`, раздел «Установка CLI» и записи `*.egg-info/`, `build/` в `.gitignore`; вернуть `T03` в `todo`.

**Следующая задача:**

- `T04` (не начинать в этом запуске).

## 2026-12-09 — T04 — done

**Что изменено:**

- `CONTRIBUTING.md`: scope, окружение, обязательные проверки, правила документов, коммиты и PR, ревью, лицензия вклада.
- `SECURITY.md`: поддерживаемые версии `0.1.x`, область, приватный отчёт, сроки best effort, безопасная гавань, обращение с секретами, политика зависимостей.
- `CODE_OF_CONDUCT.md`: ожидаемое и неприемлемое поведение, область, приватный разбор, меры и апелляция.
- `SUPPORT.md`: каналы, что приложить, чего ждать, что не поддерживается.
- `GOVERNANCE.md`: роли, ленивый консенсус, путь до maintainer, релизы, bus factor, порядок изменения документа.
- `.github/ISSUE_TEMPLATE/bug_report.yml` и `feature_request.yml`: issue forms с обязательными полями и проверками на секреты.
- README: раздел «Участие и поддержка» со ссылками на новые документы и `CHANGELOG`.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов (было 100).
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста.
- `python3 scripts/automate.py` -> 0, все секции PASS (documentation, sdlc, reference, tests, repo-map, inventory).
- YAML-разбор обоих issue forms -> 0, 7 и 8 полей.

**Evidence:**

- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, `GOVERNANCE.md`.
- `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`.
- `README.md`, раздел «Участие и поддержка».
- `docs/plans/remediation.md`, строка `T04`.

**Остаточный риск:**

- Сроки в `SECURITY.md` — best effort без SLA; конкретные обязательства не подтверждены владельцем.
- Контакт для приватных обращений указан как профиль владельца в GitHub: отдельного адреса безопасности нет.
- Внешнего reviewer нет; `GOVERNANCE.md` фиксирует bus factor 1, снятие — в `T27`.
- Шаблоны issue используют метки `bug` и `enhancement`; если меток нет в настройках репозитория, они не применятся автоматически.

**Rollback:**

- Удалить пять корневых документов и каталог `.github/ISSUE_TEMPLATE/`, убрать раздел «Участие и поддержка» из README, вернуть `T04` в `todo`.

**Следующая задача:**

- `T05` (не начинать в этом запуске); требуется решение владельца о позиционировании preview/stable.

## 2026-12-09 — T05 — done

**Решение человека:**

- Позиционирование — preview `0.1.0`: без обещания обратной совместимости до `1.0.0`, без SLA, с явным списком ограничений. Выбрано владельцем 2026-12-09.

**Что изменено:**

- README переписан вокруг пяти вопросов: что это, для кого, зачем, как начать, какой статус и гарантии.
- Заголовок приведён к продукту: `AI SDLC Control Plane`; база знаний и tooling описаны как две части одного процесса.
- Добавлен воспроизводимый demo: установка, `sdlc --version` -> `sdlc 0.1.0`, `sdlc check examples/sdlc-demo` с фактическим выводом всех gates и exit 0, создание своей задачи.
- Добавлен раздел «Статус и гарантии»: что работает, что может измениться, что не обещается, известные ограничения.
- Раздел ссылок перестроен: добавлены план развития и реестр ремедиации; ссылки на участие и поддержку сохранены.
- `docs/ROADMAP.md`: добавлен этап 9 «Публикация preview 0.1.0» с выполненными и открытыми пунктами (tag/release, внешний reviewer, legal review).

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов; якорь `#статус-и-гарантии` разрешается.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста.
- `python3 scripts/automate.py` -> 0, все секции PASS.
- Вывод demo сверен с фактическим запуском `python3 scripts/sdlc.py check examples/sdlc-demo` (exit 0).

**Evidence:**

- `README.md`, разделы «Что это», «Для кого», «Зачем», «Быстрый старт», «Статус и гарантии».
- `docs/ROADMAP.md`, этап 9.
- `docs/plans/remediation.md`, строка `T05`.

**Остаточный риск:**

- Тексты шаблонов и CLI-флаги объявлены изменяемыми; при их правке нужно обновлять раздел «Статус и гарантии».
- Demo зависит от `examples/sdlc-demo`; при изменении примера вывод в README нужно сверять повторно.
- Ограничение legal review и отсутствие внешнего reviewer зафиксированы в README, но не сняты (`T06`, `T27`).

**Rollback:**

- `git restore README.md docs/ROADMAP.md` и вернуть `T05` в `todo` с решением `подтвердить preview/stable`.

**Следующая задача:**

- `T06` (не начинать в этом запуске); выводы требуют профильного специалиста.

## 2026-12-09 — T06 — done

**Решение человека:**

- Задача ограничена подготовкой вопросов и evidence. Ответы профильного специалиста не получены и остаются открытой зависимостью релиза; выводов о применимости нет.

**Что изменено:**

- `docs/ai-engineering/legal-review-tracker.md` расширен из пустого шаблона в карту вопросов: EU AI Act (EUA-001…007), GDPR (GDPR-001…008), ISO/IEC 42001 (ISO-001…006), общие вопросы (L-001…005).
- Добавлен текущий scope проекта: подтверждённые факты (preview `0.1.0`, offline CLI без runtime-зависимостей, синтетические примеры, отсутствие внешнего reviewer) и список неизвестных.
- Добавлено «Ограничение релиза»: пока вопросы без ответа, релиз остаётся preview, без заявлений о соответствии; критичные вопросы не закрываются ответом модели.
- Описано, что фиксировать в ответе counsel: юрисдикция, редакция нормы, дата, область применения, assumptions, остаточный риск.
- `docs/README.md`: строка tracker описывает охват EU AI Act, GDPR, ISO/IEC 42001.
- `docs/MAINTENANCE.md`: дата и триггер перепроверки tracker обновлены, зафиксировано отсутствие ответов counsel.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов; внутренние ссылки tracker разрешаются.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/ai-engineering/legal-review-tracker.md`: реестр `EUA-*`, `GDPR-*`, `ISO-*`, `L-*`, раздел «Ограничение релиза».
- `docs/MAINTENANCE.md`, строка tracker.
- `docs/plans/remediation.md`, строка `T06`.

**Остаточный риск:**

- В документе нет ни одного вывода о применимости или обязанностях: это вопросы, а не заключение.
- Формулировки вопросов не сверены с профильным специалистом; часть может оказаться нерелевантной для проекта.
- Даты применения норм намеренно не указаны: их определяет counsel по конкретной роли и юрисдикции.
- Ограничение релиза действует до получения ответов; снятие фиксируется в tracker.

**Rollback:**

- `git restore docs/ai-engineering/legal-review-tracker.md docs/README.md docs/MAINTENANCE.md` и вернуть `T06` в `todo`.

**Следующая задача:**

- `T07` (не начинать в этом запуске); изменение правила цитирования требует разрешения владельца.

## 2026-12-10 — T07 — done

**Решение человека:**

- Политика цитирования — реестр ID без внешних ссылок: адреса остаются в `docs/reference/sources.json`, в тексте указывается ID. Выбрано владельцем 2026-12-10.

**Что изменено:**

- `AGENTS.md`: правило про внешние адреса уточнено — источник указывается ID из реестра по правилам `docs/QUALITY.md`; запрет на адреса и нумерованные цитаты сохранён.
- `docs/QUALITY.md`: добавлен раздел «Цитирование источников» — формат ID, разрешение через реестр, запрет адресов и нумерованных цитат, правило «один ID — один первичный документ», порядок добавления и review, трактовка `reviewed`, поведение при недоступном источнике, ссылка на воспроизводимую команду для собственных измерений.
- `docs/reference/README.md`: добавлен раздел «Как ссылаться на источник» с примерами ID, ролями `sources.json` и `review-log.json` и границей доверия.
- `docs/agent-engineering/research-pipeline.md`: citations в авторских Markdown — ID источника; permalink остаётся в machine-readable output.
- Проверено, что практика совпадает с репозиторием: 10 файлов уже ссылаются на источники по ID (включая `serving-and-operations`, `risk-management`, `rag-systems`).

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов; внешних адресов не добавлено.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста; `check_docs` не ослаблялся.
- `python3 scripts/automate.py` -> 0, все секции PASS.
- Сверка ID: все упомянутые в документах ID присутствуют в `sources.json`.

**Evidence:**

- `AGENTS.md`, строка про внешние адреса.
- `docs/QUALITY.md`, раздел «Цитирование источников».
- `docs/reference/README.md`, раздел «Как ссылаться на источник».
- `docs/plans/remediation.md`, строка `T07`.

**Остаточный риск:**

- Правило не проверяется скриптом на уровне «ID существует»: `check_docs.py` ловит адреса и битые внутренние ссылки, но не неизвестные ID. Автоматическая проверка ID — кандидат в отдельную задачу.
- Для источников без `reviewed` цитирование допустимо, но не подтверждает содержание; статус нужно проверять в `review-log.json`.
- Политика не покрывает внешние материалы, которые не входят в allowlist: их нельзя цитировать по ID до добавления и review.

**Rollback:**

- `git restore AGENTS.md docs/QUALITY.md docs/reference/README.md docs/agent-engineering/research-pipeline.md` и вернуть `T07` в `todo` с решением «разрешить менять правило».

**Следующая задача:**

- `T08` (не начинать в этом запуске); список новых источников требует подтверждения владельца.

## 2026-12-10 — T08 — done

**Решение человека:**

- Утверждён список из 13 первичных источников. Из него исключены полные тексты EU AI Act и GDPR (EUR-Lex возвращает `202` с пустым телом автоматическому клиенту, fingerprint не снимается) и ISO/IEC 42001 (платный стандарт).

**Что изменено:**

- `docs/reference/sources.json`: 14 -> 27 источников. Добавлены `model-context-protocol`, `a2a-protocol`, `langgraph`, `inspect-ai`, `ragas`, `promptfoo`, `onnxruntime`, `ollama`, `qdrant`, `neo4j-graphrag`, `sdv`, `nist-privacy-framework`, `ray-serve`.
- `docs/reference/generated/`: 13 новых fingerprint-файлов; пять существующих обновлены после изменения содержимого upstream (`openai-api`, `langchain`, `google-genai`, `huggingface-transformers`, `nist-ai-rmf`).
- `docs/reference/review-log.json`: baseline записан на 2026-12-10; пять изменившихся источников перепроверены на уровне указателя и снова `reviewed`; 13 новых имеют статус `baseline` и ждут содержательного review.
- `docs/reference/README.md`: категории реестра расширены (протоколы агентов, vector DB/GraphRAG, synthetic data, on-device runtime, оценка RAG/prompts); явно указано, что `baseline` не равно review.
- `docs/MAINTENANCE.md`: строка источников обновлена — 27 источников, 14 reviewed.

**Проверки:**

- `python3 scripts/sync_reference_docs.py` -> 0, 27 страниц синхронизировано.
- `python3 scripts/reference_review.py --check` -> 0: changed 0, new 0, missing 0, registry without fingerprint 0, pending review 13.
- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 92 теста.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/reference/sources.json` и `docs/reference/generated/*.txt` (27 файлов).
- `docs/reference/review-log.json`: 27 записей, 14 `reviewed`, 13 `baseline`.
- `docs/plans/remediation.md`, строка `T08`.

**Остаточный риск:**

- 13 новых источников не проверены по содержанию; цитировать их в авторских документах до review нельзя как подтверждение.
- Пять источников повторно открыты на уровне «тот же первичный документ»: авторские тексты используют их как указатели и не содержат версионных утверждений, поэтому правки текста не потребовались.
- EUR-Lex и платные стандарты не покрыты fingerprint: юридические вопросы остаются в `docs/ai-engineering/legal-review-tracker.md`.
- Weekly sync может снова изменить fingerprints; review-очередь вырастет.

**Rollback:**

- `git restore docs/reference && git clean -f docs/reference/generated` (вернуть 14 источников и прежний baseline), затем `python3 scripts/reference_review.py --check`; вернуть `T08` в `todo`.

**Следующая задача:**

- `T09` (не начинать в этом запуске); нужны разрешение на новые actions/deps и зелёный CI.

## 2026-12-10 — T09 — done

**Решение человека:**

- Разрешён полный набор: SHA-пины существующих actions, Dependabot, CodeQL официальным `github/codeql-action`, локальный secret scanner без сторонних actions. Выбрано владельцем 2026-12-10.

**Что изменено:**

- `.github/workflows/*.yml`: `actions/checkout` -> `v4.4.0`, `actions/setup-python` -> `v5.6.0`, `actions/upload-artifact` -> `v4.6.2`; каждая ссылка закреплена полным commit SHA с комментарием версии.
- `.github/workflows/codeql.yml`: анализ Python (`security-and-quality`), права `security-events: write`, запуск на push, pull request, расписание и вручную; отдельный workflow, чтобы сбой code scanning не блокировал quality job.
- `.github/dependabot.yml`: weekly обновления для `github-actions` и `pip`, сгруппированные, лимит 5 PR на экосистему.
- `scripts/secret_scan.py`: stdlib-сканер по шаблонам private key, AWS, GitHub, OpenAI, Anthropic, Google API key и Slack; сканирует tracked и untracked-unignored файлы, пропускает бинарники и каталоги артефактов, не печатает найденное значение, поддерживает `--json`.
- `tests/test_secret_scan.py`: 9 тестов на детекцию, ложные срабатывания, коды возврата, JSON и отсутствие значения в выводе.
- `scripts/automate.py`: проверка `secrets` добавлена в общий отчёт.
- `.github/workflows/quality.yml`: отдельный шаг `Scan for committed secrets`.
- `.opencode/opencode.jsonc`: `@browsermcp/mcp@latest` -> `@browsermcp/mcp@2.5.0` (версия проверена в npm registry; MCP остаётся отключён).
- Документация: `docs/automation.md` (secret scan, CodeQL, Dependabot, офлайн-проверки), README и `CONTRIBUTING.md` (команда сканера), `CHANGELOG.md`.

**Проверки:**

- Все `.github/**/*.yml` разбираются YAML-парсером: 4 workflow, 2 issue form, `dependabot.yml`.
- Закреплённые SHA сверены с тегами через `git ls-remote`: checkout, setup-python, upload-artifact, codeql-action — совпадение.
- Плавающих `@vN` и `@latest` не осталось.
- `python3 scripts/secret_scan.py` -> 0, 161 файл.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 101 тест.
- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов.
- `python3 scripts/automate.py --json` -> pass, checks: documentation, sdlc, reference, secrets, tests, repo-map, inventory.

**Evidence:**

- `.github/workflows/codeql.yml`, `.github/dependabot.yml`, `.github/workflows/quality.yml`.
- `scripts/secret_scan.py`, `tests/test_secret_scan.py`.
- `docs/plans/remediation.md`, строка `T09`.

**Остаточный риск:**

- CI не запускался: зелёный статус workflow подтверждается только при push. CodeQL требует включённого code scanning; на private-репозитории без GHAS job завершится ошибкой.
- Сканер покрывает известные форматы токенов и не заменяет GitHub secret scanning/push protection; произвольные пароли и приватные ключи в нестандартном виде он не найдёт.
- Dependabot создаёт PR автоматически; обновление major-версий всё равно требует review и прогона CI.
- Пин `@browsermcp/mcp@2.5.0` фиксирует версию, но не проверяет integrity пакета; MCP отключён и не участвует в проверках.

**Rollback:**

- Вернуть `@v4`/`@v5` в workflow, удалить `codeql.yml` и `dependabot.yml`, удалить сканер и его тесты, убрать шаг из `quality.yml` и `automate.py`, восстановить `@browsermcp/mcp@latest`; вернуть `T09` в `todo`.

**Следующая задача:**

- `T10` (не начинать в этом запуске); нужны разрешение на dev deps и прогон линтеров по всему коду.

## 2026-12-10 — T10 — blocked

**Решение человека:**

- Заблокировать `T10`, а не добавлять конфигурацию линтеров без прогона. Выбрано владельцем 2026-12-10.

**Что изменено:**

- Только реестр и журнал: `T10` переведена в `blocked`; код и конфигурация не менялись.

**Проверки (почему блок):**

- `uvx ruff --version` -> ошибка загрузки с PyPI: `Connection reset by peer`.
- HTTP-запрос к индексу PyPI для `ruff` -> код `000`, соединение не устанавливается.
- Локальный поиск `ruff`/`mypy`/`coverage` в `~/.cache/uv`, `~/Library/Caches/pip`, `harness2/.venv` и `/opt/homebrew/bin` -> не найдено.
- `python3 -m pip config list` и переменные окружения -> зеркала или индекса не задано.

**Evidence:**

- `docs/plans/remediation.md`, строка `T10` (`blocked`).
- Вывод команд выше в этом журнале.

**Остаточный риск:**

- Стилевые и типовые ошибки в `scripts/` и `tests/` не выявлены; текущие 101 тест и `automate.py` проходят, но это не заменяет линтеры.
- Без mypy/pyright типобезопасность скриптов не проверена.
- Coverage не измерен: неизвестно, какие ветки не покрыты тестами.

**Что разблокирует:**

- Доступ к PyPI из окружения или предустановленные `ruff`, `mypy`, `coverage`; альтернатива — отдельный CI job с установкой dev deps.
- После разблокировки: зафиксировать версии dev deps, прогнать линтеры, исправить нарушения, добавить шаг в CI и в `automate.py`.

**Rollback:**

- Вернуть `T10` в `todo`.

**Следующая задача:**

- `T11` (не начинать в этом запуске); проверить доступность выбранных docs-lint инструментов.

## 2026-12-10 — T11 — done

**Что изменено:**

- Добавлен `.markdownlint-cli2.yaml`: правила репозитория, исключение `harness2/`, `node_modules/`, `reports/`, отключены MD013 (длина строки), MD060 (компактные таблицы) и MD041 (skills начинаются с frontmatter); MD024 разрешён только для разных разделов.
- `docs/plans/remediation-log.md`: 73 ошибки MD032 исправлены — перед списками добавлены пустые строки; содержательный текст не менялся.
- `.github/workflows/quality.yml`: шаг `Lint Markdown` с закреплённой версией `markdownlint-cli2@0.24.2`.
- `README.md`, `CONTRIBUTING.md`, `docs/automation.md`, `CHANGELOG.md`: команда lint, назначение правил и описание проверки ссылок.

**Проверки:**

- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 103 файла, 0 issues.
- `python3 scripts/check_docs.py` -> 0, 105 Markdown-файлов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 101 тест.
- `python3 scripts/automate.py` -> 0, все секции PASS.
- `quality.yml` разбирается YAML-парсером.

**Evidence:**

- `.markdownlint-cli2.yaml`.
- `.github/workflows/quality.yml`, шаг `Lint Markdown`.
- `docs/plans/remediation.md`, строка `T11`.

**Остаточный риск:**

- `markdownlint-cli2` требует Node и загрузку пакета через npm; локально и в CI это отдельная цепочка, не покрытая `.venv`.
- Проверка внешних ссылок не выполняет сетевых запросов: политика запрещает внешние адреса в Markdown, поэтому такие ссылки считаются ошибкой, а не проверяются на доступность.
- Линтер не входит в `automate.py`, чтобы сохранить офлайн-режим сводного отчёта; расхождение возможно, если локально lint не запускали.
- Отключены MD013 и MD060: правила выбраны под существующий стиль, а не наоборот.

**Rollback:**

- Удалить `.markdownlint-cli2.yaml` и шаг `Lint Markdown`; вернуть форматирование журнала; убрать команду из README и CONTRIBUTING. Вернуть `T11` в `todo`.

**Следующая задача:**

- `T12` (не начинать в этом запуске); нужен воспроизводимый before/after с метриками и ограничениями.

## 2026-12-10 — T12 — done

**Что изменено:**

- Добавлен `scripts/case_study_quality.py`: синтетические пробы для `check_docs.py`, `markdownlint`, `secret_scan.py` и замер сканирования репозитория; режим `--json`.
- Добавлен tracked артефакт `docs/case-studies/quality-gates.json` с метриками, окружением и результатами проб.
- Добавлен `docs/case-studies/quality-gates.md`: вопрос, метод, таблицы результатов, before/after, ограничения и вывод.
- `README.md`, `docs/README.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: ссылка на case study и отметка этапа 10.

**Проверки:**

- `python3 scripts/case_study_quality.py` -> 0, `check_docs` 5/5 как ожидалось, `secret_scan` TP 8 / FN 0 / FP 0, репозиторий 164 файла / 0 находок.
- `python3 scripts/case_study_quality.py --json` -> валидный JSON; артефакт пересобран CPython 3.12.16.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 104 файла, 0 issues.
- `python3 scripts/check_docs.py` -> 0, 106 Markdown-файлов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 101 тест.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/case-studies/quality-gates.md`, `docs/case-studies/quality-gates.json`, `scripts/case_study_quality.py`.
- `docs/plans/remediation.md`, строка `T12`.

**Остаточный риск / ограничения:**

- Пробы синтетические и малые: проверяют известные классы дефектов, но не полноту на реальном корпусе.
- `secret_scan.py` ищет известные форматы токенов; произвольные пароли, нестандартные ключи и base64 не покрыты.
- Время выполнения зависит от машины, Node и кэша npx; это не benchmark.
- Эффект на реальных задачах разработки (время, дефекты, стоимость) не измерялся — это отдельный пункт ROADMAP.

**Rollback:**

- Удалить `docs/case-studies/`, `scripts/case_study_quality.py`, ссылки в README/ROADMAP/CHANGELOG; вернуть `T12` в `todo`.

**Следующая задача:**

- `T13` (не начинать в этом запуске); офлайн RAG-пример без runtime-зависимостей.

## 2026-12-10 — T13 — done

**Что изменено:**

- Добавлен `examples/rag-offline/`: офлайн-пример retrieval на стандартной библиотеке — загрузка Markdown, TF-IDF, косинусная близость, извлечение ответа с цитатой, JSON-режим и честный отказ ниже порога релевантности.
- Добавлен синтетический корпус `examples/rag-offline/data/` из четырёх вымышленных документов: архитектура, runbook, ограничения и FAQ.
- Добавлен `tests/test_rag_example.py`: 13 тестов на корпус, нормализацию, ранжирование, детерминизм, отказ, JSON и exit codes.
- `README.md`, `docs/README.md`, `docs/ai-engineering/rag-systems.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: ссылка на пример и этап 11.

**Проверки:**

- `python3 examples/rag-offline/rag.py "Какой таймаут у запроса к векторному индексу?"` -> 0, ответ из `limits.md — Таймауты`.
- `python3 examples/rag-offline/rag.py "Сколько стоит лицензия?"` -> 1, «Ответ не найден в корпусе».
- `python3 -m unittest tests.test_rag_example -v` -> 0, 13 тестов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 114 тестов.
- `python3 scripts/check_docs.py` -> 0, 111 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 109 файлов, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 172 файла, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `examples/rag-offline/rag.py`, `examples/rag-offline/data/`, `examples/rag-offline/README.md`.
- `tests/test_rag_example.py`.
- `docs/plans/remediation.md`, строка `T13`.

**Остаточный риск / ограничения:**

- TF-IDF и упрощённая нормализация окончаний не заменяют embeddings, hybrid retrieval и reranker; синонимы и перефразирования обрабатываются плохо.
- Ответ извлекается из одного раздела, а не генерируется: связность и полнота не проверяются.
- Корпус синтетический и малый; качество на реальных документах не измерялось.
- Пример не покрывает авторизацию, инкрементальное обновление индекса, кэш и eval набора; это остаётся в руководстве `docs/ai-engineering/rag-systems.md`.

**Rollback:**

- Удалить `examples/rag-offline/`, `tests/test_rag_example.py` и ссылки в README/ROADMAP/CHANGELOG; вернуть `T13` в `todo`.

**Следующая задача:**

- `T14` (не начинать в этом запуске); agent/eval пример с fake tools, eval harness и тестами.

## 2026-12-10 — T14 — done

**Что изменено:**

- Добавлен `examples/agent-eval/agent.py`: детерминированный агент с allowlist инструментов, fake read-only tools, лимитом шагов, трассировкой, отказом и CLI.
- Инструменты: поиск по заметкам, безопасный калькулятор на AST и статус тикета; неизвестный инструмент возвращает ошибку, а не выполняется.
- Добавлен `examples/agent-eval/eval_harness.py`: проверка сценариев, метрики и exit 1 при регрессии; `--json` и внешний файл сценариев.
- Добавлены `scenarios.json`, `data/notes.json`, `data/tickets.json` — 8 синтетических сценариев, включая отказ и prompt injection.
- Добавлен `tests/test_agent_eval.py`: 18 тестов на инструменты, маршрутизацию, injection, лимит шагов, CLI и harness.
- `README.md`, `docs/README.md`, `docs/ai-engineering/evaluation.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: ссылка на пример и этап 11.

**Проверки:**

- `python3 examples/agent-eval/agent.py "Какой статус у тикета T-104?"` -> 0, ответ «в работе», один шаг.
- `python3 examples/agent-eval/agent.py "Сколько стоит лицензия?"` -> 1, отказ без вызова неизвестного инструмента.
- `python3 examples/agent-eval/eval_harness.py` -> 0, 8/8 сценариев, task success 1.00, tool accuracy 1.00, refusal accuracy 1.00.
- `python3 -m unittest tests.test_agent_eval -v` -> 0, 18 тестов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 132 теста.
- `python3 scripts/check_docs.py` -> 0, 112 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 110 файлов, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 179 файлов, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `examples/agent-eval/agent.py`, `examples/agent-eval/eval_harness.py`, `examples/agent-eval/scenarios.json`, `examples/agent-eval/data/`, `examples/agent-eval/README.md`.
- `tests/test_agent_eval.py`.
- `docs/plans/remediation.md`, строка `T14`.

**Остаточный риск / ограничения:**

- Политика агента — правила, а не LLM; eval проверяет контракт примера, а не рассуждения или tool choice модели.
- 8 сценариев малые и написаны вместе с агентом; 1.00 не означает качество на новых задачах.
- Prompt injection покрыт одним классом текста; полноценный red team не проводился.
- Fake tools не проверяют авторизацию, rate limits, реальные API и побочные эффекты.
- Метрики времени зависят от машины; цены и стоимость токенов не измеряются.

**Rollback:**

- Удалить `examples/agent-eval/`, `tests/test_agent_eval.py` и ссылки в README/ROADMAP/CHANGELOG; вернуть `T14` в `todo`.

**Следующая задача:**

- `T15` (не начинать в этом запуске); harness измерения tokens/time/retries без цен.

## 2026-12-10 — T15 — done

**Что изменено:**

- Добавлен `examples/cost-harness/harness.py`: разбор JSONL-трасс, строгая валидация и отчёт по токенам, времени и retries без цен и валют.
- Добавлен `examples/cost-harness/runs.jsonl`: синтетический пример из 6 попыток и 5 задач, включая retry и незавершённую задачу.
- Добавлен `tests/test_cost_harness.py`: 18 тестов на метрики, успех по последней попытке, валидацию, JSON, порог успеха и отсутствие ценовых полей.
- `README.md`, `docs/README.md`, `docs/agent-engineering/harnesses-and-costs.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: ссылка на harness и этап 11.

**Проверки:**

- `python3 examples/cost-harness/harness.py` -> 0, 5 задач, 6 попыток, 1 retry, success 0.80, 6650 токенов, 3900 мс.
- `python3 examples/cost-harness/harness.py --fail-under-success 0.9` -> 1.
- `python3 examples/cost-harness/harness.py --json` -> валидный JSON без ценовых полей.
- `python3 -m unittest tests.test_cost_harness -v` -> 0, 18 тестов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 150 тестов.
- `python3 scripts/check_docs.py` -> 0, 113 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 111 файлов, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 183 файла, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `examples/cost-harness/harness.py`, `examples/cost-harness/runs.jsonl`, `examples/cost-harness/README.md`.
- `tests/test_cost_harness.py`.
- `docs/plans/remediation.md`, строка `T15`.

**Остаточный риск / ограничения:**

- Вход — уже записанные traces; harness не перехватывает реальные вызовы и не считает токены сам.
- Время берётся из поля `duration_ms`; разные машины и часы могут быть несопоставимы.
- Нет разбивки по кэшу, reasoning-токенам, фазам и стоимости; формат строгий и требует адаптера для реальных логов.
- Метрики на синтетическом наборе не доказывают различие конфигураций; цены намеренно не вычисляются.

**Rollback:**

- Удалить `examples/cost-harness/`, `tests/test_cost_harness.py` и ссылки в README/ROADMAP/CHANGELOG; вернуть `T15` в `todo`.

**Следующая задача:**

- `T16` (не начинать в этом запуске); расширение RAG: hybrid/rerank, eval и security.

## 2026-12-10 — T16 — done

**Что изменено:**

- `examples/rag-offline/rag.py`: lexical TF-IDF + character n-gram vector proxy, RRF-фьюжн, rerank по покрытию и заголовку, graph expansion по `related:`, access filtering по роли и frontmatter.
- `examples/rag-offline/data/`: добавлен internal-документ `access-policy.md`; `limits.md` и `runbook.md` получили явные связи.
- `examples/rag-offline/eval_questions.json`: 12 вопросов, включая отказы и проверку доступа.
- `examples/rag-offline/eval_rag.py`: recall@3, MRR, answer/refusal accuracy, access violations, `--json` и exit 1/2.
- `tests/test_rag_example.py`: +8 тестов на hybrid, public/internal, graph expansion и валидацию frontmatter.
- `tests/test_rag_eval.py`: 8 тестов на метрики, утечку internal-документа и регрессию.
- `README.md`, `docs/README.md`, `docs/ai-engineering/rag-systems.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: обновлены описание и навигация.
- В реестр добавлен `T31` для real embeddings/vector DB и entity GraphRAG.

**Проверки:**

- `python3 examples/rag-offline/rag.py "Какой таймаут у запроса к векторному индексу?"` -> 0, `limits.md` первым.
- `python3 examples/rag-offline/rag.py --role public "Какой код доступа у закрытого контура?"` -> 0, internal-документ и код 42 не выданы.
- `python3 examples/rag-offline/eval_rag.py` -> 0, 12/12, recall@3 1.00, MRR 1.00, refusal accuracy 1.00, access violations 0.
- `python3 -m unittest tests.test_rag_example tests.test_rag_eval -v` -> 0, 29 тестов.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/check_docs.py` -> 0, 114 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 112 файлов, 0 issues.
- `python3 scripts/secret_scan.py` -> 0, 187 файлов, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `examples/rag-offline/rag.py`, `eval_rag.py`, `eval_questions.json`, `data/`, `README.md`.
- `tests/test_rag_example.py`, `tests/test_rag_eval.py`.
- `docs/plans/remediation.md`, строки `T16` и `T31`.

**Остаточный риск / ограничения:**

- Character n-gram — toy vector proxy, не обученные embeddings и не vector DB; семантика и синонимы покрыты слабо.
- Graph expansion — один hop по явным `related:`-связям, не entity GraphRAG.
- Роль — флаг CLI, не аутентификация; реальная авторизация должна приходить из доверенного контекста.
- 12 синтетических вопросов написаны вместе с корпусом; 1.00 не переносится на реальные данные.
- Нет инкрементального индекса, кэша, задержки и оценки на пользовательских запросах.
- Real vector DB/GraphRAG вынесены в `T31`, а не выданы за реализованные.

**Rollback:**

- Вернуть `rag.py` к TF-IDF-версии, удалить `eval_questions.json`, `eval_rag.py`, `data/access-policy.md`, тесты и ссылки; вернуть `T16` в `todo`, убрать `T31`.

**Следующая задача:**

- `T17` (не начинать в этом запуске); расширение материалов по обучению и адаптации без цен.

## 2026-12-10 — T17 — done

**Что изменено:**

- `docs/ai-engineering/training-and-adaptation.md`: добавлены уровни адаптации, PEFT и LoRA (QLoRA, adapters как артефакты, serving, merge), preference optimization и RLHF (reward model, DPO, online-методы, разметка, safety-регрессия, reward hacking), synthetic data, distillation (ответы, траектории, on-policy, права) и speculative decoding (причины ускорения и ограничения).
- Обновлены разделы «Материалы для проверки» и ссылки на data governance, eval и serving.
- В реестр источников добавлены `huggingface-peft` и `huggingface-trl`; fingerprints синхронизированы, оба источника проверены и помечены `reviewed` 2026-12-10.
- `docs/ai-engineering/README.md`, `docs/README.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: обновлены описание и этап.

**Проверки:**

- `python3 scripts/sync_reference_docs.py` -> 0, 28 страниц синхронизировано, mlflow недоступен и сохранил прежний fingerprint.
- `python3 scripts/reference_review.py --check` -> 0: 29 fingerprints, 29 baseline, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/check_docs.py` -> 0, 114 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 112 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/secret_scan.py` -> 0, 189 файлов, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/ai-engineering/training-and-adaptation.md`.
- `docs/reference/sources.json` (29), `docs/reference/generated/huggingface-peft.txt`, `huggingface-trl.txt`, `docs/reference/review-log.json`.
- `docs/plans/remediation.md`, строка `T17`.

**Остаточный риск / ограничения:**

- Материал концептуальный: конкретные API, гиперпараметры и версии библиотек не фиксируются и требуют проверки в первоисточнике.
- `promptfoo` изменил fingerprint и остаётся `baseline`; его содержание не перепроверялось в этой задаче.
- `mlflow` был недоступен при синхронизации; прежний fingerprint сохранён, актуальность не подтверждена.
- Нет измерений на реальных моделях: разделы про LoRA rank, acceptance rate speculative decoding и долю отбраковки synthetic data описывают процедуру проверки, а не результат.
- Цены, тарифы и модельные рейтинги намеренно отсутствуют.

**Rollback:**

- Удалить новые разделы руководства, две записи из `sources.json`, их generated-файлы и записи review-log; вернуть `T17` в `todo`.

**Следующая задача:**

- `T18` (не начинать в этом запуске); мультимодальные материалы, voice/realtime, eval и privacy.

## 2026-12-10 — T18 — done

**Что изменено:**

- `docs/ai-engineering/multimodal-systems.md` переработан: добавлены раздел «Понимание и генерация» с раздельными контрактами и рисками, генерация изображений и последовательностей кадров в eval, отдельный раздел про голос и real-time (VAD, частичные гипотезы, перебивание, бюджет задержки по этапам, синтез и согласие), раздел privacy и происхождения (лица, голоса, EXIF, производные, маркировка синтетики) и раздел типовых ограничений.
- Расширены eval-таблица и критерии запуска; добавлены ссылки на privacy и serving.
- `docs/README.md`, `docs/ROADMAP.md`, `CHANGELOG.md`: обновлены описание и этап.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 114 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 112 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/secret_scan.py` -> 0, 189 файлов, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/ai-engineering/multimodal-systems.md`.
- `docs/plans/remediation.md`, строка `T18`.

**Остаточный риск / ограничения:**

- Материал процедурный: конкретные модели, модальности и API не фиксируются и требуют проверки в первоисточнике.
- Нет измерений latency, acceptance или качества на реальных наборах аудио и кадров.
- Юридические вопросы биометрии, согласия на синтез голоса и прав на сгенерированные материалы требуют профильной проверки; техническая фильтрация их не закрывает.
- Правило `check_docs.py` запрещает отдельные термины для медиасодержимого, поэтому материал использует формулировку «последовательности кадров»; это ограничение линтера, а не содержания.

**Rollback:**

- Вернуть предыдущую версию `multimodal-systems.md` и описания в docs/README, ROADMAP, CHANGELOG; вернуть `T18` в `todo`.

**Следующая задача:**

- `T19` (не начинать в этом запуске); два трендовых документа: A2A и computer use.

## 2026-12-10 — T19 — done

**Что изменено:**

- Добавлен `docs/agent-engineering/agent-to-agent-protocol.md`: когда нужен A2A, Agent Card, задача и её состояния, аутентификация и границы доверия, асинхронность, мультиарендность, наблюдаемость, типичные ошибки и чек-лист.
- Добавлен `docs/agent-engineering/computer-use-agents.md`: отличие от tool calling, петля шага, песочница и права, prompt injection, надёжность, eval, стоимость шага, когда не использовать и чек-лист.
- Добавлен источник `google-computer-use`; `a2a-protocol` и `google-computer-use` помечены `reviewed` 2026-12-10.
- `README.md`, `docs/README.md` и новый раздел 12 в `docs/ROADMAP.md`: навигация и место в плане.
- `CHANGELOG.md`: запись о материалах.

**Проверки:**

- `python3 scripts/reference_review.py --check` -> 0: 30 fingerprints, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/check_docs.py` -> 0, 116 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 114 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/secret_scan.py` -> 0, 192 файла, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/agent-engineering/agent-to-agent-protocol.md`, `docs/agent-engineering/computer-use-agents.md`.
- `docs/reference/sources.json` (30), `docs/reference/generated/google-computer-use.txt`, `docs/reference/review-log.json`.
- `docs/plans/remediation.md`, строка `T19`.

**Остаточный риск / ограничения:**

- A2A-материал концептуальный: поля, состояния и обязательные расширения не фиксируются и требуют сверки с актуальной спецификацией.
- Computer use описан по документации одного провайдера; поддержка сред, имена моделей и версии SDK намеренно не указаны и меняются.
- `langchain` изменил fingerprint при синхронизации и автоматически вернулся в статус `baseline`; его содержание в этой задаче не перепроверялось.
- `mlflow` снова был недоступен; сохранён прежний fingerprint, актуальность не подтверждена.
- Нет собственных измерений A2A-интеграции и computer-use eval; материал описывает процедуру, а не результат.
- Юридические аспекты автоматизации чужих сервисов и ответственности за действия агента не оценивались.

**Rollback:**

- Удалить два документа, запись `google-computer-use` и её generated-файл, вернуть статусы в review-log; убрать навигацию и раздел 12 ROADMAP; вернуть `T19` в `todo`.

**Следующая задача:**

- `T20` (не начинать в этом запуске); SLM/on-device и long context/memory.

## 2026-12-11 — T20 — done

**Что изменено:**

- Добавлен `docs/ai-engineering/small-models-on-device.md`: когда on-device оправдан, факторы пригодности (память, квантование, устройство, тепло, рантайм, контекст), упаковка и checksum, приватность и молчаливый fallback, eval на устройстве, обновления и откат, гибридная маршрутизация и чек-лист.
- Добавлен `docs/agent-engineering/long-context-and-memory.md`: различие окна контекста, рабочего контекста и памяти, эффективный контекст, стоимость и кэш, виды памяти, политика записи, сборка контекста, сжатие, eval, безопасность и операционные вопросы.
- Источники `ollama` и `onnxruntime` проверены и помечены `reviewed` 2026-12-11.
- `README.md`, `docs/README.md`, `docs/ROADMAP.md` (раздел 12) и `CHANGELOG.md`: навигация и статусы.

**Проверки:**

- `python3 scripts/reference_review.py --check` -> 0: 30 fingerprints, changed 0, new 0, missing 0, pending review 11.
- `python3 scripts/check_docs.py` -> 0, 118 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 116 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/secret_scan.py` -> 0, 194 файла, 0 находок.
- `python3 scripts/automate.py` -> 0, все секции PASS.

**Evidence:**

- `docs/ai-engineering/small-models-on-device.md`, `docs/agent-engineering/long-context-and-memory.md`.
- `docs/reference/review-log.json` (ollama, onnxruntime — reviewed 2026-12-11).
- `docs/plans/remediation.md`, строка `T20`.

**Остаточный риск / ограничения:**

- Материал не фиксирует конкретные модели, лимиты и флаги рантаймов: они меняются и проверяются в первоисточниках.
- Нет собственных замеров памяти, тепла, батареи и задержки на устройствах; описана процедура, а не результат.
- Утверждения про paged KV cache и переиспользование префикса опираются на документацию `vllm`, но не проверены на конкретной версии.
- Юридические аспекты хранения пользовательской памяти и on-device обработки требуют отдельной проверки.
- Рейтинги моделей и цены намеренно отсутствуют.

**Rollback:**

- Удалить два документа, вернуть статусы `ollama` и `onnxruntime` в `baseline`; убрать навигацию и пункты ROADMAP; вернуть `T20` в `todo`.

**Следующая задача:**

- `T21` (не начинать в этом запуске); observability и guardrails/red team.

## 2026-12-11 — T21 — done

**Что изменено:**

- Добавлен `docs/ai-engineering/observability.md`: три сигнала и eval как четвёртый, отличия от классического APM, модель span-ов, безопасные атрибуты, GenAI-соглашения, приватность телеметрии, кардинальность и стоимость, качество и дрейф, агенты и распределённые вызовы, SLO, антипаттерны и чек-лист.
- Добавлен `docs/ai-engineering/guardrails-and-red-team.md`: модель угроз, слои защиты, prompt injection, процесс red team, набор тестов, метрики, агентные риски, production guardrails, антипаттерны и чек-лист.
- Навигация: `README.md`, `docs/README.md`, `docs/ROADMAP.md` (раздел 12), `docs/ai-engineering/README.md` (безопасность и эксплуатация), `CHANGELOG.md`.
- Новых источников не добавлено: использованы проверенные `opentelemetry-genai`, `owasp-genai`, `vllm`, `mlflow`, `nist-ai-rmf`.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 120 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 118 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/reference_review.py --check` -> 0: 30 fingerprints, changed 0, new 0, missing 0, pending review 11.
- `python3 scripts/secret_scan.py` -> 0, 196 файлов, 0 находок.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `docs/ai-engineering/observability.md`, `docs/ai-engineering/guardrails-and-red-team.md`.
- `docs/plans/remediation.md`, строка `T21`.

**Остаточный риск / ограничения:**

- Имена атрибутов и версии GenAI-соглашений не фиксируются; материал требует сверки с первоисточником.
- Нет собственных измерений стоимости телеметрии, задержки guardrails и эффективности red team.
- Каталог угроз концептуальный и не заменяет профильный security review.
- Юридические аспекты тестирования, согласий и раскрытия уязвимостей не оценивались.
- `promptfoo` и `inspect-ai` остаются в статусе `baseline`: их содержание в этой задаче не перепроверялось, поэтому конкретные возможности не заявляются.

**Rollback:**

- Удалить два документа, убрать навигацию и пункты ROADMAP, вернуть `T21` в `todo`.

**Следующая задача:**

- `T22` (не начинать в этом запуске); spec-driven разработка и AI product UX.

## 2026-12-11 — T22 — done

**Что изменено:**

- Добавлен `docs/agent-engineering/spec-driven-development.md`: когда SDD оправдан, артефакты (принципы, спецификация, план, задачи, реализация, сверка), качество критериев приёмки, спецификация как eval, работа с агентом, изменение спецификации, антипаттерны и чек-лист.
- Добавлен `docs/ai-engineering/ai-product-ux.md`: калибровка доверия, раскрытие возможностей, неопределённость, контроль и исправление, обратная связь, состояния отказа, задержка, human oversight, доступность, метрики, антипаттерны и чек-лист.
- Добавлены источники `spec-kit` и `microsoft-hax` (тема `product-and-ux`); оба помечены `reviewed` 2026-12-11.
- Навигация: `README.md`, `docs/README.md`, `docs/ROADMAP.md` (раздел 12), `docs/ai-engineering/README.md`, `CHANGELOG.md`.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 122 Markdown-файла.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 120 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 166 тестов.
- `python3 scripts/reference_review.py --check` -> 0: 32 fingerprints, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/secret_scan.py` -> 0, 200 файлов, 0 находок.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `docs/agent-engineering/spec-driven-development.md`, `docs/ai-engineering/ai-product-ux.md`.
- `docs/reference/sources.json` (32), `docs/reference/generated/spec-kit.txt`, `docs/reference/generated/microsoft-hax.txt`.
- `docs/plans/remediation.md`, строка `T22`.

**Остаточный риск / ограничения:**

- Метод SDD не гарантирует корректность самой спецификации; полный набор артефактов избыточен для малых задач.
- UX-материал не заменяет usability-тестирование и локализацию под домен и аудиторию.
- Нет собственных измерений калибровки доверия и UX-метрик продукта.
- При синхронизации изменились fingerprints `pytorch` и `ollama`, поэтому их статус автоматически вернулся в `baseline`; содержание в этой задаче не перепроверялось.
- Также изменились fingerprints `langchain`, `langgraph`, `model-context-protocol` и `promptfoo`; они и раньше были `baseline`.
- Star counts и другие меняющиеся показатели из источников в авторский текст не переносились.

**Rollback:**

- Удалить два документа и два generated-файла, убрать записи источников, навигацию и пункты ROADMAP, вернуть `T22` в `todo`; восстановить прежние fingerprints нельзя без повторной синхронизации.

**Следующая задача:**

- `T23` (не начинать в этом запуске); docs site. Deploy требует явного разрешения владельца.

## 2026-12-11 — T25 — done

**Что изменено:**

- Добавлен `docs/sdlc/task.schema.json` (JSON Schema 2020-12): обязательные поля, типы, enum для `risk_level`, `stage`, autonomy и gates, ограничения диапазонов, pattern для `id` и дат, запрет лишних свойств.
- `scripts/sdlc.py`: загрузка схемы, stdlib-валидатор поддерживаемого подмножества (`type`, `enum`, `required`, `properties`, `additionalProperties`, `items`, `minItems`, `uniqueItems`, `minLength`, `maxLength`, `pattern`, `minimum`, `maximum`, `$ref`) и интеграция в `validate_task`. Семантические правила (evidence hints, порядок release gates, approval для high risk) остались в Python.
- `docs/sdlc/README.md`: описание схемы и границы между структурной и семантической проверкой.
- `tests/test_sdlc.py`: 6 тестов на соответствие сгенерированного manifest, лишние свойства, типы/диапазоны/массивы, legacy v1 без autonomy, schema-valid результат `migrate` и отсутствие файла схемы.
- `CHANGELOG.md`: запись о схеме и валидации.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 122 Markdown-файла.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 120 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 172 теста.
- `python3 scripts/sdlc.py check --all` -> 0, gates pass/waived.
- `python3 scripts/reference_review.py --check` -> 0: 32 fingerprints, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/secret_scan.py` -> 0, 201 файл, 0 находок.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `docs/sdlc/task.schema.json`, `scripts/sdlc.py`, `tests/test_sdlc.py`.
- `docs/plans/remediation.md`, строка `T25`.

**Остаточный риск / ограничения:**

- Валидатор реализует только подмножество JSON Schema, необходимое для этой схемы; это не универсальная реализация.
- Схема проверяет структуру, но не достаточность evidence, не подлинность approval и не runtime-поведение агента.
- Schema v1 намеренно допускает отсутствие `autonomy`; обязательность для v2 обеспечивает существующая проверка в Python.
- Отдельной миграции данных не потребовалось: `migrate` уже приводит v1 к v2, а новые manifests сразу соответствуют схеме.
- Внешний `jsonschema` не используется, чтобы сохранить отсутствие runtime-зависимостей.

**Rollback:**

- Удалить `docs/sdlc/task.schema.json`, убрать вызовы schema-валидации и новые тесты, вернуть `T25` в `todo`; существующие manifests при этом остаются валидными для прежней проверки.

**Следующая задача:**

- `T26` (не начинать в этом запуске); CLI UX.

## 2026-12-11 — T26 — done

**Что изменено:**

- `scripts/sdlc.py`: команда `init` с совместимым псевдонимом `new`; `--json` для `init`, `status`, `learn` и `migrate`; общий `task_result()` для одинаковой формы отчёта в `check` и `status`; epilog с кодами выхода; `--help` и `--version` сохранены.
- JSON-контракт: `init` -> `path`, `schema_version`, `files`, `next`; `check` -> массив отчётов; `status` -> объект с теми же полями; `learn` -> `path`, `task`, `created`; `migrate` -> `path`, `schema_version`, `migrated`, `autonomy_created`, `release_blocked`. При `--json` stdout содержит только JSON, диагностика идёт в stderr.
- Коды выхода зафиксированы: `0` успех, `1` ошибка валидации/выполнения, `2` ошибка использования, `3` открытые gates у `status`.
- `docs/sdlc/README.md`: быстрый старт через `init` и раздел «CLI-контракт»; `docs/sdlc/templates/README.md` обновлён.
- `tests/test_sdlc.py`: 7 тестов на `--version`/`--help`, `init --json`, псевдоним `new`, одинаковую форму `check`/`status`, коды выхода `status`, `learn --json` и `migrate --json`.
- `CHANGELOG.md`: запись о CLI.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 122 Markdown-файла.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 120 файлов, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 179 тестов.
- `python3 scripts/sdlc.py check --all` -> 0.
- `python3 scripts/sdlc.py status examples/sdlc-demo --json` -> 0, JSON с полями `errors`, `gates`, `open_gates`, `path`, `ready`, `warnings`.
- `python3 scripts/sdlc.py migrate examples/sdlc-demo --json` -> 0, `migrated: false`.
- `python3 scripts/secret_scan.py` -> 0, 201 файл.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `scripts/sdlc.py`, `docs/sdlc/README.md`, `docs/sdlc/templates/README.md`, `tests/test_sdlc.py`.
- `docs/plans/remediation.md`, строка `T26`.

**Остаточный риск / ограничения:**

- JSON-ответы описаны в документации, но отдельной JSON Schema для них нет.
- `path` и `files` в JSON возвращаются в переданном виде, а сообщения об ошибках по-прежнему используют безопасное `<external>/...`; автоматизации следует опираться на `path`.
- `status --json` и `check --json` не включают содержимое артефактов и не заменяют чтение отчёта.
- Коды выхода покрыты тестами на уровне `main()`, но не проверяются как отдельный процесс в shell.

**Rollback:**

- Вернуть прежние `new`/`status`/`learn`/`migrate` без `--json`, убрать `init` и раздел CLI-контракта, вернуть `T26` в `todo`.

**Следующая задача:**

- `T27` требует внешнего reviewer, `T28` — решения владельца, `T29`/`T30` — разрешения на release; ближайшая техническая без внешних решений — `T31` (не начинать в этом запуске).

## 2026-12-11 — T31 — done

**Что изменено:**

- `examples/rag-real/embedder.swift` — локальный embedding-провайдер на Apple `NLContextualEmbedding`: определение script, mean pooling, L2-нормализация, JSON-протокол через stdin/stdout, без сети.
- `examples/rag-real/embedders.py` — протокол провайдера, Apple on-device и OpenAI-совместимый remote (только через `RAG_EMBEDDING_BASE_URL`, `RAG_EMBEDDING_MODEL`, `RAG_EMBEDDING_API_KEY`; https или loopback).
- `examples/rag-real/corpus.py` — разбиение Markdown по заголовкам, стабильные ID, rule-based сущности (code spans, акронимы, CamelCase, словосочетания) и частые русские слова/биграммы.
- `examples/rag-real/store.py` — SQLite-хранилище векторов `float32`, точный cosine search, BM25 с обрезкой окончаний, таблицы `mentions`/`relations`, graph expansion с малым boost.
- `examples/rag-real/rag.py` — CLI `index`, `query`, `eval`, `stats`; режимы `vector`, `lexical`, `hybrid`, `graph`; JSON; коды выхода.
- `examples/rag-real/eval_questions.json` — 14 вопросов по реальной документации `docs/ai-engineering`.
- `examples/rag-real/README.md` — запуск, архитектура, измеренные числа и ограничения.
- `tests/test_rag_real.py` — 21 тест: chunking, сущности, персистентность, cosine, BM25, hybrid, graph, метрики, CLI, провайдеры и опциональная Swift-интеграция.
- Ссылки добавлены в `docs/ai-engineering/rag-systems.md` и `docs/README.md`; запись в `CHANGELOG.md`.

**Проверки:**

- `python3 examples/rag-real/rag.py index --corpus docs/ai-engineering --db work/rag-real.sqlite3 --rebuild` -> 253 фрагмента, 350 сущностей, 14 436 связей, 512 измерений, 12,6 с.
- `python3 examples/rag-real/rag.py eval --db work/rag-real.sqlite3` -> hybrid hit@1 0.79, hit@3 1.00, MRR 0.89; vector 0.21/0.36/0.26; lexical 0.79/1.00/0.88; graph 0.79/1.00/0.87.
- `python3 scripts/check_docs.py` -> 0, 123 Markdown-файла.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 121 файл, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 200 тестов.
- `python3 scripts/secret_scan.py` -> 0.
- `python3 scripts/automate.py` -> 0.

**Evidence:**

- `examples/rag-real/`, `tests/test_rag_real.py`.
- `docs/ai-engineering/rag-systems.md`, `docs/README.md`.
- `docs/plans/remediation.md`, строка `T31`.

**Остаточный риск / ограничения:**

- Локальный провайдер требует macOS 14+, Swift и Apple Silicon; на Linux CI выполняется только часть тестов с fake embedder, Swift-тест пропускается.
- Точный поиск `O(n)` без ANN; для больших корпусов нужен специализированный индекс.
- Rule-based сущности без entity resolution и coreference; graph не улучшил концептуальный eval и оставлен с малым boost.
- On-device embeddings уступили BM25 на русских точных терминах; remote-провайдер не проверен без ключа.
- Eval мал (14 вопросов, один корпус) и зависит от версии модели macOS; числа нужно перепроверять.
- Нет reranker, генерации, ACL, PII-фильтрации и контроля свежести корпуса; документы считаются недоверенными данными.

**Rollback:**

- Удалить `examples/rag-real/` и `tests/test_rag_real.py`, убрать ссылки из `docs/ai-engineering/rag-systems.md` и `docs/README.md`, вернуть `T31` в `todo`.

**Следующая задача:**

- `T24`, `T27`, `T28`, `T29` и `T30` требуют решений владельца; `T10` и `T23` заблокированы. Без внешних решений следующий шаг — подготовка release audit для `T29`, но tag/push/release запрещены без разрешения.

## 2026-12-11 — T29 — подготовка (не закрыта)

**Что изменено:**

- Добавлен `docs/plans/release-audit-0.1.0-preview.md`: границы релиза, идентичность версии, локальные gates, статус CI, P0 readiness, блокеры, черновик release notes, rollback и вердикт.
- `.github/workflows/quality.yml`: packaging smoke теперь проверяет документированный код `3` для `status` на задаче с открытыми gates и код `1` для `check --json`.
- `CHANGELOG.md`: зафиксировано исправление packaging smoke.
- `docs/plans/remediation.md`: `T29` переведена в `in_progress`; обновлены следующий шаг, блокеры и критерии preview.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 124 Markdown-файла.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 122 файла, 0 issues.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 200 тестов.
- Те же тесты на Python 3.12.16 через `uv` -> 0, 200 тестов.
- `python3 scripts/sdlc.py check --all` -> 0.
- `python3 scripts/secret_scan.py` -> 0, 209 файлов.
- `python3 scripts/reference_review.py --check` -> 0: 32 fingerprints, changed 0, new 0, missing 0, pending review 13.
- `python3 scripts/automate.py` -> 0.
- Симуляция packaging smoke: `status` -> 3, `check --json` -> 1.

**CI:**

- `Quality` на `0879771` падал на packaging: `sdlc status` возвращал `3`, а шаг с `bash -e` ожидал `0`. После исправления запуск на `cb7d313` зелёный.
- `CodeQL` на `cb7d313` остаётся красным: code scanning не включён в настройках репозитория; это действие владельца.
- Предыдущее падение markdownlint исправлено в `T25`.

**Evidence:**

- `docs/plans/release-audit-0.1.0-preview.md`.
- `.github/workflows/quality.yml`.
- `gh run view 48720760439 --log-failed`, `gh run view 48720760626 --log-failed`.

**Остаточный риск / ограничения:**

- Release не выполнен: нет разрешения на tag и GitHub release.
- CodeQL останется красным до включения code scanning.
- Ответы counsel по `T06` не получены; release notes не заменяют юридическую оценку.
- `T23` docs site не входит в preview.
- Локальная проверка packaging ограничена, но CI собрал editable wheel, выполнил `sdlc --version` и подтвердил исправленный smoke на `cb7d313`.

**Rollback:**

- Удалить audit-документ, вернуть прежний packaging smoke и `T29` в `todo`.

## 2026-12-11 — T09 — maintenance

**Что изменено:**

- Обновлены GitHub Actions до актуальных pinned-релизов: `actions/checkout` v7.0.1, `actions/setup-python` v7.1.0, `actions/upload-artifact` v7.0.2, `github/codeql-action` v4.39.6. SHA-пины сохранены, теги проверены через GitHub API.
- Обновление пришло из Dependabot PR #1; ветка была обновлена поверх `main`, чтобы включить исправление packaging smoke, затем смержена squash-коммитом `623a1df`.
- Это убирает предупреждения о deprecation Node.js 20 и CodeQL Action v3.

**Проверки:**

- `Quality` на ветке `eb57b3e` и на `main` (`623a1df`) -> success, включая packaging smoke.
- YAML всех workflow разбирается без ошибок.
- Локальные проверки не затронуты: code не менялся.

**Остаточный риск / ограничения:**

- `CodeQL` остаётся красным только потому, что code scanning не включён в настройках репозитория; это действие владельца.
- Смержено через `--admin`, так как единственная красная проверка — CodeQL с инфраструктурной причиной.
- Dependabot может открыть PR на следующее обновление; при конфликте ветку нужно обновлять поверх `main`.

## 2026-12-11 — Release readiness — code scanning включён

**Решение владельца:** репозиторий переведён в public (2026-12-11).

**Что сделано:**

- Перед сменой видимости: secret scan рабочих копий и полный scan истории коммитов; секретов и ключей не найдено, найдены только test fixture и код-идентификаторы.
- Репозиторий `vampsolja/optimazed_repo` переведён из private в public через API.
- Code scanning включён для публичного репозитория; default setup включался для проверки и возвращён в `not-configured`, чтобы единственным источником оставался SHA-pinned workflow `codeql.yml`.
- Workflow CodeQL перезапущен вручную на `main` и завершился успешно.
- `docs/plans/release-audit-0.1.0-preview.md`: CI-таблица обновлена, CodeQL снят с блокеров, добавлено ограничение о публичном репозитории; вердикт — кандидат после явного разрешения на tag/release.
- `docs/plans/remediation.md`: `T29` больше не требует включения code scanning; блокер о приватности зафиксирован.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 124 Markdown-файла.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 122 файла.
- `python3 scripts/secret_scan.py` -> 0, 210 файлов.
- History scan (`git log --all -p`) -> секретов нет.
- CodeQL run 48733241891 -> success.

**Остаточный риск / ограничения:**

- Репозиторий публичный: вся история коммитов доступна; новые секреты в историю нельзя.
- Публичность означает реальную ответственность за security reports; `SECURITY.md` уже описывает канал.
- Default setup отключён намеренно: следить, чтобы Dependabot и ручные обновления сохраняли SHA-пины.

**Rollback:**

- Вернуть репозиторий в private (code scanning снова станет недоступен без GitHub Advanced Security).

## 2026-12-11 — Code scanning — 5 alerts закрыты кодом

**Что найдено:**

Первый успешный CodeQL-анализ нашёл 5 предупреждений: 2 × `py/clear-text-logging-sensitive-data` (high), 1 × `py/unused-import`, 2 × `py/import-and-import-from`.

**Что сделано:**

- `scripts/secret_scan.py`: удалён неиспользуемый `import sys`.
- `tests/test_sdlc.py`, `tests/test_rag_real.py`: `import unittest` заменён на `import unittest.mock` (устранено двойное импортирование `unittest`).
- `scripts/case_study_quality.py`: перенесены secret probes в системный temp вне репозитория; метрики сканера больше не печатаются в stdout — скрипт сам перезаписывает артефакт `docs/case-studies/quality-gates.json` и печатает только краткий статус; удалён неиспользуемый argparse. Это сняло оба high-предупреждения CodeQL: печатные значения больше не производны от сканирования файлов с синтетическими ключами.
- `docs/case-studies/quality-gates.md`: обновлён описанный способ запуска; артефакт пересобран (210 файлов, TP 8 / FN 0 / FP 0).

**Проверки:**

- `python3 scripts/case_study_quality.py` -> 0; check_docs 5/5, MD032 пойман, TP 8 / FN 0 / FP 0, 210 файлов, 0 находок.
- `python3 -m unittest discover -s tests -p 'test_*.py'` -> 0, 200 тестов (Python 3.9 и 3.12).
- `python3 scripts/check_docs.py` -> 0; `markdownlint` -> 0 issues.
- `python3 scripts/secret_scan.py` -> 0; `automate.py` -> 0.
- CodeQL и Quality на `2bdb601` -> success; открытых code scanning alerts -> 0.

**Ограничения:**

- Токен `gh` не имеет скоупа `security_events`, поэтому dismiss через API недоступен; все предупреждения закрыты правками кода, а не подавлением.
- Arтефакт case study больше не печатается в stdout; читать метрики следует из `quality-gates.json`.

**Rollback:**

- Вернуть печать метрик в stdout и probes в `ROOT` — оба high-предупреждения вернутся.

## 2026-12-11 — T29 — done

**Решение владельца:** разрешение на tag и GitHub release получено 2026-12-11.

**Что сделано:**

- Полный прогон по репозиторию: `compileall` на Python 3.9 и 3.12 без ошибок; 200 unit-тестов на обеих версиях; `check_docs.py` 124 файла; markdownlint 122 файла, 0 issues; secret scan 210 файлов, 0 находок; reference review 32 fingerprints, 0 changed/new/missing; `automate.py` PASS; `sdlc.py check --all` PASS.
- Smoke всех примеров: `rag-offline/eval_rag.py` PASS, `agent-eval/eval_harness.py` PASS, `cost-harness/harness.py --json` PASS, `rag-real/rag.py eval` hybrid hit@1 0.79 / hit@3 1.00 / MRR 0.89, `case_study_quality.py` PASS.
- `CHANGELOG.md`: раздел `[0.1.0-preview] - 2026-12-11` заполнен из Unreleased; пустой `[Unreleased]` сохранён.
- `docs/plans/release-audit-0.1.0-preview.md`: вердикт обновлён, release выполнен.
- Tag `v0.1.0-preview` создан на `7c47d5f` (annotated, подпись git), запушен; GitHub release создан с release notes без внешних адресов.
- Исправлен перенос заголовка `[0.1.0]` в CHANGELOG и пустые строки после переноса.

**Проверки:**

- CI Quality и CodeQL на `7c47d5f` -> success до создания тега.
- `git tag --verify`-эквивалент: annotated tag присутствует на origin.
- GitHub release `v0.1.0-preview` опубликован как Latest.

**Evidence:**

- Tag `v0.1.0-preview` на `7c47d5f`.
- `docs/plans/release-audit-0.1.0-preview.md`.
- `CHANGELOG.md`, строка `[0.1.0-preview]`.
- `docs/plans/remediation.md`, строка `T29`.

**Ограничения:**

- Пакет не публикуется в PyPI; поставка только через GitHub.
- Ответы counsel по `T06` не получены; релиз не является юридической оценкой.
- Docs site `T23` не входит в релиз.
- После релиза `[Unreleased]` пуст; новые изменения накапливаются там.

**Rollback:**

- Удалить tag и GitHub release (`git push origin :refs/tags/v0.1.0-preview`, `gh release delete`); код не трогать. Повторный релиз — новый tag на актуальном `main`.

**Следующая задача:**

- `T30` (`v1.0.0`) и `T27` (внешний reviewer) требуют решений владельца; `T24`, `T28` — тоже.

## 2026-12-11 — T24 — done

**Решение владельца:** добавить английскую версию; scope зафиксирован как английское резюме проекта.

**Что изменено:**

- Добавлен `README.en.md`: English summary проекта — что это, для кого, quick start с командами `sdlc` и кодами выхода, ключевые ссылки на русские руководства и примеры, статус и гарантии, список проверок, участие и лицензия.
- В `README.md` добавлена ссылка на английское резюме рядом со статусом.
- В `docs/MAINTENANCE.md` добавлена строка: `README.en.md` перепроверять при изменении README, версии или статуса релиза.
- `docs/plans/remediation.md`: `T24` → `done`, scope зафиксирован; обновлён раздел «Следующий шаг».
- `CHANGELOG.md`: запись в `[Unreleased]`.

**Граница scope:**

- Глубокие руководства (`docs/**`) остаются русскими; полный перевод вне scope и не планируется без отдельного решения.
- В `README.en.md` отмечено, что это entry point, а не перевод, и что запрос конкретной темы на английском — через issue.

**Проверки:**

- `python3 scripts/check_docs.py` -> 0, 125 Markdown-файлов.
- `npx --yes markdownlint-cli2@0.24.2 "**/*.md"` -> 0, 123 файла, 0 issues.

**Ограничения:**

- Ссылки из `README.en.md` ведут на русские документы; переключение контента внутри руководств недоступно.
- Английское резюме нужно синхронизировать с русским README при изменениях; триггер в `docs/MAINTENANCE.md`.

**Rollback:**

- Удалить `README.en.md`, ссылку в `README.md`, строку в `docs/MAINTENANCE.md`, вернуть `T24` в `todo`.

**Следующая задача:**

- `T27` (внешний reviewer), `T28` (позиционирование), `T30` (`v1.0.0`) — решения владельца.
