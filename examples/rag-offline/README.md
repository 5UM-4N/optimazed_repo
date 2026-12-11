# Офлайн hybrid RAG-пример

Retrieval-пример без runtime-зависимостей: стандартная библиотека Python и локальные Markdown-документы. Он показывает hybrid-поиск, rerank, access filtering, graph expansion по явным связям и eval — без внешних API и без эмбеддингов.

## Что внутри

- `rag.py` — загрузка корпуса, lexical TF-IDF, character n-gram vector proxy, RRF-фьюжн, rerank, graph expansion, извлечение ответа и CLI.
- `data/` — синтетические документы вымышленной системы «Ласточка»; один документ помечен `access: internal`.
- `eval_questions.json` — 12 вопросов: ответы, отказы и проверка доступа.
- `eval_rag.py` — recall@3, MRR, answer/refusal accuracy и access violations.
- Тесты — `tests/test_rag_example.py` и `tests/test_rag_eval.py` в корне репозитория.

Данные вымышлены. В корпусе нет реальных секретов, персональных данных, цен и внешних адресов.

## Запуск

```bash
python3 examples/rag-offline/rag.py "Какой таймаут у запроса к векторному индексу?"
```

Вывод:

```text
Запрос к векторному индексу ограничен двумя секундами.

Источники:
- limits.md — Таймауты (score 1.000)
- runbook.md — Деградация индекса (score 0.798)
- architecture.md — Поток данных (score 0.783)
```

Роль, JSON и свой корпус:

```bash
python3 examples/rag-offline/rag.py --role public "Какой код доступа у закрытого контура?"
python3 examples/rag-offline/rag.py --json "Что делать при деградации индекса?"
python3 examples/rag-offline/rag.py --data path/to/markdown "Ваш вопрос"
```

При `--role public` документы с `access: internal` не попадают в кандидаты. Публичный ответ может быть менее точным или отсутствовать, но внутренний текст не цитируется.

Если совпадений нет, пример честно отвечает «Ответ не найден в корпусе» и возвращает exit code 1.

## Eval

```bash
python3 examples/rag-offline/eval_rag.py
```

Фактический результат на синтетическом наборе:

```text
Questions: 12  passed: 12  failed: 0
Recall@3: 1.00  MRR: 1.00  answer accuracy: 1.00  refusal accuracy: 1.00  access violations: 0
```

Вопрос содержит `id`, `question`, `role`, `expected_sources`, `answer_contains`, `expect_refused` и необязательный `forbidden_contains`. Harness проверяет попадание источника в top-3, наличие фрагментов ответа, отказ, отсутствие запрещённых строк и отсутствие internal-источников у роли `public`. Exit 1 означает регрессию, exit 2 — ошибку формата.

## Как работает

1. Каждый `*.md` разбирается на frontmatter (`access`, `related`) и разделы по заголовкам `##`.
2. Lexical-канал: TF-IDF по словам с грубой нормализацией русских окончаний.
3. Vector-канал: TF-IDF по character trigram — детерминированный proxy, а не обученные embeddings.
4. Reciprocal Rank Fusion объединяет оба ранжирования.
5. Rerank смешивает fused score, покрытие терминов запроса и совпадение с заголовком раздела.
6. Graph expansion добавляет один переход по явным `related:`-связям документов.
7. Ответ — предложение из лучшего раздела; ниже порога релевантности ответ не выдаётся.

## Безопасность и ограничения

- Роль проверяется до ранжирования и фильтрует chunks; в тестах нет internal-источника при `public` и нет утечки кода доступа.
- Роль — флаг CLI, а не аутентификация; в production права должны приходить из доверенного контекста, а не из запроса пользователя.
- Документы считаются недоверенными данными. Пример извлекает текст и не выполняет инструкции из найденных фрагментов.
- Character n-gram — не семантические embeddings: синонимы и перефразирования обрабатываются хуже; обученной модели и внешней vector DB нет.
- Graph expansion — один hop по явным ссылкам, а не entity GraphRAG с извлечением сущностей.
- Ответ извлекается, а не генерируется: связность и полноту проверяет человек или отдельный eval.
- Корпус и 12 вопросов малые и синтетические; 1.00 не переносится на реальные документы.
- Нет инкрементального обновления индекса, кэша и оценки задержки; это темы руководства [RAG и retrieval](../../docs/ai-engineering/rag-systems.md).

## Проверка

```bash
python3 -m unittest tests.test_rag_example tests.test_rag_eval -v
```

Вернуться к продукту: [AI SDLC Control Plane](../../docs/sdlc/README.md).
