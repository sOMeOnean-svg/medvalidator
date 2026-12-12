# medvalidator

Валидатор медицинских данных (HL7/FHIR): проверка обязательных полей, диапазонов и кодировок.
Данные приходят из 1С в виде Excel-файла (листы «Пациент» и «Наблюдение»), результат - список ошибок.

Состояние: идёт пошаговая разработка по методичкам (каждая методичка = один коммит в `main`).

## Структура
| Путь | Назначение |
|------|------------|
| `src/validator/domain/` | модели, правила, движок проверки (без БД и сети) |
| `src/validator/application/` | сценарии: проверить файл, показать прогон |
| `src/validator/infrastructure/` | парсер Excel, репозитории, база, отчёты |
| `src/validator/api/` | HTTP-интерфейс (FastAPI) |
| `config/mapping.yaml` | соответствие колонок Excel полям модели |
| `docs/` | правила, архитектура, отчёты (`docs/reports/`) |
| `scripts/show_layers.py` | показывает слои и проверяет направление зависимостей |
| `tests/` | автотесты |

## Запуск в Docker (нужен Docker Desktop)
```
cp .env.example .env              # затем задайте DB_PASSWORD в .env
docker compose up -d --build      # приложение и PostgreSQL
docker compose ps                 # db должна быть healthy
docker compose run --rm --no-deps app pytest -v
docker compose down               # остановить (данные в томе сохраняются)
docker compose down -v            # остановить и удалить данные базы
```

## База данных (PostgreSQL, миграции Alembic)
```
docker compose up -d db
docker compose run --rm app alembic upgrade head          # создать схему (повторный запуск безопасен)
docker compose exec db psql -U medvalidator -d medvalidator -c "\dt"
docker compose exec db psql -U medvalidator -d medvalidator -f /sql/demo_data.sql
docker compose exec db psql -U medvalidator -d medvalidator -f /sql/queries.sql
docker compose run --rm -e RUN_DB_TESTS=1 app pytest -v   # тесты вместе с базой
```
Схема и ER-диаграмма: `docs/er.md`, `docs/er.png`. Запросы для отчёта: `db/queries.sql`.

## Команды без Docker
```
pip install -r requirements.txt
python scripts/show_layers.py
pytest -v
```
