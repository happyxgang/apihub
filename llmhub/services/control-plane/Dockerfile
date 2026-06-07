# control-plane (identity/keys/tenancy/catalog/quota-config/audit).
# Build context = llmhub/ :  docker build -f services/control-plane/Dockerfile .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY services/control-plane/requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt
COPY services/common /tmp/common
RUN pip install /tmp/common && rm -rf /tmp/common

COPY services/control-plane/app /app/app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
