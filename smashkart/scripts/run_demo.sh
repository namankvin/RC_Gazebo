#!/bin/sh
set -eu
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$PROJECT_DIR/frontend"
npm run build
cd "$PROJECT_DIR"
export GZ_IP="${GZ_IP:-127.0.0.1}"
export GZ_PARTITION="${GZ_PARTITION:-smashkart}"
printf 'Open http://localhost:8000 — Ctrl+C stops the demo.\n'
exec .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 "$@"
