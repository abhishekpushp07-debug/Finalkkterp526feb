#!/bin/bash
# After every fix pocket: unit tests + the offline suite must stay 77 / 59 PASS + 22 live only.
# usage: scripts/a11y/green.sh <tag>   → /tmp/green-<tag>.log
cd /app/mobile
T=${1:-run}
{ npx jest 2>&1 | grep -E "^Tests:"; LANES=${LANES:-4} OUT=/tmp/green-$T.json node scripts/offline-checks/run.mjs 2>&1 | grep -E "^(FAIL|PASS [0-9])"; } > /tmp/green-$T.log 2>&1
echo done >> /tmp/green-$T.log
