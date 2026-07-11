FROM python:3.11-slim


RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN python -m spacy download en_core_web_sm

COPY src/ ./src/
COPY config/ ./config/

RUN mkdir -p /data/input /data/output /data/logs

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

RUN useradd -m -u 1000 pipeline && chown -R pipeline:pipeline /app /data
USER pipeline

ENTRYPOINT ["python", "-m", "src.main"]
CMD ["run", "--config", "/app/config/config.yml"]