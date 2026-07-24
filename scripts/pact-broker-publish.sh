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

export MSYS_NO_PATHCONV=1
export MSYS2_ARG_CONV_EXCL='*'

if HOST_PACTS="$(cd "$PACTS_DIR" && pwd -W 2>/dev/null)"; then
  HOST_PACTS="${HOST_PACTS//\\//}"
else
  HOST_PACTS="$(cd "$PACTS_DIR" && pwd)"
fi

BROKER_URL="$PACT_BROKER_BASE_URL"
DOCKER_ARGS=(--rm)
if [[ "$(uname -s)" == MINGW* || "$(uname -s)" == MSYS* || "$(uname -s)" == CYGWIN* ]]; then
  BROKER_URL="${BROKER_URL//localhost/host.docker.internal}"
  BROKER_URL="${BROKER_URL//127.0.0.1/host.docker.internal}"
else
  DOCKER_ARGS+=(--network host)
fi

docker run "${DOCKER_ARGS[@]}" \
  -v "${HOST_PACTS}:/pacts:ro" \
  pactfoundation/pact-cli:latest \
  publish /pacts \
  --consumer-app-version="$VERSION" \
  --branch="$PACT_BRANCH" \
  --broker-base-url="$BROKER_URL" \
  --broker-username="$PACT_BROKER_USERNAME" \
  --broker-password="$PACT_BROKER_PASSWORD"
