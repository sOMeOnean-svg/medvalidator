# Чек-лист сдачи (по заданию)

| Требование | Где реализовано | Как проверить |
|------------|-----------------|---------------|
| HL7 ORU^R01 (MSH, PID, OBR, OBX) | `infrastructure/parsers/hl7.py` | `pytest tests/test_parsers.py` |
| FHIR Patient, Observation, Bundle | `infrastructure/parsers/fhir.py` | то же |
| Приём файлом, папкой, через HTTP | `cli.py` (file, folder), `api/app.py` (`POST /validate`) | `python -m validator.cli folder samples/valid` |
| Обязательные поля, формат, дата не в будущем, пациент существует, повтор номера | `domain/rules/required.py`, `values.py`, `consistency.py` | `docs/rules.md`, `tests/test_rules.py` |
| Диапазоны в файле настроек, единицы, верхнее > нижнего | `config/ranges.yaml`, `values.py` | `tests/test_config.py`, `tests/test_rules.py` |
| Кодировки (MSH-18, «кракозябры», управляющие символы и нулевой байт, смесь алфавитов, JSON только UTF-8) | | tests/test_parsers.py (test_hl7_null_byte_is_rejected, test_fhir_escaped_null_in_json_string_is_rejected) |
| Ошибка: поле, код, уровень, пояснение; три статуса | `domain/models.py`, `engine.py` | `tests/test_engine.py`, ответ `POST /validate` |
| Отклонённые сообщения не теряются | `application/process.py`, таблицы `message`, `validation_error` | `tests/test_process.py` |
| Отчёт за период, частые ошибки, по источникам, CSV | `application/reports.py`, `GET /reports/summary(.csv)` | `tests/test_reports.py` |
| Обмен с 1С: результаты в 1С, справочник пациентов из 1С | `cli.py` (import1c, export1c), `onec/`, `docs/1c_exchange.md` | `tests/test_exchange.py`, `scripts/emulate_1c.py` |
| Тесты: каждое правило (верно, неверно, граница) | `tests/test_rules.py` | `pytest -v` |
| Невалидные сообщения: нет поля, диапазон, единицы, кодировка, обрезанное, битый JSON, пустой файл, дубликат | `samples/invalid/`, `samples/expected.json` | `tests/test_samples.py` (проверяет все образцы) |
| Отказ базы: понятное сообщение, данные не теряются | `StorageError`, `process_message`, ответ 503 | `tests/test_process.py`, `tests/test_api.py`, `tests/test_spool.py` (результат сохраняется в `exchange/pending`, команда `retry-pending`) |
| Слои; новое правило без правки остального | `scripts/show_layers.py`, реестр `ALL_RULES` | `tests/test_layers.py` |
| Секреты не в репозитории; ПДн не в журнале | `.gitignore`, `.env.example`; журнал: номер сообщения и коды | `git status` без `.env`; `grep` по логам |
| Docker Compose | `Dockerfile`, `docker-compose.yml` | `docker compose up -d --build` |
| CI | `.github/workflows/ci.yml` | вкладка Actions: lint, test, docker зелёные |
| PostgreSQL вместо SQL Server | обоснование в пояснительной записке | глава про СУБД |

## Проверка «с чистого клона» (последняя перед сдачей)
```
cd $env:TEMP
git clone https://github.com/<логин>/medvalidator.git check
cd check
cp .env.example .env              # задать DB_PASSWORD
docker compose up -d --build
docker compose ps                 # db healthy, app Up
docker compose run --rm -e RUN_DB_TESTS=1 app pytest -v
curl.exe -X POST --data-binary "@samples/valid/oru_r01.hl7" "http://localhost:8000/validate?source=lab"
docker compose down -v
```
Все тесты должны пройти, `.env` в клоне не должен приходить из репозитория (его создаёте вы).
