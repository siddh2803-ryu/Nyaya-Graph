FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for cryptography, psycopg2, and pyzbar
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libzbar0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY services/api/requirements.txt /app/services/api/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/services/api/requirements.txt

COPY . /app

WORKDIR /app/services/api

ENV PYTHONPATH=/app/services/api

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
