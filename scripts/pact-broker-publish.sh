#!/usr/bin/env bash
# Publish pact JSON files from a directory to Pact Broker.
# Usage: pact-broker-publish.sh <pacts-dir> <consumer-app-version>
set -euo pipefail

PACTS_DIR="${1:?pacts directory required}"
VERSION="${2:?consumer app version required}"

PACT_BROKER_BASE_URL="${PACT_BROKER_BASE_URL:-http://localhost:9292}"
PACT_BROKER_USERNAME="${PACT_BROKER_USERNAME:-pact}"
PACT_BROKER_PASSWORD="${PACT_BROKER_PASSWORD:-pact}"
PACT_BRANCH="${PACT_BRANCH:-tests}"

if [[ ! -d "$PACTS_DIR" ]]; then
  echo "ERROR: pacts directory not found: $PACTS_DIR" >&2
  exit 1
fi

mapfile -t FILES < <(find "$PACTS_DIR" -type f -name '*.json' | sort)
if [[ ${#FILES[@]} -eq 0 ]]; then
  echo "ERROR: no pact JSON files in $PACTS_DIR" >&2
  exit 1
fi

if ! curl -sf -u "${PACT_BROKER_USERNAME}:${PACT_BROKER_PASSWORD}" \
  "${PACT_BROKER_BASE_URL}/diagnostic/status/heartbeat" >/dev/null; then
  echo "ERROR: Pact Broker not reachable at ${PACT_BROKER_BASE_URL}" >&2
  exit 1
fi

echo "Publishing ${#FILES[@]} pact(s) from ${PACTS_DIR} (version=${VERSION}, branch=${PACT_BRANCH})"

docker run --rm --network host \
  -v "$(cd "$PACTS_DIR" && pwd):/pacts:ro" \
  pactfoundation/pact-cli:latest \
  publish /pacts \
  --consumer-app-version="$VERSION" \
  --branch="$PACT_BRANCH" \
  --broker-base-url="$PACT_BROKER_BASE_URL" \
  --broker-username="$PACT_BROKER_USERNAME" \
  --broker-password="$PACT_BROKER_PASSWORD"
