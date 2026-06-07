# Consolidated billing (metering+pricing+wallet+stats+reconcile).
# Build context = llmhub/ :  docker build -f services/billing/Dockerfile .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# deps first (cached across app/common changes)
COPY services/billing/requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt
COPY services/common /tmp/common
RUN pip install /tmp/common && rm -rf /tmp/common

COPY services/billing/app /app/app
COPY db/seed /app/seed

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
