# Deterministic security verification fixtures — 2026-10-26

No authentication account creation, no source rewriting, no balance resets.

## Existing salary records (read-only + denied mutation probes)
- XX0000 company `014a960f-19ad-41ef-9348-f27d67d563a1`.
- PHAUD116 primary salary slip `b8a0619d-3b44-4209-b621-e161c28e44f6`,
  staff `PHAUD116 Staff Primary`, month2027-01, gross1100,
  allocation site `5a8493be-57c7-4e64-9fc6-1ac0ec06c942`.
- PHAUD117 salary slip `add58642-089d-462c-8bab-6a69c8895359`,
  staff `PHAUD117 UI Salary Staff`, month2027-03, same site, gross242.
- GC0001 REAL foreign slip `d5a6b193-a641-4459-a5bb-75b6f5c82f56`,
  company `d584ffa5-3c0f-5558-9f95-eda8944789ae`, staff Pooja Engineer,
  site `14603a2b-a620-4700-a858-2c0bece7c668`.
- JO2026 REAL foreign slip `98f0372b-cbec-42dd-b5f3-3df735d987f4` exists
  as additional reference only. Do not mutate any JO source or grant.

The iteration137 helper incorrectly couples foreign-source lookup to finding two
different XX0000 salary allocation sites. All existing XX0000 slips share one
site. This cannot justify claiming the foreign records are absent.

Acceptance: real foreign lock/unlock404, XX slip outside an assigned DIFFERENT
existing XX site403 and exact source+automatic/legacy audit unchanged. Assign the
actual salary site and assert export contains primary1100 and excludes foreign
Pooja; assign the other XXsite and assert those protected salary rows absent.
This verifies actual per-site separation across requests, not a fabricated
two-site/mixed-allocation business fixture. Mixed allocation branch may be tested
separately in memory (no source writes), clearly not claimed as real mixed payroll.
Always restore RBAC126 role/direct grants and original site assignments in finally.

## Planned closed loan-limit journey (only if no active V2 source exists)
All current V2 test loans are closed. Never reopen or rewrite them. At most ONE
deterministic new QA contract `PHAUD138 Permission Loan Limit` may be created
using existing PHAUD124 bank/site IDs from its frozen manifest. No new party/bank.
- Basis drawdowns, limit100, rate0, start2029-04-01, monthly ACTUAL/365.
- No drawdown/payment/refund. All principal/accrued/cash/prepaid stay0.
- Test real UI create-only vs edit-only action and dialog visibility at both
 1920x800 and390x844. Do not save unintended money or rate changes.
- Close unused limit through native dated close command2029-04-01, reason
  'Permission verification complete; unused limit closed'. Preserve source/history.
- Before/after exact bank position must be unchanged; loan sources have zero
 cash movements. Store IDs in `test_reports/phaud138_permissions_manifest.json`.
- Setup must be opt-in and refuse duplicates; ordinary reruns verify saved state.
 This is a complete zero-drawdown limit lifecycle, NOT random monetary test data.