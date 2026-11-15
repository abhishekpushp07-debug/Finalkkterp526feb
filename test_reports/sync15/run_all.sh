#!/bin/bash
cd /app/tests
export PYTHONPATH=/app/backend/tests:/app/tests:/app/backend
OUT=/app/test_reports/sync15
for s in batch2/sup_tie.py batch2/cs_ledger_tie.py batch2/cs_source_tie.py batch2/site_tie.py batch2/mat_tie.py batch2/staff_tie.py batch3/site_cards_tie.py batch3/exports_tie.py batch4/site_transfers_tie.py batch5/p2_tie.py batch5/p2_cross_tie.py batch2/sup_rbac.py batch2/site_rbac.py batch2/mat_rbac.py batch2/staff_rbac.py batch3/site_cards_rbac.py; do
  n=$(echo $s | tr '/' '_' | sed 's/.py$//')
  start=$(date +%s)
  timeout 1500 python3 $s > $OUT/$n.log 2>&1
  echo "$s exit=$? secs=$(( $(date +%s)-start ))" >> $OUT/summary.txt
done
cd /app && timeout 1500 python3 -m pytest -q tests/batch1/test_batch1_reports.py tests/batch1/test_staff_lender_readonly.py --junitxml=$OUT/batch1_regression.xml > $OUT/batch1_regression.log 2>&1
echo "batch1 pytest exit=$?" >> $OUT/summary.txt
echo DONE >> $OUT/summary.txt
