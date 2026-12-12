# Архитектура

## Поток данных
```mermaid
flowchart LR
    A[1С: выбор Excel] -->|POST /validate-excel| B[api]
    B --> C[application: сценарий проверки]
    C --> D[infrastructure: парсер Excel]
    D -->|записи Record| C
    C --> E[domain: движок и правила]
    E -->|список Issue| C
    C --> F[infrastructure: репозиторий PostgreSQL]
    C -->|run_id, ошибки| B
    B -->|JSON| A
```

## Слои
| Слой | Папка | Содержимое | Зависит от |
|------|-------|------------|------------|
| domain | `src/validator/domain/` | `Record`, `Issue`, правила, движок | никого |
| application | `src/validator/application/` | сценарии: проверить файл, показать прогон, история | domain |
| infrastructure | `src/validator/infrastructure/` | парсеры, репозитории, БД, отчёты | domain, application |
| api | `src/validator/api/` | маршруты FastAPI | application, domain |

Точка сборки (`src/validator/main.py`, появится в методичке 5) соединяет настройки, БД и API.
Проверка направления зависимостей: `python scripts/show_layers.py`, она же в тесте `tests/test_layers.py`.

## Внешние интерфейсы
| Метод | Путь | Назначение |
|-------|------|------------|
| POST | `/validate-excel` | проверить Excel, вернуть `run_id` и ошибки |
| GET | `/runs/{id}` | результат прогона |
| GET | `/runs` | история прогонов |
| GET | `/health` | проверка работы сервиса |

## Решения
- Свои правила на чистых функциях, без `hl7apy` и `fhir.resources`: проще тестировать и объяснять.
- Входные имена колонок заданы в `config/mapping.yaml`, а не в коде.
- Хранилище: PostgreSQL (основной режим), миграции Alembic; SQLite как запасной вариант без Docker.
