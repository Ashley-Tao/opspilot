FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV EMBEDDING_MODEL=/app/models/bge-small-zh-v1.5
ENV HF_HUB_OFFLINE=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN python -m pip install --no-cache-dir \
    --index-url https://download.pytorch.org/whl/cpu \
    torch==2.15.0

RUN python -m pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data
COPY models ./models

RUN python -m app.rag.ingestion

EXPOSE 8000

CMD ["sh", "-c", "python -m app.database.init_db && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]