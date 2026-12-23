FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY static ./static
COPY schema_postgres.sql .

RUN mkdir -p /app/data /app/storage/public_uploads /app/storage/private_uploads \
    && useradd -m -u 1001 cwduser \
    && chown -R cwduser:cwduser /app

USER cwduser

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
