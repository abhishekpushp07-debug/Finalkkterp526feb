#!/usr/bin/env bash
#
# MASTER CI PIPELINE — Site Pe ERP
# =================================
# Runs all gates in order. Fails fast on first violation.
# Usage: bash ci_pipeline_master.sh [changed_files_file]
#
set -euo pipefail

RED='\033[91m'
GRN='\033[92m'
YLW='\033[93m'
RST='\033[0m'

PASS=0; FAIL=0

log_pass() { echo -e "${GRN}\u2705 PASS: $1${RST}"; ((PASS++)); }
log_fail() { echo -e "${RED}\u274c FAIL: $1${RST}"; ((FAIL++)); }
log_info() { echo -e "${YLW}\u27a4 $1${RST}"; }

# ================================================================
log_info "GATE 1: Frozen Module Guard"
# ================================================================
if [ -f "/tmp/changed_files.txt" ]; then
  if python /app/backend/ci_frozen_guard.py $(cat /tmp/changed_files.txt); then
    log_pass "Frozen module guard"
  else
    log_fail "Frozen module guard — HALT. Do not proceed."
    exit 1
  fi
else
  echo "No changed_files.txt found — skipping frozen guard (run git diff first)"
fi

# ================================================================
log_info "GATE 2: Canonical Unit Tests"
# ================================================================
cd /app/backend
if python -m pytest tests/canonical_verification/test_canonical_unit.py -v --tb=short 2>&1; then
  log_pass "Canonical unit tests"
else
  log_fail "Canonical unit tests"
fi

# ================================================================
log_info "GATE 3: Canonical Assertions (collection/source rules)"
# ================================================================
if python -m pytest tests/test_canonical_assertions.py -v --tb=short 2>&1; then
  log_pass "Canonical assertions"
else
  log_fail "Canonical assertions"
fi

# ================================================================
log_info "GATE 4: Feature Flag Integrity"
# ================================================================
if python -m pytest tests/test_canonical_assertions.py::TestFeatureFlags -v 2>&1; then
  log_pass "Feature flag integrity"
else
  log_fail "Feature flag integrity"
fi

# ================================================================
log_info "GATE 5: Report Mapping Coverage (all touched reports must have mapping entry)"
# ================================================================
if python /app/backend/ci_mapping_guard.py 2>&1; then
  log_pass "Report mapping coverage"
else
  log_fail "Report mapping coverage"
fi

# ================================================================
log_info "GATE 6: API vs Canonical Integration Tests (Batch 1-20)"
# ================================================================
if MONGO_URL="mongodb://localhost:27017" DB_NAME="test_database" \
   python -m pytest tests/canonical_verification/ -v --tb=short 2>&1; then
  log_pass "API vs Canonical integration tests"
else
  log_fail "API vs Canonical integration tests"
fi

# ================================================================
echo ""
echo "================================================================"
echo "CI PIPELINE SUMMARY"
echo "================================================================"
echo -e "${GRN}PASS: $PASS${RST}   ${RED}FAIL: $FAIL${RST}"
if [ "$FAIL" -gt 0 ]; then
  echo -e "${RED}PIPELINE FAILED — $FAIL gate(s) failed.${RST}"
  exit 1
else
  echo -e "${GRN}ALL GATES PASSED ✅${RST}"
  exit 0
fi
