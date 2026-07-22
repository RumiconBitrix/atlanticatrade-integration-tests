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

docker compose -f docker-compose.pact.yml up -d --wait
echo "Pact Broker: ${PACT_BROKER_BASE_URL:-http://localhost:9292}"
