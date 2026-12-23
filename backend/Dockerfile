# EDU-VISION Backend — Production Dockerfile (Railway)
# Uses Python 3.13 slim + CPU-only PyTorch + Tesseract OCR to keep image lean.

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8000 \
    TESSERACT_CMD=tesseract \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# Minimal OS dependencies: OCR (Tesseract), OpenMP (PyTorch/NumPy), GLib, TLS roots
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        libglib2.0-0 \
        libgomp1 \
        tesseract-ocr \
        tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch first so sentence-transformers reuses it instead of CUDA wheels
COPY requirements.txt requirements-ai.txt ./
RUN pip install --upgrade pip \
    && pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements.txt -r requirements-ai.txt

# Copy application code and Alembic migrations
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

# Create runtime directories and run as a non-root user
# Note: if mounting a Railway Volume at /app/uploads or /app/data/chroma,
# set RAILWAY_RUN_UID=0 in Railway Variables so the volume is writable.
RUN mkdir -p /app/uploads /app/data/chroma /app/.cache/huggingface \
    && adduser --disabled-password --gecos "" --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# exec ensures SIGTERM reaches uvicorn directly for graceful lifespan shutdown
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
