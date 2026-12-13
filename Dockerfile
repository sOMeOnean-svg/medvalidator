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

# HTTP-сервис; в docker-compose перед запуском применяются миграции (alembic upgrade head)
EXPOSE 8000
CMD ["uvicorn", "validator.main:app", "--host", "0.0.0.0", "--port", "8000"]
