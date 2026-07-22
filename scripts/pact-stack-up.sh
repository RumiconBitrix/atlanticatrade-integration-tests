#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -f .env.pact ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env.pact
  set +a
elif [[ -f .env.pact.example ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env.pact.example
  set +a
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

echo "Starting Pact Broker..."
./scripts/pact-broker-up.sh

echo "Starting IT stack (gateway + services)..."
DOCKER_BUILDKIT=1 docker compose up --build -d --wait

GATEWAY_URL="${GATEWAY_URL:-http://localhost:83}"
for _ in $(seq 1 60); do
  if curl -sf "${GATEWAY_URL}/health" >/dev/null; then
    echo "Gateway ready: ${GATEWAY_URL}"
    echo "Pact Broker: ${PACT_BROKER_BASE_URL:-http://localhost:9292}"
    exit 0
  fi
  sleep 2
done

echo "Gateway did not become ready at ${GATEWAY_URL}" >&2
exit 1
