#!/bin/sh
# Phase 33 (test-side): re-measure after a fix pocket. usage: sh scripts/speed/after.sh <tag>   (runs/<tag>-*.txt)
cd "$(dirname "$0")/../.."
TRIALS=5 node scripts/speed/measure.mjs > scripts/speed/runs/$1-prod-cpu1.txt 2>&1
CPU=4 TRIALS=5 node scripts/speed/measure.mjs > scripts/speed/runs/$1-prod-cpu4.txt 2>&1
timeout 280 node scripts/speed/flows.mjs > scripts/speed/runs/$1-flows-cpu1.txt 2>&1
grep -h SUMMARY scripts/speed/runs/$1-prod-cpu*.txt
