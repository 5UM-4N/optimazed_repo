# InfoSec и legal readiness для AI-систем

AI-система включает не только модель: в security/legal scope входят данные, prompts, retrieval, tools, CI/CD, providers, serving, логи, outputs и люди, принимающие решения. Этот checklist помогает собрать вопросы и evidence; он не заменяет legal advice, отраслевой аудит или security assessment.

## 1. Установите границы системы

Составьте inventory:

- модели, версии, artifacts, лицензии и происхождение;
- training/eval/production data, indexes, embeddings, caches, backups и logs;
- prompts, system instructions, tools, permissions, APIs и агентные workflow;
- providers, subprocessors, MCP/CLI/integrations, repositories, build runners и deployment targets;
- секреты, ключи, service identities и персональные/конфиденциальные данные;
- владельцы, пользователи, затронутые лица и регионы обработки.

Нарисуйте trust boundaries и data flows: откуда приходит каждый input, кто может его читать, что отправляется наружу и где остаются производные копии.

## 2. Базовые InfoSec controls

- **Identity и доступ:** least privilege для agent, runtime, CI и операторов; отдельные identities и scopes; отзыв credentials; регулярный review прав.
- **Secrets:** secret manager вместо prompt/env dumps; минимальный scope/срок, rotation, redaction logs; никогда не помещать ключи в fixtures, generated docs или model context.
- **Supply chain:** проверять издателя и источник model weights, packages, tools и actions; фиксировать версии/hashes; оценивать licenses, vulnerability disclosures и обновления.
- **Network и runtime:** закрывать ненужный egress и публичные endpoints; authn/authz, quotas и rate limits; изолировать untrusted files/code; ограничивать CPU/GPU, память, время и расходы.
- **Data protection:** шифрование в транзите/хранении согласно архитектуре; tenant isolation; retention/deletion, backup и доступ к logs; не отправлять чувствительные данные поставщику без разрешённой политики.
- **Application security:** schema validation, safe output handling, защита от injection и authorization bypass; tool permissions проверяются на сервере, а не доверяются модели.
- **Resilience:** dependency/update process, patching, rollback, backup restore test, incident escalation, kill switch и fallback.
- **Verification:** threat model, abuse cases, security tests, review сложных границ и исправление findings до rollout.

Безопасность не доказывается одним prompt, фильтром, model card, сертификатом поставщика или успешным test suite. Контроль должен быть привязан к угрозе и проверен в целевой среде.

## 3. Вопросы по договорам и провайдерам

До передачи данных или покупки зафиксируйте ответы поставщика и внутреннего владельца:

- Какие данные принимаются, сохраняются, логируются или используются для обучения/улучшения?
- Какие retention/deletion сроки, регионы, subprocessors и transfer mechanisms действуют?
- Кто может просматривать данные, outputs, traces и abuse reports?
- Как уведомляют об инцидентах, изменении модели, прекращении сервиса и удалении аккаунта?
- Каковы права и ограничения на модельные weights, datasets, generated outputs и коммерческое использование?
- Что происходит при отказе, прекращении договора, смене региона или миграции к другому провайдеру?
- Разрешены ли выбранные способы использования, автоматизация, нагрузка и типы данных согласно актуальным условиям?

Сохраняйте дату, версию условий, договор/ответственного и принятые исключения. Рекламное описание сервиса не заменяет договор и техническую проверку.

## 4. Legal review matrix

Юрист или профильный compliance-специалист должен определить применимость по конкретному продукту, субъектам, данным, сектору и юрисдикциям. Минимально соберите вопросы:

| Область | Что проверить с ответственным специалистом |
|---|---|
| Privacy/data protection | Роли сторон, цель и основание обработки, notices/consent где применимо, права лиц, DPIA/оценка влияния, retention, transfers и deletion |
| Intellectual property | Права на training/eval corpora, third-party code/models, license obligations, provenance и план ответа на claims |
| Consumer/product | Корректность заявлений о возможностях, раскрытие AI-взаимодействия, ответственность, доступность и redress channel |
| High-impact use | Допустимость автоматизированного решения, human oversight, объяснимость, appeal и ограничения применения |
| Records/governance | Какие документы, approvals, audit trail, risk assessments и evidence нужно сохранять |
| Sector/jurisdiction | Специальные требования здравоохранения, финансов, образования, публичного сектора, несовершеннолетних и трансграничной работы |

Не выводите обязанность или освобождение от неё из общего benchmark, provider setting или открытой страницы без анализа применимости. Требования и сроки меняются; фиксируйте юрисдикцию, версию нормы и дату проверки.

## 5. Release gate и evidence

До запуска назначьте владельца по каждому открытого пункту и сохраните:

- architecture/data-flow и threat model;
- [system card](system-card-template.md) целевой версии с ограничениями и human oversight;
- data/model/software provenance и проверенные лицензии/договоры;
- security/privacy тесты, результаты, exceptions и остаточный риск;
- перечень provider/subprocessor, scopes, retention, egress и logging controls;
- incident contacts, kill switch, rollback и способ исполнения прав на удаление;
- legal/compliance decision с областью применения, датой и ответственным специалистом.

Нельзя завершать gate, пока критичный риск не закрыт/формально принят ответственным лицом и нет работающего способа остановить систему. Изменения назначения, данных, модели, поставщика или автономности требуют повторной оценки.

Для ведения вопросов, evidence и ответов специалиста используйте [legal review tracker](legal-review-tracker.md). Он не заменяет заключение и не подтверждает применимость требований.

Связанные процедуры: [управление AI-рисками](risk-management.md), [privacy и инциденты](privacy-and-incidents.md), [serving и эксплуатация](serving-and-operations.md), [управление данными](data-governance.md).
