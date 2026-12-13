#!/bin/bash
# Runs the named legacy test files one at a time; one summary line + the E lines per file.
cd /app/backend
for f in "$@"; do
  start=$(date +%s)
  out=$(timeout 600 python -m pytest "tests/$f.py" -q -p no:cacheprovider -W ignore 2>&1)
  code=$?
  echo "== $f exit=$code $(( $(date +%s) - start ))s :: $(echo "$out" | grep -E '[0-9]+ (passed|failed|error)' | tail -1)"
  echo "$out" | grep -E "^E  |^FAILED|^ERROR" | head -14
done
echo "== DONE"
