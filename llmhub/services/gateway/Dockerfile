# Gateway = LiteLLM Proxy kernel + our MeteringLogger callback + config.
# Build context = llmhub/ :  docker build -f services/gateway/Dockerfile .
FROM ghcr.io/berriai/litellm:main-latest
WORKDIR /app

# custom_auth uses redis (async) for the rate-limit token bucket
RUN pip install --no-cache-dir redis
COPY services/gateway/callbacks /app/callbacks
COPY services/gateway/litellm_config.yaml /app/litellm_config.yaml
ENV PYTHONPATH=/app

# reset the base entrypoint so we invoke litellm explicitly (predictable args)
ENTRYPOINT []
EXPOSE 4000
CMD ["litellm", "--config", "/app/litellm_config.yaml", "--host", "0.0.0.0", "--port", "4000"]
