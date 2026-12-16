#!/bin/sh
# Phase 8 pocket 1 (test-side, not shipped): build the release JS bundle and check that it uses the Live server only (D-11).
set -e
cd "$(dirname "$0")/.."
OUT=/tmp/dharm-release-check
npx expo export --platform android --no-bytecode --output-dir "$OUT" >/dev/null
JS=$(ls "$OUT"/_expo/static/js/android/*.js | head -1)
PREVIEW_HOST=$(sed -n 's#^EXPO_PUBLIC_API_BASE=https\?://\([^/]*\).*#\1#p' .env)
# The Live server comes from src/brand.ts (Phase 26 pocket 1); the pipeline path is joined to it.
grep -q "https://sitepe.app" "$JS" && grep -q "/api/owner-app/v1" "$JS" && echo "OK   Live base present"
if [ -n "$PREVIEW_HOST" ] && grep -q "$PREVIEW_HOST" "$JS"; then echo "FAIL preview host $PREVIEW_HOST is in the release bundle"; exit 1; fi
echo "OK   preview host absent"
du -sh "$JS" "$OUT/assets"
