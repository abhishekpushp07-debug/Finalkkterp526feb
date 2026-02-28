# S-KPI2 Rollback

## 1-Step Rollback
Flip all 3 flags to DISABLED in `backend/feature_flags.py`:
- `FF_BILL_DUE_DATE_V1` → DISABLED
- `FF_BILL_RETENTION_AMOUNT_V1` → DISABLED
- `FF_PARTY_SECURITY_DEPOSIT_V1` → DISABLED

## Effect
- Bills: due_date stops being auto-filled, retention_amount stops being persisted
- Parties: security_deposit_amount stops being persisted
- Existing docs with new fields remain (harmless — no code reads them when flags OFF)
- No data loss, no schema break

## Full Code Revert (if needed)
Remove the following from each file:
- `feature_flags.py`: 3 flag entries
- `transactions.py`: `retention_amount` from BillRequest, flag-gated blocks in create/update
- `server.py`: `security_deposit_amount` from PartyRequest, flag-gated blocks in create/update

## Risk: MINIMAL
Flag OFF = identical behavior to pre-S-KPI2 state.
