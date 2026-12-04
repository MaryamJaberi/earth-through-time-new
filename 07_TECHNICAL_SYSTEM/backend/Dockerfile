FROM python:3.12-slim

WORKDIR /app

# Copy schema, taxonomy, registry, and pilot seed data
COPY 02_TAXONOMY /app/02_TAXONOMY
COPY 03_DATABASE /app/03_DATABASE
COPY 05_SOURCE_REGISTRY /app/05_SOURCE_REGISTRY
COPY 06_PILOT_DATASET /app/06_PILOT_DATASET
COPY 07_TECHNICAL_SYSTEM/backend /app/07_TECHNICAL_SYSTEM/backend

RUN pip install --no-cache-dir -r /app/07_TECHNICAL_SYSTEM/backend/requirements.txt

WORKDIR /app/07_TECHNICAL_SYSTEM/backend
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
