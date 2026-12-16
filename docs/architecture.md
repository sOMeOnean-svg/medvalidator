# Архитектура

## Поток данных
```mermaid
flowchart LR
    A[1С / файл / папка / HTTP] -->|HL7 или FHIR| B[api]
    B --> C[application: сценарий проверки]
    C --> D[infrastructure: парсер HL7 / FHIR]
    D -->|Message| C
    C --> E[domain: правила и движок]
    E -->|Issue, статус| C
    C --> F[infrastructure: репозиторий PostgreSQL]
    C --> G[infrastructure: отчёты и CSV]
    C -->|статус и ошибки| B
    B -->|JSON| A
```

## Слои
| Слой | Папка | Содержимое | Зависит от |
|------|-------|------------|------------|
| domain | `src/validator/domain/` | `Message`, `Issue`, `Context`, правила, движок | никого |
| application | `src/validator/application/` | сценарии: проверить сообщение, отчёт за период, справочник пациентов | domain |
| infrastructure | `src/validator/infrastructure/` | парсеры HL7 и FHIR, чтение настроек, репозиторий, временное хранилище результатов (`spool.py`), отчёты | domain, application |
| api | `src/validator/api/` | маршруты FastAPI | application, domain |

Новое правило добавляется функцией `(message, ctx) -> [Issue]` в список правил: остальные слои не меняются.
Диапазоны и единицы живут в `config/ranges.yaml`.

## Интерфейсы
| Метод | Путь | Назначение |
|-------|------|------------|
| POST | `/validate` | проверить HL7 или FHIR (тело запроса, параметр `source`) |
| GET | `/messages/{id}` | результат проверки сообщения |
| GET | `/reports/summary` | сводка за период: проверено, отклонено, частые ошибки, по источникам |
| GET | `/reports/summary.csv` | то же в CSV |
| POST | `/patients/import` | справочник пациентов из 1С |
| GET | `/health` | проверка работы |

Папка с сообщениями загружается командой `python -m validator.cli folder <путь>`.

## Решения
- Парсеры работают с байтами, чтобы находить ошибки кодировки.
- Свои правила на чистых функциях без `hl7apy` и `fhir.resources`: проще тестировать и объяснять.
- СУБД PostgreSQL (обоснование в записке), миграции Alembic.
