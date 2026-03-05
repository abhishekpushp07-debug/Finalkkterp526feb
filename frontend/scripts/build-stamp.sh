#!/bin/bash
# INTENTION: Generate build-info.json with commit, build time, and API mode.
# Embedded in the build for instant debugging of wrong deploys.
set -e

BUILD_DIR="/app/frontend/build"
COMMIT=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")
BUILD_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
API_MODE="same-origin"

cat > "$BUILD_DIR/build-info.json" << EOF
{
  "commit": "$COMMIT",
  "buildTime": "$BUILD_TIME",
  "apiMode": "$API_MODE",
  "envName": "${ENV_NAME:-preview}"
}
EOF

echo "[build-stamp] Generated build-info.json: commit=$COMMIT time=$BUILD_TIME mode=$API_MODE"
