#!/bin/sh
cd /app/backend
python -m pytest tests/test_fd_bg_haal_iter290.py tests/test_fd_bg_card_blocks_iter291.py tests/test_step3_4_5_checking_intent.py tests/test_phase2_steps_iter246.py tests/test_phase2_write_gaps_iter249.py tests/test_kharcha_live_api_iter272.py tests/test_budget_as_of_iter287.py tests/test_budget_special_auto_heads_iter288.py -q -W ignore -p no:cacheprovider 2>&1 | tail -40
cd /app
python -m pytest backend/tests/test_universal_report_iter261.py -q -W ignore -p no:cacheprovider 2>&1 | tail -6
echo REGRESS_DONE
