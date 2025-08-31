#!/usr/bin/env bash
# Pharma‑Tamar Chatbot — Local Dev Runner
# Usage: bash scripts/run_local.sh
set -euo pipefail

PY=${PYTHON:-python3}
PIP=${PIP:-pip3}
PORT=${PORT:-8000}
HOST=${HOST:-127.0.0.1}

# 1) Create venv
if [ ! -d .venv ]; then
  ${PY} -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# 2) Install deps
pip install --upgrade pip
pip install -r requirements.txt

# 3) Ensure directories
mkdir -p data/html data/pdfs

# 4) Optional: crawl site if empty
if [ -z "$(ls -A data/html 2>/dev/null)" ]; then
  echo "[info] Running initial crawl…"
  ${PY} -m app.crawl || true
fi

# 5) Build index (always idempotent)
echo "[info] Ingesting documents…"
${PY} -m app.ingest

# 6) Run API
export HOST PORT
echo "[info] Starting API at http://${HOST}:${PORT} …"
uvicorn app.main:app --host "${HOST}" --port "${PORT}" --reload
