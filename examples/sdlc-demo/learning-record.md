# Learning record: Проверка длины входного значения

- ID: sdlc-demo
- Owner: demo-owner
- Risk: low
- Date: 2026-11-30

## Trigger

Ревью демонстрационного примера показало, что синтетическую задачу легко принять за production evidence.

## Observation

В первой версии `task.json` гейты `implementation`, `verification` и `release` были закрыты как `pass`, хотя кода, eval и релиза не было.

## Evidence

- Коммит `9dc821c`: пример добавлен с `pass` для гейтов без реализации.
- `git show 9dc821c:examples/sdlc-demo/task.json` — воспроизводимая первая версия.
- Текущий `task.json` — `pass` заменён на `waived` с причиной.
- `python3 scripts/sdlc.py check --all` — структурная проверка.

## Lesson

Для non-applicable gates правильный статус — `waived` с причиной, а не `pass`. `pass` означает, что evidence существует и воспроизводится.

## Proposed change

- Target: пример, шаблон и skill `sdlc-release`.
- Минимальное изменение: заменить ложные `pass` на `waived`, добавить причину и проверку, что release не закрывается без evidence.
- Почему выбран этот уровень: правило относится к процессу SDLC, а не к одной задаче.

## Scope and expiry

- Где применяется: задачи AI SDLC Control Plane и демонстрационные workspace.
- Где не применяется: реальные задачи, где evidence существует.
- Когда пересмотреть: после изменения модели gates или шаблонов.

## Verification

- Структурная проверка: `python3 scripts/sdlc.py check --all`.
- Сравнение: `git show 9dc821c:examples/sdlc-demo/task.json` и текущий `task.json`.
- Что считать regression: `pass` без evidence или `waived` без причины.
- Эффект на будущие задачи: `н/д`, отдельных измерений не проводилось.

## Decision

- Статус: accepted для документации и примера.
- Владелец решения: demo-owner.
- Причина: пример должен показывать границу evidence, а не имитировать релиз.
- Дата пересмотра: 2027-02-28.
- Ограничение: эффект правила на реальные задачи не измерен.
