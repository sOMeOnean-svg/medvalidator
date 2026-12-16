## Запуск проекта

1. Создайте файл `.env` на основе шаблона:
   ```bash
   cp .env.example .env
   ```
   *(Для Windows PowerShell: `Copy-Item .env.example .env`)*

2. Запустите контейнеры, примените миграции и прогоните тесты:
   ```bash
   docker compose up -d --build
   docker compose run --rm -e RUN_DB_TESTS=1 app sh -c "alembic upgrade head && pytest -v"
   ```
