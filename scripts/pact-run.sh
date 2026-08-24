#!/usr/bin/env bash
# Full Pact run: stack up → publish all consumers → verify providers → stack down.
#
# Required env (or in .env.pact):
#   PACT_FRONTEND_DIR  — path to atlintic-trade-frontend
#   PACT_AUTH_DIR      — path to atlantictrade-authentication-service
#   PACT_USER_DIR      — path to atlanticatrade-user-service
#   PACT_CONTENT_DIR   — path to atlantictrade-content-service
#   PACT_CALL_CENTER_DIR — path to atlanticatrade-call-center-service
#
# Optional:
#   GATEWAY_URL, PACT_BROKER_BASE_URL, PACT_BRANCH, PACT_CONSUMER_VERSION, ...
#   PACT_KEEP_STACK=1  — do not tear down at the end
#   PACT_SKIP_STACK=1  — skip up/down (stack already running)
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

GATEWAY_URL="${GATEWAY_URL:-http://localhost:83}"
PACT_BROKER_BASE_URL="${PACT_BROKER_BASE_URL:-http://localhost:9292}"
PACT_BROKER_USERNAME="${PACT_BROKER_USERNAME:-pact}"
PACT_BROKER_PASSWORD="${PACT_BROKER_PASSWORD:-pact}"
PACT_BRANCH="${PACT_BRANCH:-tests}"
PACT_CONSUMER_VERSION="${PACT_CONSUMER_VERSION:-$(date +%Y%m%d%H%M%S)}"
PACT_PROVIDER_VERSION="${PACT_PROVIDER_VERSION:-$PACT_CONSUMER_VERSION}"
PACT_CONTENT_DATABASE_URL="${PACT_CONTENT_DATABASE_URL:-postgresql://content:content@localhost:5436/content}"
PACT_CALL_CENTER_DATABASE_URL="${PACT_CALL_CENTER_DATABASE_URL:-postgresql://callcenter:callcenter@localhost:5438/callcenter}"
export GATEWAY_URL PACT_BROKER_BASE_URL PACT_BROKER_USERNAME PACT_BROKER_PASSWORD
export PACT_BRANCH PACT_CONSUMER_VERSION PACT_PROVIDER_VERSION
export PACT_CONTENT_DATABASE_URL PACT_CALL_CENTER_DATABASE_URL

require_dir() {
  local name="$1"
  local path="$2"
  if [[ -z "$path" || ! -d "$path" ]]; then
    echo "ERROR: ${name} is missing or not a directory: '${path}'" >&2
    echo "Set it in .env.pact or export before running." >&2
    echo "See docs/pact.md" >&2
    exit 1
  fi
}

require_dir "PACT_FRONTEND_DIR" "${PACT_FRONTEND_DIR:-}"
require_dir "PACT_AUTH_DIR" "${PACT_AUTH_DIR:-}"
require_dir "PACT_USER_DIR" "${PACT_USER_DIR:-}"
require_dir "PACT_CONTENT_DIR" "${PACT_CONTENT_DIR:-}"
require_dir "PACT_CALL_CENTER_DIR" "${PACT_CALL_CENTER_DIR:-}"

step() {
  echo
  echo "======== $* ========"
}

if [[ "${PACT_SKIP_STACK:-0}" != "1" ]]; then
  step "1/6 Stack up (Broker + IT gateway)"
  ./scripts/pact-stack-up.sh
else
  step "1/6 Stack already up (PACT_SKIP_STACK=1)"
  curl -sf "${GATEWAY_URL}/health" >/dev/null \
    || { echo "ERROR: gateway not reachable at ${GATEWAY_URL}" >&2; exit 1; }
  curl -sf -u "${PACT_BROKER_USERNAME}:${PACT_BROKER_PASSWORD}" \
    "${PACT_BROKER_BASE_URL}/diagnostic/status/heartbeat" >/dev/null \
    || { echo "ERROR: broker not reachable at ${PACT_BROKER_BASE_URL}" >&2; exit 1; }
fi

step "2/6 Frontend consumer → Broker"
(
  cd "$PACT_FRONTEND_DIR"
  if [[ ! -d node_modules ]]; then
    npm ci
  fi
  npm run test:pact
  npm run pact:publish
)

step "3/6 Auth + User message consumers → Broker"
(
  cd "$PACT_AUTH_DIR"
  ./scripts/pact-publish-consumer.sh
)
(
  cd "$PACT_USER_DIR"
  ./scripts/pact-publish-consumer.sh
)

step "4/6 Provider verify ← Broker (live gateway)"
# password-recovery is rate-limited in Redis; flush before auth HTTP verify
if docker ps --format '{{.Names}}' | grep -q 'auth-service-cache'; then
  CACHE_CTR="$(docker ps --format '{{.Names}}' | grep 'auth-service-cache' | head -1)"
  docker exec "$CACHE_CTR" redis-cli FLUSHALL >/dev/null || true
fi
(
  cd "$PACT_AUTH_DIR"
  ./scripts/pact-verify.sh
)
(
  cd "$PACT_USER_DIR"
  ./scripts/pact-verify.sh
)
(
  cd "$PACT_CONTENT_DIR"
  ./scripts/pact-verify.sh
)
(
  cd "$PACT_CALL_CENTER_DIR"
  ./scripts/pact-verify.sh
)

if [[ "${PACT_KEEP_STACK:-0}" == "1" || "${PACT_SKIP_STACK:-0}" == "1" ]]; then
  step "5/6 Keep stack running"
  echo "GATEWAY_URL=${GATEWAY_URL}"
  echo "PACT_BROKER_BASE_URL=${PACT_BROKER_BASE_URL}"
else
  step "6/6 Stack down"
  ./scripts/pact-stack-down.sh
fi

echo
echo "Pact run finished OK"
