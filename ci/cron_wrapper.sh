#!/bin/bash
# ────────────────────────────────────────────────────────
# Site Pe ERP — Nightly CI Cron Wrapper
# Schedule: 02:00 IST daily (crontab: 30 20 * * *)
# Usage: bash ci/cron_wrapper.sh
# ────────────────────────────────────────────────────────

set -euo pipefail

LOG_DIR="/app/ci/logs"
ARCHIVE_DIR="/app/ci/logs/archive"
MAX_LOGS=30  # Keep last 30 days of logs

mkdir -p "$LOG_DIR" "$ARCHIVE_DIR"

DATE=$(date +%Y-%m-%d_%H%M)
LOG_FILE="$LOG_DIR/nightly_${DATE}.log"

echo "[$DATE] Nightly CI starting..." | tee "$LOG_FILE"

# Run the nightly pipeline
cd /app
python ci/nightly.py >> "$LOG_FILE" 2>&1
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "[$DATE] NIGHTLY CI: PASS" | tee -a "$LOG_FILE"
else
    echo "[$DATE] NIGHTLY CI: FAIL (exit=$EXIT_CODE)" | tee -a "$LOG_FILE"
fi

# Copy latest report to a fixed "latest" symlink
cp /app/ci/nightly_test_report.md "$LOG_DIR/latest_report.md" 2>/dev/null || true
cp /app/ci/nightly_results.json "$LOG_DIR/latest_results.json" 2>/dev/null || true

# ── Log Rotation ────────────────────────────────────────
# Archive logs older than 7 days
find "$LOG_DIR" -maxdepth 1 -name "nightly_*.log" -mtime +7 -exec gzip {} \; -exec mv {}.gz "$ARCHIVE_DIR/" \; 2>/dev/null || true

# Delete archives older than MAX_LOGS days
find "$ARCHIVE_DIR" -name "*.gz" -mtime +$MAX_LOGS -delete 2>/dev/null || true

echo "[$DATE] Cleanup done. Logs in $LOG_DIR" | tee -a "$LOG_FILE"
exit $EXIT_CODE
