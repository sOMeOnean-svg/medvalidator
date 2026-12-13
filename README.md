# medvalidator

Валидатор медицинских данных: принимает сообщения HL7 v2 (ORU^R01) и ресурсы FHIR R4 (Patient, Observation, Bundle),
проверяет обязательные поля, диапазоны значений и кодировки, сохраняет результат и формирует отчёты.
1С - рабочее место пользователя (результаты проверки, справочник пациентов). Все данные вымышленные.

Состояние: идёт пошаговая разработка по методичкам (каждая методичка = один коммит в `main`).

## Структура
| Путь | Назначение |
|------|------------|
| `src/validator/domain/` | модели, правила, движок проверки (без БД и сети) |
| `src/validator/application/` | сценарии: проверить файл, показать прогон |
| `src/validator/infrastructure/` | парсеры HL7 и FHIR, репозитории, база, отчёты |
| `src/validator/api/` | HTTP-интерфейс (FastAPI) |
| `config/ranges.yaml` | допустимые диапазоны и единицы показателей, лимиты |
| `samples/` | примеры верных и невалидных сообщений, `samples/README.md` |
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
