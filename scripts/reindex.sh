#!/usr/bin/env bash
# Pharma‑Tamar Chatbot — Reindex helper
# Usage:
#   bash scripts/reindex.sh               # ingest (no crawl if html exists)
#   bash scripts/reindex.sh --recrawl     # force crawl then ingest
#   bash scripts/reindex.sh --no-crawl    # ingest only
#   bash scripts/reindex.sh --clean       # wipe chroma index then ingest

set -euo pipefail
PY=${PYTHON:-python3}

MODE="auto"
for arg in "$@"; do
  case "$arg" in
    --recrawl) MODE="recrawl" ;;
    --no-crawl) MODE="ingest" ;;
    --clean) MODE="clean" ;;
  esac
done

mkdir -p data/html data/pdfs

if [ "$MODE" = "clean" ]; then
  echo "[info] Cleaning vector index at ./data/chroma …"
  rm -rf data/chroma || true
  MODE="ingest"
fi

if [ "$MODE" = "recrawl" ]; then
  echo "[info] Crawling site …"
  ${PY} -m app.crawl || true
fi

if [ "$MODE" = "auto" ]; then
  if [ -z "$(ls -A data/html 2>/dev/null)" ]; then
    echo "[info] No HTML found — running initial crawl …"
    ${PY} -m app.crawl || true
  else
    echo "[info] Using existing HTML corpus (data/html)."
  fi
fi

echo "[info] Ingesting to Chroma …"
${PY} -m app.ingest

echo "[done] Reindex complete."
