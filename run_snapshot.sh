#!/usr/bin/env bash
# Daily snapshot: charts -> warehouse -> app details. This is the cron target.
set -e
cd "$(dirname "$0")"
echo "[$(date +'%F %T')] charts..."
node collectors/collect_charts.mjs
echo "[$(date +'%F %T')] loading charts into duckdb..."
./.venv/Scripts/python.exe collectors/load_charts.py
echo "[$(date +'%F %T')] fetching app details..."
./.venv/Scripts/python.exe collectors/collect_details.py --limit=250
echo "[$(date +'%F %T')] done."
