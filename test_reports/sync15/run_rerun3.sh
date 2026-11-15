#!/bin/bash
cd /app/tests
export PYTHONPATH=/app/backend/tests:/app/tests:/app/backend
OUT=/app/test_reports/sync15
for s in sync15/cross_sync.py batch5/p2_tie.py batch5/p2_cross_tie.py batch4/site_transfers_tie.py batch3/exports_tie.py batch3/site_cards_tie.py; do
  n=$(echo $s | tr '/' '_' | sed 's/.py$//')
  start=$(date +%s)
  timeout 1500 python3 $s > $OUT/$n.log 2>&1
  echo "$s exit=$? secs=$(( $(date +%s)-start )) $(tail -n 1 $OUT/$n.log | cut -c1-80)" >> $OUT/summary3.txt
done
cd /app && timeout 600 python3 -m pytest -q tests/batch5/test_iter204_site_scope_rbac.py > $OUT/iter204_pytest.log 2>&1
echo "iter204 pytest exit=$? $(tail -n 1 $OUT/iter204_pytest.log)" >> $OUT/summary3.txt
echo DONE >> $OUT/summary3.txt
