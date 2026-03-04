#!/usr/bin/env bash
set -euo pipefail
# INTENTION: One-command proof-only test runner (no hallucination).
# Produces artifacts for audit, seed, invariants, and profiling.

MONGO_URI="${MONGO_URI:-mongodb://localhost:27017/test_database}"
ART_DIR="${ART_DIR:-/app/artifacts}"
mkdir -p "$ART_DIR"

echo "== T0: tenant audit =="
mongosh --quiet "$MONGO_URI" --file scripts/tenant_audit_mongo.js 2>&1 | tee "$ART_DIR/tenant_audit.txt"

echo "== T1: deterministic seed (optional) =="
if [ "${RUN_SEED:-0}" = "1" ]; then
  TENANT_KEY="${TENANT_KEY:-company_id}" SEED_SCALE="${SEED_SCALE:-mini}" \
    mongosh --quiet "$MONGO_URI" --file scripts/seed_mongo_deterministic_v2.js 2>&1 | tee "$ART_DIR/seed.txt"
else
  echo "SKIP: RUN_SEED=0" | tee "$ART_DIR/seed.txt"
fi

echo "== T2: invariants (must) =="
TENANT_KEY="${TENANT_KEY:-company_id}" \
  mongosh --quiet "$MONGO_URI" --file scripts/invariants_mongo_v1.js 2>&1 | tee "$ART_DIR/invariants.txt"

echo "== T3: (optional) enable profiler & capture snapshot =="
if [ "${RUN_PROFILER:-0}" = "1" ]; then
  mongosh --quiet "$MONGO_URI" --eval 'db.setProfilingLevel(1,{slowms:50}); print("PASS: profiler ON");' 2>&1 | tee "$ART_DIR/profiler_on.txt"
  mongosh --quiet "$MONGO_URI" --eval 'db.system.profile.find().sort({millis:-1}).limit(20).pretty()' 2>&1 | tee "$ART_DIR/profile_top20.txt"
else
  echo "SKIP: RUN_PROFILER=0" | tee "$ART_DIR/profile_top20.txt"
fi

echo "PASS: test_all completed"
