#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

docker compose down -v || true
./scripts/pact-broker-down.sh || true
echo "Pact IT stack stopped"
