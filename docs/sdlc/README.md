# AI SDLC Control Plane

> **English Overview:** An operational control plane for managing the full AI-assisted software development lifecycle. Rather than a generic checklist, it enforces structured artifacts (`task.json`, plans, verification, security/privacy/legal checks) and quality gates via `python3 scripts/sdlc.py` (`init`, `status`, `check`, `learn`, `migrate`) with machine-readable `--json` output and explicit exit codes (`0` pass, `1` error/open gate, `2` usage, `3` open gates in `status`). See [weaknesses](weaknesses.md), [lifecycle](lifecycle.md), and the [CLI contract](#cli-контракт) below.

Операционный контур для управления полным циклом разработки с помощью ИИ. Это не курс и не каталог ссылок: продукт задаёт артефакты, роли, gates и проверки, которые делают обход verification, security, privacy, legal и human oversight видимым и требуют evidence.

## Зачем это нужно

ИИ ускоряет генерацию, но систематически ошибается в планировании, проверке, безопасности и оценке собственного результата. Продукт снижает риски этих слабостей не обещаниями, а обязательными артефактами и evidence. Карта контролей находится в [слабостях ИИ](weaknesses.md), полный процесс — в [жизненном цикле](lifecycle.md).

## Быстрый старт

Создайте рабочее пространство задачи:

```bash
python3 scripts/sdlc.py init demo-task --title "Проверка входного значения" --owner "team-or-person"
```

Команда создаёт `work/demo-task/` с `task.json` и шаблонами артефактов. `new` остаётся совместимым псевдонимом. Каталог `work/` не коммитится. Для отдельного примера в репозитории можно указать `--output examples/demo-task`; существующий `examples/sdlc-demo` уже заполнен и не пересоздаётся.

Проверьте состояние:

```bash
python3 scripts/sdlc.py status work/demo-task
```

`status` показывает gates и возвращает `0`, если всё закрыто, `3` при открытых gates и `1` при структурной ошибке. После заполнения артефактов и закрытия gates запустите:

```bash
python3 scripts/sdlc.py check work/demo-task
```

`check` проверяет обязательные поля `task.json`, наличие артефактов, обязательные разделы и закрытие gates; открытые gates дают exit 1. `check --all` проверяет `examples` и `work`, либо каталоги из `--root`. Проверка структурная: содержательность evidence оценивает человек или отдельный reviewer.

## CLI-контракт

| Команда | Назначение | JSON |
|---|---|---|
| `init <id>` (`new`) | Создать workspace из шаблонов | `--json`: `path`, `schema_version`, `files`, `next` |
| `check [path\|--all]` | Проверить артефакты и gates | `--json`: массив отчётов |
| `status <path>` | Показать gates одной задачи | `--json`: объект с теми же полями, что элемент `check` |
| `learn <path>` | Создать learning record | `--json`: `path`, `task`, `created` |
| `migrate <path>` | Перевести schema v1 в v2 | `--json`: `path`, `schema_version`, `migrated`, `autonomy_created`, `release_blocked` |

Коды выхода: `0` — успех; `1` — ошибка валидации или выполнения; `2` — ошибка использования (например, не передан путь); `3` — открытые gates у `status`. При `--json` в stdout выводится только JSON-документ, диагностика остаётся в stderr. Поля `path` и `files` содержат путь в том виде, в котором он передан или построен, и пригодны для автоматизации.

## Что входит

- [Жизненный цикл](lifecycle.md) — этапы, entry/exit criteria, артефакты и gates.
- [Слабости ИИ и контроли](weaknesses.md) — какие риски снижает продукт и какое evidence требует.
- [Роли и skills](roles.md) — кто принимает решение и какие процедуры использует.
- [Шаблоны](templates/README.md) — task contract, context pack, design, system card, autonomy plan, risk register, eval plan, release checklist, decision log и optional task/review/learning/incident records.
- [`task.schema.json`](task.schema.json) — JSON Schema для `task.json`; структурная проверка выполняется в `scripts/sdlc.py`.
- [Пример](../../examples/sdlc-demo/README.md) — синтетическая задача с pass и waived gates, показывающая границу evidence.
- `scripts/sdlc.py` — создание workspace, status, проверка gates, миграция schema и learning record.

## Модель задачи

Каждая задача — отдельный каталог:

```text
work/<task-id>/
├── task.json
├── task-contract.md
├── context-pack.md
├── design.md
├── system-card.md
├── autonomy-plan.md
├── risk-register.md
├── eval-plan.md
├── release-checklist.md
└── decision-log.md
```

`task.json` хранит идентификатор, владельца, риск, уровень автономности, budgets и статусы gates. Его структура описана в [`task.schema.json`](task.schema.json) (JSON Schema 2020-12): `sdlc.py check` проверяет типы, обязательные поля, enum-значения, диапазоны и запрет лишних свойств, а затем применяет семантические правила, которые схема не выражает (подсказки evidence, порядок release gates, approval для high risk). `autonomy-plan.md` задаёт разрешённые действия, scope, approvals, stop conditions и kill switch. CLI проверяет структуру policy и наличие approver/evidence перед high-risk release, но не аутентифицирует approver, не проверяет достоверность evidence, не создаёт sandbox и не enforce-ит runtime tools/budgets. Reviewer должен проверить approval через доверенный канал, а runtime — исполнять policy. Для schema v1 доступна команда `python3 scripts/sdlc.py migrate <task-dir>`; default — `approve` (для high risk — `suggest`). `learning-record.md` создаётся командой `learn`; `incident-report.md` добавляется при инциденте.

## Автоматизация

Сводный отчёт по документации, gates, источникам, тестам и repo map собирается командой `python3 scripts/automate.py --write reports/status.md`; CI делает это еженедельно. Человек разбирает `Human review queue` и принимает решения. Подробности: [автоматизация проекта](../automation.md).

## Самообучение

Если сработал триггер из [самообучения агентов](../agent-engineering/self-learning.md), создайте запись обучения:

```bash
python3 scripts/sdlc.py learn work/demo-task
```

Заполните trigger, evidence, lesson, target, scope/expiry и verification. Правило становится частью проекта только после human review, особенно для `AGENTS.md` и skills; эффект измеряется после активации. Одна запись на задачу; `--force` заменяет её, поэтому сохраните предыдущую версию.

## Сценарий с агентом

1. Агент применяет [sdlc-intake](../../.opencode/skills/sdlc-intake/SKILL.md) и заполняет task contract.
2. Вы создаёте workspace через `new` или вручную и подтверждаете границы и риск.
3. Агент вносит минимальный diff и обновляет decision log.
4. Агент применяет [sdlc-verify](../../.opencode/skills/sdlc-verify/SKILL.md) и заполняет eval plan только реальным evidence.
5. Перед release агент или человек применяет [sdlc-release](../../.opencode/skills/sdlc-release/SKILL.md).
6. Для независимой проверки используйте read-only [sdlc-release-reviewer](../../.opencode/agents/sdlc-release-reviewer.md).

Агент не получает право отмечать gate `pass` без evidence. Если evidence нет, правильный результат — `pending` или `fail`.

## Gates

| Gate | Когда pass | Минимум evidence |
|---|---|---|
| intake | Задача, пользователи, критерии и non-goals зафиксированы | task-contract |
| design | Решение, альтернативы, риски и rollback описаны | design, system card |
| plan | План, stop conditions и владельцы определены | task-contract |
| implementation | Изменение ограничено и воспроизводимо | decision-log.md с diff/commit |
| verification | Критерии проверены тестами или eval | eval-plan |
| review | Риски, security и privacy проверены независимо | risk-register, review notes |
| release | Rollback, мониторинг и владелец готовы | release-checklist |

Gate со статусом `pass` требует непустые `owner` и `evidence`, а evidence должен ссылаться на ожидаемый артефакт; для implementation evidence — `decision-log.md` с diff/commit внутри. `waived` дополнительно требует причину. Release не может быть `pass`, пока предыдущие gates не `pass` или `waived`. Соответствие evidence таблице проверяется структурно; его достаточность оценивает человек.

## Правила

- Не отмечайте gate `pass`, если evidence не воспроизводится.
- Не заменяйте eval, security review и legal review ссылкой на этот документ.
- Не используйте автоматическое обновление источников как подтверждение содержания.
- Не публикуйте секреты, персональные данные и локальные пути в артефактах.
- Высокорисковые решения требуют human approval и профильного review.

## Ограничения

Продукт помогает организовать работу и сделать пробелы видимыми. Он не гарантирует корректность модели, не заменяет юридическое заключение, аудит безопасности и предметную экспертизу. Проверки не исполняют код из workspace и отклоняют symlink-артефакты; они не подтверждают безопасность содержимого. Если evidence отсутствует, правильный статус — `pending` или `fail`, а не `pass`.
