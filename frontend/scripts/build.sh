#!/usr/bin/env bash
set -euo pipefail

# INTENTION: deterministic build — works for both preview and production
echo "[build] Starting build..."

yarn install --frozen-lockfile --non-interactive

# INTENTION: smaller prod build; keep sourcemaps optional
export GENERATE_SOURCEMAP=${GENERATE_SOURCEMAP:-false}
export CI=${CI:-true}
yarn build

test -f build/index.html && echo "PASS: build/index.html exists"

# INTENTION: delete deps ONLY in production (safe on preview)
if [ "${DEPLOYMENT_ENV:-preview}" = "production" ]; then
  rm -rf node_modules
  yarn cache clean || true
  echo "PASS: production footprint minimized (node_modules removed)"
else
  echo "SKIP: preview mode (node_modules kept)"
fi

echo "[build] Done."
