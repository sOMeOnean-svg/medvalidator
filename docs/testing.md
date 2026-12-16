# Инструкция по выполнению тестов

Все данные в проекте вымышленные. Команды для Windows (PowerShell); в Linux и macOS они те же, кроме активации виртуального окружения.

## 1. Что проверяется

| Проверка | Команда | Ожидаемый результат |
|---|---|---|
| Автотесты без базы данных | `pytest -v` | `214 passed, 5 skipped` (5 тестов с базой пропущены) |
| Автотесты вместе с базой PostgreSQL | см. раздел 3 | `219 passed`, пропусков нет |
| Стиль кода | `flake8 src scripts tests migrations` | пустой вывод, код возврата 0 |
| Покрытие кода | `pytest --cov=src/validator` | около 94 % (с базой) |
| Ручная приёмка | раздел 5 | результаты по таблице раздела 5 |

Числа тестов могут стать больше, если вы добавите свои тесты; главное - строка `failed` не должна появляться.

## 2. Подготовка

**Вариант A - Docker (рекомендуется, ничего устанавливать не нужно).** Нужны Docker Desktop и Git.
```
cd medvalidator
cp .env.example .env          # затем в .env задайте DB_PASSWORD
```

**Вариант B - без Docker.** Нужен Python 3.12.
```
cd medvalidator
python -m venv .venv
.venv\Scripts\Activate.ps1                 # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt pytest-cov
$env:PYTHONPATH = "src"                    # Linux/macOS: export PYTHONPATH=src
```

## 3. Запуск автотестов

### 3.1 Без базы данных (быстро, 1-2 секунды)
Вариант A: `docker compose run --rm --no-deps app pytest -v`
Вариант B: `pytest -v`

Ожидается: `206 passed, 5 skipped`. Пропущенные тесты - это интеграционные тесты с базой (`tests/test_db_integration.py`, `tests/test_db_schema.py`), они включаются переменной `RUN_DB_TESTS=1`.

### 3.2 Вместе с PostgreSQL

Вариант A (Docker):
```
docker compose up -d db                      # дождитесь состояния healthy: docker compose ps
docker compose run --rm -e RUN_DB_TESTS=1 app sh -c "alembic upgrade head && pytest -v"
```

Вариант B (свой PostgreSQL 16; база и пользователь должны существовать):
```
$env:DB_HOST="localhost"; $env:DB_PORT="5432"; $env:DB_NAME="medvalidator"
$env:DB_USER="medvalidator"; $env:DB_PASSWORD="ваш_пароль"; $env:RUN_DB_TESTS="1"
alembic upgrade head
pytest -v
```
Ожидается: `219 passed`. Тесты с базой создают и удаляют только свои записи, но запускайте их на учебной базе, а не на рабочей.

### 3.3 Один файл или один тест
```
pytest tests/test_rules.py -v
pytest tests/test_spool.py::test_retry_pending_writes_results_to_database -v
pytest -k "pulse" -v
```

## 4. Стиль и покрытие
```
flake8 src scripts tests migrations          # замечаний быть не должно
pytest --cov=src/validator --cov-report=term-missing
```
Колонка `Miss` показывает строки, которые тесты не выполняли. Порог проекта - не ниже 90 %.

## 5. Ручная приёмка (для защиты)

Запустите систему: `docker compose up -d --build`, затем `docker compose ps` (db - healthy, app - Up). В PowerShell используйте `curl.exe`.

| № | Действие | Ожидаемый результат |
|---|---|---|
| 1 | `curl.exe -X POST --data-binary "@samples/valid/oru_r01.hl7" "http://localhost:8000/validate?source=lab"` | `"status": "accepted"`, `"stored": true`, список проблем пуст |
| 2 | `curl.exe -X POST --data-binary "@samples/invalid/hl7_pulse_too_high.hl7" "http://localhost:8000/validate?source=lab"` | `"status": "rejected"`, одна ошибка `RNG-002`, путь `OBX[1]-5`, пояснение |
| 3 | `curl.exe -X POST --data-binary "@samples/invalid/hl7_no_family.hl7" "http://localhost:8000/validate"` | `rejected`, `REQ-004` |
| 4 | `curl.exe "http://localhost:8000/messages/1"` | сохранённое сообщение с проблемами |
| 5 | `docker compose exec app python -m validator.cli folder samples/valid`, затем `... folder samples/invalid` | valid: `принято: 7`; invalid: `с предупреждениями: 4, отклонено: 44` (на пустой базе, в этом порядке) |
| 6 | `curl.exe "http://localhost:8000/reports/summary"` | число сообщений по статусам, частые правила, источники |
| 7 | `curl.exe -o summary.csv "http://localhost:8000/reports/summary.csv"` | файл `summary.csv` открывается в Excel |
| 8 | `curl.exe -X POST --data-binary "@samples/invalid/fhir_unsupported_type.json" "http://localhost:8000/validate"` | `rejected`, `PRS-004` (пустой Bundle тоже отклоняется с `PRS-004`: тест `test_empty_bundle_is_rejected`) |
| 9 | Отказ базы: `docker compose stop db`, повторите п. 2 | код 503, `"spooled": true`, файл появился в `exchange/pending/` |
| 10 | `docker compose start db`, подождите healthy, `docker compose exec app python -m validator.cli retry-pending` | `записано в базу: 1 из 1`, папка `exchange/pending/` пуста, п. 4 показывает сообщение |
| 11 | `docker compose exec app python -m validator.cli export1c` | в `exchange/` созданы `rezultaty_proverki.csv` и `oshibki_proverki.csv` |

Проверка SQL-скриптов отчёта (на пустой базе после `alembic upgrade head`):
```
docker compose exec -T db psql -U medvalidator -d medvalidator -v ON_ERROR_STOP=1 -f /sql/demo_data.sql
docker compose exec -T db psql -U medvalidator -d medvalidator -v ON_ERROR_STOP=1 -f /sql/queries.sql
```
Оба скрипта должны выполниться без ошибок (папка `db/` подключена в контейнер как `/sql`).

## 6. Если тест не прошёл

| Симптом | Причина и решение |
|---|---|
| `5 skipped` при запуске «с базой» | не задана `RUN_DB_TESTS=1`; задайте её (в PowerShell: `$env:RUN_DB_TESTS="1"`) |
| `connection refused` или `password authentication failed` | база не запущена или пароль в `.env` не совпадает с паролем, под которым база была создана; для чистого старта: `docker compose down -v`, затем `docker compose up -d db` |
| `relation "message" does not exist` | не применены миграции: `alembic upgrade head` |
| `ModuleNotFoundError: validator` | не задан `PYTHONPATH=src` (вариант B) |
| `port is already allocated` | порт 5432 или 8000 занят; измените сопоставление портов в `docker-compose.yml` |
| В PowerShell «кракозябры» при `curl.exe` | сохраняйте файлы в UTF-8 и используйте `--data-binary "@файл"`, а не `-d` |
| Тест на образцы падает после правки правил | обновите ожидания: `python scripts/make_samples.py` и проверьте `samples/expected.json` |

## 7. Автоматический запуск
При каждом push и запросе на слияние GitHub Actions выполняет три задания: `lint` (flake8), `test` (PostgreSQL 16, миграции, `pytest -v`), `docker` (сборка образа). Файл: `.github/workflows/ci.yml`. Результат смотрите на вкладке Actions репозитория: все три задания должны быть зелёными.
