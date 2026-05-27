FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/packages/factory-events:/app/services/simulator:/app/services/ingestion:/app/services/process-sentinel:/app/services/api

WORKDIR /app

COPY requirements-dev.txt pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements-dev.txt

COPY packages ./packages
COPY services ./services

EXPOSE 8000

CMD ["uvicorn", "factory_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
