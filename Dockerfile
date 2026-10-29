# Image du dashboard AI Jobs Market
FROM python:3.12-slim

# Pas de .pyc, logs non bufferisés (visibles tout de suite dans kubectl logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_PATH=/app/data/ai_jobs_market_2025_2026.csv

WORKDIR /app

# Dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code puis données
COPY app/ /app/
COPY data/ /app/data/

# Ne pas tourner en root (annexe G du sujet)
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["gunicorn", "--workers", "2", "--preload", "--bind", "0.0.0.0:8000", "--timeout", "30", "app:app"]
