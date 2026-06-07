#!/usr/bin/env bash
# Build images into minikube's docker, then helm-install the LLM Hub GA-core.
# Reads upstream base_url/api_key from ../../../config.json (repo root).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"     # llmhub/
REPO="$(cd "$ROOT/.." && pwd)"              # repo root (config.json lives here)
CONFIG="${CONFIG:-$REPO/config.json}"
NS="${NS:-llmhub}"
CHART="$ROOT/deploy/helm/llmhub"

command -v minikube >/dev/null || { echo "minikube not found"; exit 1; }
command -v helm >/dev/null || { echo "helm not found"; exit 1; }
command -v jq >/dev/null || { echo "jq not found"; exit 1; }
[ -f "$CONFIG" ] || { echo "config.json not found at $CONFIG"; exit 1; }

BASE_URL="$(jq -r .base_url "$CONFIG")"
API_KEY="$(jq -r .api_key "$CONFIG")"
echo "==> upstream base_url: $BASE_URL"

echo "==> ensuring minikube is running"
minikube status >/dev/null 2>&1 || minikube start

echo "==> building images into minikube's docker daemon"
eval "$(minikube docker-env)"
docker build -t llmhub/billing:dev       -f "$ROOT/services/billing/Dockerfile"        "$ROOT"
docker build -t llmhub/control-plane:dev -f "$ROOT/services/control-plane/Dockerfile"  "$ROOT"
docker build -t llmhub/gateway:dev       -f "$ROOT/services/gateway/Dockerfile"        "$ROOT"

echo "==> helm upgrade --install (namespace: $NS)"
helm upgrade --install llmhub "$CHART" \
  -n "$NS" --create-namespace \
  -f "$CHART/values-minikube.yaml" \
  --set upstream.baseUrl="$BASE_URL" \
  --set upstream.apiKey="$API_KEY" \
  --wait --timeout 12m

echo "==> rollout status"
for d in postgres redis control-plane billing-svc gateway; do
  kubectl -n "$NS" rollout status "deploy/$d" --timeout=300s
done

echo "==> done. Gateway URL:"
minikube service gateway -n "$NS" --url
echo "Run 'make smoke' (or NS=$NS bash $SCRIPT_DIR/smoke-test.sh) to verify end-to-end billing."
