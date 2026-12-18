# ER-диаграмма базы данных

Схема создаётся миграциями Alembic (`migrations/versions/0001_initial.py`, `0002_messages.py`, `0003_effective_date_rules.py`).

```mermaid
erDiagram
    message ||--o{ validation_error : "содержит"
    validation_rule ||--o{ validation_error : "нарушено правило"

    message {
        bigint id PK
        varchar source
        varchar fmt
        varchar control_id
        varchar status
        timestamptz received_at
    }
    validation_error {
        bigint id PK
        bigint message_pk FK
        varchar rule_code FK
        varchar level
        varchar path
        varchar message
        varchar explanation
    }
    validation_rule {
        varchar code PK
        varchar group_name
        varchar level
        varchar description
    }
    patient_directory {
        varchar patient_id PK
        varchar family
        varchar given
        varchar birth_date
        varchar gender
        timestamptz updated_at
    }
```

| Таблица | Назначение |
|---------|------------|
| `message` | каждое проверенное сообщение: источник, формат, номер (MSH-10 или id FHIR), статус, время |
| `validation_error` | проблемы сообщения: код правила, уровень (error/warning), путь к полю, сообщение, пояснение |
| `validation_rule` | справочник правил (37 кодов), уровень по умолчанию |
| `patient_directory` | справочник пациентов из 1С (связь логическая: по идентификатору пациента) |

- Удаление сообщения удаляет его проблемы (`ON DELETE CASCADE`), неизвестный код правила запрещён внешним ключом.
- Диапазоны показателей хранятся не в базе, а в `config/ranges.yaml`.
- В таблицах нет фамилий и дат рождения из проверяемых сообщений; персональные данные есть только в справочнике из 1С.
