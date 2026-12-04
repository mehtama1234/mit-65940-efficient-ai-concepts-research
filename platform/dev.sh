#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting RooflineOS Backend on http://127.0.0.1:8000 ..."
# Single-machine demo identity only. Never copy these settings into a networked deployment.
(cd "$ROOT_DIR/backend" && PLATFORM_ENVIRONMENT=local PLATFORM_AUTH_LOCAL_FIXTURE=true uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

echo "Starting RooflineOS Frontend on http://127.0.0.1:5173 ..."
(cd "$ROOT_DIR/frontend" && npm run dev) &
FRONT_PID=$!

cleanup() {
  kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait "$BACK_PID" "$FRONT_PID"
