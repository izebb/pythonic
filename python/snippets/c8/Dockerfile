# Image of the churn service with the packaged model inside.
# Build: docker build -t churn-service:1.0.0 .
# For repeatable builds, pin the base image by digest: python:3.13-slim@sha256:...
FROM python:3.13-slim

# LightGBM needs the OpenMP runtime, which the slim image does not include.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# OMP_NUM_THREADS=1: one thread per prediction; uvicorn workers use the cores.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=1 \
    CHURN_MODEL_DIR=/app/models \
    CHURN_MAX_BATCH_SIZE=100 \
    CHURN_LOG_LEVEL=INFO

WORKDIR /app
# Dependencies first: Docker reuses this layer while requirements.txt is unchanged.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY churn_service/ churn_service/
COPY models/ models/

# Never run a network service as root.
RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/live')"]
CMD ["uvicorn", "churn_service.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "2", "--no-access-log"]
