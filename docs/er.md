# ER-диаграмма базы данных

Схема создаётся миграцией `migrations/versions/0001_initial.py` (Alembic). Картинка: `docs/er.png`.

```mermaid
erDiagram
    validation_run ||--o{ validation_error : "содержит"
    validation_rule ||--o{ validation_error : "нарушено правило"

    validation_run {
        bigint id PK
        varchar file_name
        timestamptz created_at
        int patient_rows
        int observation_rows
        int error_count
    }
    validation_error {
        bigint id PK
        bigint run_id FK
        varchar rule_code FK
        varchar sheet
        int row_num
        varchar column_name
        varchar message
    }
    validation_rule {
        varchar code PK
        varchar group_name
        varchar description
    }
    observation_ref {
        varchar loinc_code PK
        varchar name
        varchar unit
        numeric min_value
        numeric max_value
    }
```

| Таблица | Назначение |
|---------|------------|
| `validation_run` | один прогон проверки (загруженный файл) |
| `validation_error` | найденные ошибки с причиной: лист, строка, колонка, код правила, сообщение |
| `validation_rule` | справочник правил, естественный ключ `code` |
| `observation_ref` | справочник наблюдений: LOINC, единицы, диапазон (связь логическая: по коду из проверяемых данных) |

Удаление прогона удаляет его ошибки (`ON DELETE CASCADE`). Неизвестный код правила в ошибке запрещён внешним ключом.
