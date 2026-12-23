# One image for every Sanad service. The command in compose.yaml decides which one runs.
FROM python:3.13-slim AS app

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src FASTEMBED_CACHE_PATH=/models HF_HUB_DISABLE_TELEMETRY=1
# The containers are read-only, so the downloader must keep its cache and logs on the models volume too
ENV HF_HOME=/models/huggingface
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --system --uid 10001 sanad && mkdir /models && chown sanad /models
COPY --chown=sanad . .
USER sanad

# The same image plus pytest, only for the tests service
FROM app AS tests
USER root
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
USER sanad
