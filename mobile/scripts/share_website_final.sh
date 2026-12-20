#!/bin/sh
# F-75b (test-side, DEV / preview only): copy the website list for the website agent to read by URL, as the website shares its
# guide ZIP: <preview>/website-final.md and <preview>/website-final.zip (WEBSITE-FINAL.md + CROSS-REPORT.md). The Expo dev
# server serves public/ on the web preview; scripts/release_check.sh moves these aside for its export and fails if they ship.
# usage: sh scripts/share_website_final.sh   (run again after WEBSITE-FINAL.md or CROSS-REPORT.md change)
set -e
cd "$(dirname "$0")/.."
cp /app/memory/product/WEBSITE-FINAL.md public/website-final.md
TMP=$(mktemp -d)
cp /app/memory/product/WEBSITE-FINAL.md CROSS-REPORT.md "$TMP"/
rm -f public/website-final.zip
(cd "$TMP" && zip -q -X /app/mobile/public/website-final.zip WEBSITE-FINAL.md CROSS-REPORT.md)
rm -rf "$TMP"
ls -l public/website-final.md public/website-final.zip
