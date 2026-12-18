# medvalidator

![CI](https://github.com/sOMeOnean-svg/medvalidator/actions/workflows/ci.yml/badge.svg)

Валидатор медицинских данных: принимает сообщения HL7 v2 (ORU^R01) и ресурсы FHIR R4 (Patient, Observation, Bundle),
проверяет обязательные поля, диапазоны значений и кодировки, сохраняет результат в PostgreSQL и формирует отчёты.
1С — рабочее место пользователя (результаты проверки, справочник пациентов). Все данные вымышленные.

## Почему PostgreSQL
В задании указан SQL Server. Выбран PostgreSQL, потому что:
- открытая СУБД без лицензионных ограничений для учебной работы;
- удобная работа в Docker (официальный образ, healthcheck, volume);
- Alembic и SQLAlchemy поддерживают PostgreSQL «из коробки»;
- для объёма данных проекта (сообщения, ошибки, справочник пациентов) возможностей PostgreSQL достаточно.

Ограничения текущей версии (осознанно):
- в FHIR Observation берётся valueQuantity либо component (только давление: коды 8480-6, 8462-4, systolic, diastolic); другие value[x] не разбираются;
- в HL7 проверяются все сегменты PID, но субъект наблюдений берётся из первого PID;
- при недоступной базе результат не теряется (см. «Если база недоступна»), но номер записи появится только после `retry-pending`; правила CON-001 и WRN-002 при этом заново не вычисляются;
- сообщение с нулевым символом (HL7 и FHIR) отклоняется с кодом ENC-004.

## Структура
| Путь | Назначение |
|------|------------|
| `src/validator/domain/` | модели, правила, движок проверки (без БД и сети) |
| `src/validator/application/` | сценарии: проверить файл, показать прогон |
| `src/validator/infrastructure/` | парсеры HL7 и FHIR, репозитории (PostgreSQL, память), база |
| `src/validator/api/` | HTTP-интерфейс (FastAPI) |
| `config/ranges.yaml` | допустимые диапазоны и единицы показателей, лимиты |
| `samples/` | примеры верных и невалидных сообщений, `samples/README.md` |
| `docs/` | правила, архитектура, отчёты (`docs/reports/`) |
| `scripts/show_layers.py` | показывает слои и проверяет направление зависимостей |
| `tests/` | автотесты |

## Запуск в Docker (нужен Docker Desktop)
```
cp .env.example .env                  # затем задайте DB_PASSWORD в .env
docker compose up -d --build          # PostgreSQL + миграции + HTTP-сервис на порту 8000
docker compose ps                     # db должна быть healthy
```
Документация API: http://localhost:8000/docs

## Использование
HTTP (PowerShell; `curl.exe`, не `curl`):
```
curl.exe -X POST --data-binary "@samples/valid/oru_r01.hl7" "http://localhost:8000/validate?source=lab"
curl.exe "http://localhost:8000/messages/1"
curl.exe "http://localhost:8000/reports/summary"
curl.exe -o summary.csv "http://localhost:8000/reports/summary.csv"
curl.exe -X POST --data-binary "@patients.csv" "http://localhost:8000/patients/import"
```
Консоль (внутри контейнера):
```
docker compose exec app python -m validator.cli file samples/valid/oru_r01.hl7
docker compose exec app python -m validator.cli folder samples/valid
docker compose exec app python -m validator.cli report --csv summary.csv
```
Остальные команды Docker:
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

## Если база недоступна
Сервис отвечает кодом 503, а результат проверки сохраняет в файл `exchange/pending/*.json` (папку можно задать переменной `SPOOL_DIR`).
В ответе `"stored": false`, `"spooled": true`. Когда база снова работает, результаты записываются командой:
```
docker compose exec app python -m validator.cli retry-pending
```
Файл удаляется только после успешной записи; если база ещё недоступна, файлы остаются и команду можно повторить.

## Обмен с 1С
Через папку `exchange/` (CSV, `;`, UTF-8): `import1c` загружает справочник пациентов, `export1c` выгружает результаты проверки.
Формат: `docs/1c_exchange.md`, обработка 1С: `onec/README.md`, эмулятор: `scripts/emulate_1c.py`.

## Тесты и стиль
Подробная инструкция (с базой и без, ожидаемые результаты, ручная проверка): `docs/testing.md`.

```
pytest -v                                            # локально (тесты с базой пропускаются)
docker compose run --rm -e RUN_DB_TESTS=1 app pytest -v   # вместе с базой
flake8 src scripts tests migrations
```
CI (GitHub Actions): flake8, pytest с PostgreSQL, сборка Docker-образа. Чек-лист сдачи: `docs/checklist.md`.

## Команды без Docker
```
pip install -r requirements.txt
python scripts/show_layers.py
pytest -v
```
