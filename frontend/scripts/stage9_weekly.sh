#!/usr/bin/env bash
set -euo pipefail
# INTENTION: Weekly Stage-9 hygiene — safe, deterministic, low-noise

echo "== 9A: Frozen lockfile install =="
yarn install --frozen-lockfile --non-interactive

echo "== 9C: Security audit (high only, report) =="
yarn audit --groups dependencies --level high || true

echo "== 9B: yarn.lock dedupe (safe) =="
npx yarn-deduplicate yarn.lock
yarn install --frozen-lockfile --non-interactive

echo "PASS: Stage-9 hygiene complete ✅"
