#!/bin/bash
# Runs the backend and frontend together. Ctrl+C, or either one exiting, stops both.
set -euo pipefail
cd "$(dirname "$0")/.."

pids=()
cleanup() {
	trap - EXIT
	kill "${pids[@]}" 2>/dev/null || true
	wait "${pids[@]}" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 0' INT TERM

(cd backend && exec .venv/bin/uvicorn app.main:app --reload --reload-dir app --port 42001) &
pids+=($!)
(cd frontend && exec node_modules/.bin/vite dev) &
pids+=($!)

while kill -0 "${pids[0]}" 2>/dev/null && kill -0 "${pids[1]}" 2>/dev/null; do
	sleep 1
done
