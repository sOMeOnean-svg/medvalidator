FROM python:3.12-slim

WORKDIR /srv
ENV PYTHONPATH=/srv/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# зависимости отдельным слоем: пока requirements.txt не менялся, слой берётся из кэша
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY config ./config
COPY scripts ./scripts
COPY tests ./tests
COPY samples ./samples
COPY migrations ./migrations
COPY alembic.ini pytest.ini README.md ./

# До методички 5 приложение не слушает порт: контейнер просто остаётся запущенным,
# команды выполняются через docker compose run / exec. В методичке 5 здесь будет запуск uvicorn.
CMD ["sleep", "infinity"]
