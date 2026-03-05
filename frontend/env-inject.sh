#!/bin/bash
# env-inject.sh — Patches stale REACT_APP_BACKEND_URL in CRA build at startup.
# CRA bakes process.env.REACT_APP_* as string literals at build time.
# After a fork, the URL changes but the build is stale.
# This script finds the old URL and sed-replaces it with the current one.
# Idempotent: if URLs already match, nothing changes.

set -e

BUILD_DIR="/app/frontend/build"
ENV_FILE="/app/frontend/.env"

# Read current URL from .env
CURRENT_URL=$(grep '^REACT_APP_BACKEND_URL=' "$ENV_FILE" | cut -d '=' -f2 | tr -d '"' | tr -d "'")

if [ -z "$CURRENT_URL" ]; then
  echo "[env-inject] ERROR: REACT_APP_BACKEND_URL not found in $ENV_FILE"
  exit 1
fi

echo "[env-inject] Current URL: $CURRENT_URL"

# Find any stale preview URLs in build JS files
STALE_URLS=$(grep -roh 'https://[a-z0-9-]*\.preview\.emergentagent\.com' "$BUILD_DIR/static/js/" 2>/dev/null | sort -u | grep -v "^${CURRENT_URL}$" || true)

if [ -z "$STALE_URLS" ]; then
  echo "[env-inject] Build URLs are current. No patching needed."
else
  for OLD_URL in $STALE_URLS; do
    COUNT=$(grep -rl "$OLD_URL" "$BUILD_DIR/" 2>/dev/null | wc -l)
    echo "[env-inject] Replacing stale URL: $OLD_URL -> $CURRENT_URL ($COUNT files)"
    grep -rl "$OLD_URL" "$BUILD_DIR/" 2>/dev/null | while read -r f; do
      sed -i "s|${OLD_URL}|${CURRENT_URL}|g" "$f"
    done
  done
  echo "[env-inject] Patching complete."
fi

# Also write runtime config for future-proofing
cat > "$BUILD_DIR/env-config.js" << EOF
window.__RUNTIME_CONFIG__ = {
  REACT_APP_BACKEND_URL: "${CURRENT_URL}"
};
EOF
echo "[env-inject] Runtime config written to $BUILD_DIR/env-config.js"
