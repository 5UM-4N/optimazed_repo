# AI SDLC Control Plane

Практическая база знаний по ML lifecycle и локальный CLI для AI SDLC: task workspaces, артефакты, gates и evidence. Фокус — проверяемые рекомендации и видимые пробелы, а не обещание полного покрытия.

**Статус: релиз `1.0.0`.** Контракт CLI и формат `task.json` schema v2 зафиксированы; ломающие изменения — только с major-версией. SLA и гарантий поддержки нет. Подробнее — в разделе [«Статус и гарантии»](#статус-и-гарантии). Краткое резюме на английском: [README.en.md](README.en.md).

## Что это

Две части, которые проверяют друг друга:

- **База знаний** — руководства по полному циклу: постановка задачи, данные, обучение и адаптация, RAG, агенты, eval, безопасность, эксплуатация, governance.
- **Локальный tooling** — CLI `sdlc`, шаблоны артефактов, проверка gates, отчёт `automate.py` и еженедельная сверка fingerprints источников. Работает без сети и без runtime-зависимостей на Python 3.12+.

## Для кого

- инженерам и tech leads, которые внедряют AI-функции и хотят процесс с evidence, а не чеклист без проверки;
- ML/AI-специалистам, которым нужны процедуры для data, training, serving и eval в одном месте;
- тем, кто настраивает агентов и skills в репозитории и хочет ограничить их проверками;
- авторам внутренних стандартов: gates и шаблоны можно взять как отправную точку и адаптировать.

Не заменяет: SaaS-платформу, юридическое заключение, аудит или сертификацию.

## Зачем

Решения об AI-системе обычно размазаны по чатам, а «готово» означает разное для автора, reviewer и владельца. Проект делает процесс явным:

- gates с критерием остановки и evidence, а не только статусом в трекере;
- артефакты — task contract, risk register, eval plan, release checklist, — которые проверяются скриптом;
- маркировка утверждений: факт, наблюдение, оценка, рекомендация, непроверено;
- изменчивые данные перепроверяются по первоисточнику, а не копируются в таблицы;
- ограниченная автономия агента: high-risk решения требуют явного approve человека;
- оценка системы в целом — качество, безопасность, задержка, стоимость, надёжность, сопровождение, — а не одного показателя;
- синхронизированные источники считаются недоверенным входом, а не подтверждённой рекомендацией.

## Быстрый старт

Установка редактируемая: CLI читает шаблоны из `docs/sdlc/templates` текущего checkout.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
sdlc --version
```

```text
sdlc 1.0.0
```

Проверка эталонной задачи (сеть не нужна):

```bash
sdlc check examples/sdlc-demo
```

```text
Task: sdlc-demo — Проверка длины входного значения
Owner: demo-owner; risk: low; stage: release
  intake         pass
  design         pass
  plan           pass
  implementation waived
  verification   waived
  review         waived
  release        waived
All gates are pass or waived.
SDLC check passed (1 task(s)).
```

Своя задача:

```bash
sdlc new demo-task --title "Проверка входного значения" --owner "team-or-person"
sdlc status work/demo-task
```

Новая задача стартует с открытыми gates и намеренно не проходит `check`, пока артефакты не заполнены. Без установки те же команды доступны как `python3 scripts/sdlc.py ...`.

## Что внутри

- [AI SDLC Control Plane](docs/sdlc/README.md) — полный цикл с gates, шаблонами артефактов, CLI и примером.
- [Карта документации](docs/README.md) — где искать рекомендации и как читать материалы.
- [Карта AI/ML lifecycle](docs/ai-engineering/README.md) — области разработки ИИ-систем и пробелы в руководствах.
- [Принципы качества и источников](docs/QUALITY.md) — как проверяются рекомендации, цифры и конфигурации.
- [Автоматизация проекта](docs/automation.md) — что запускается само, а что остаётся на review человеку.
- [Case study: quality gates](docs/case-studies/quality-gates.md) — что реально ловят локальные проверки, с метриками и ограничениями.
- [Офлайн RAG-пример](examples/rag-offline/README.md) — hybrid retrieval, rerank, access filtering и eval со ссылками на источники.
- [Офлайн agent/eval-пример](examples/agent-eval/README.md) — fake tools, трассировка, отказ и eval harness с метриками.
- [A2A: взаимодействие агентов](docs/agent-engineering/agent-to-agent-protocol.md) — обнаружение, задачи, доверие и мультиарендность.
- [Computer use](docs/agent-engineering/computer-use-agents.md) — управление интерфейсом, песочница и проверки безопасности.
- [Небольшие модели и on-device](docs/ai-engineering/small-models-on-device.md) — квантование, рантаймы, приватность и eval на устройстве.
- [Long context и память](docs/agent-engineering/long-context-and-memory.md) — окно, память, сжатие и безопасность.
- [Наблюдаемость AI-систем](docs/ai-engineering/observability.md) — traces, метрики, приватность телеметрии и SLO.
- [Guardrails и red team](docs/ai-engineering/guardrails-and-red-team.md) — модель угроз, слои защиты и проверка обхода.
- [AI product UX](docs/ai-engineering/ai-product-ux.md) — доверие, контроль, отказы и метрики взаимодействия.
- [Spec-driven разработка](docs/agent-engineering/spec-driven-development.md) — спецификация как контракт для coding-агента.
- [Cost harness](examples/cost-harness/README.md) — tokens, время и retries по записанным прогонам, без цен и валют.
- [Самообучение агентов](docs/agent-engineering/self-learning.md) — как превращать corrections и failures в проверяемые правила.
- [Skills и агенты OpenCode](docs/opencode/skills-and-agents.md) — роли и процедуры, созданные для работы с базой знаний.
- [Выбор MCP](docs/mcp/README.md) — проектная политика интеграций и безопасности.
- [Синхронизируемые источники](docs/reference/README.md) — еженедельно обновляемые fingerprints первичной документации.
- [Поддержка актуальности](docs/MAINTENANCE.md) — какие страницы перепроверять и когда.
- [План развития](docs/ROADMAP.md) — этапы и критерии публикации preview.
- [Реестр ремедиации](docs/plans/remediation.md) — задачи, зависимости, блокеры и evidence.

## Статус и гарантии

Релиз `1.0.0`:

- **Работает:** офлайн-запуск без runtime-зависимостей, команды `init`, `status`, `check`, `learn`, `migrate`, проверки `check_docs.py`, `automate.py`, `coverage_report.py`, ruff и pyright в CI, docs site на GitHub Pages.
- **Стабильно:** контракт CLI, формат `task.json` schema v2, шаблоны артефактов; ломающие изменения — только с major-версией.
- **Может измениться:** структура разделов документации и тексты руководств, добавление gates и проверок, формат отчётов.
- **Не обещается:** SLA, поддержка сторонних моделей, провайдеров и харнесов.
- **Ограничения:** материалы не являются юридическим заключением; legal review не закрыт; внешнего reviewer нет, релиз подтверждён self-review.

Критерии релиза и остаточные риски — в [реестре ремедиации](docs/plans/remediation.md) и [журнале выполнения](docs/plans/remediation-log.md).

## Проверка

```bash
python3 scripts/check_docs.py
npx --yes markdownlint-cli2@0.24.2 "**/*.md"
python3 scripts/secret_scan.py
python3 scripts/reference_review.py --check
python3 scripts/sdlc.py check --all
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/automate.py --write reports/status.md
```

`check_docs.py` проверяет структуру, внутренние ссылки и якоря, а также запрет внешних адресов. `markdownlint-cli2` проверяет форматирование Markdown; правила для этого репозитория заданы в `.markdownlint-cli2.yaml`. `secret_scan.py` ищет по локальным файлам шаблоны известных токенов и ключей; найденное значение не печатается. `reference_review.py` сравнивает fingerprints с review baseline. `sdlc.py` проверяет артефакты и закрытие gates; открытые gates дают exit 1. `automate.py` запускает все проверки и собирает отчёт с human review queue; CI делает это еженедельно.

## Участие и поддержка

- [Как участвовать](CONTRIBUTING.md) — scope, окружение, проверки и правила документов.
- [Кодекс поведения](CODE_OF_CONDUCT.md) — ожидаемое поведение и порядок разбора нарушений.
- [Политика безопасности](SECURITY.md) — поддерживаемые версии, приватный отчёт и disclosure.
- [Поддержка](SUPPORT.md) — куда обращаться, что приложить и чего ждать.
- [Governance](GOVERNANCE.md) — роли, принятие решений и bus factor.
- [История изменений](CHANGELOG.md) — что вошло в версию.

## Лицензия

Код и документация распространяются по лицензии [MIT](LICENSE), если в файле или каталоге не указано иное. Сторонние материалы и их лицензии перечислены в [third-party notices](docs/reference/third-party.md).
