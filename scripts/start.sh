#!/bin/sh
set -eu
uv run --no-sync alembic upgrade head
uv run --no-sync python -m scripts.create_admin
if [ "${DEMO_SEED:-false}" = "true" ]; then
    uv run --no-sync python -m scripts.seed
fi
if [ "${AUTO_INGEST:-false}" = "true" ]; then
    uv run --no-sync python -m scripts.ingest
fi
exec uv run --no-sync uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
