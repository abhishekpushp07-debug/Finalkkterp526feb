# Phase 1 external-purchase scope correction — 2026-10-26

This is a business-definition amendment, NOT a rewrite of historical evidence.

The approved plan (`plan/plan.md` lines 63, 73) requires same-company movement to
create no external purchase, payable or profit. JO2026 historical transfer
`12265e69-b04d-4817-92e9-944039af45c1` generated legacy bill
`7e9f45d6-bf1c-408e-b09e-d32d4d3480c0`, ₹8,000, October2026. Read-only Mongo
inspection confirms `document_type=site_to_site`, `bill_type=site_transfer_bill`,
and the original transfer_id. No source, audit, amount or date was edited/deleted.

The immutable iteration108 before/after artifacts correctly record the OLD
inclusive totals (after: January222380, October8000, all-time230380). They remain
unchanged. Under the approved Phase1 external-purchase contract, current API
bills/dashboard/KPI totals must be January222380, October0, all-time222380;
the ₹8000 source remains visible by its original ID and in transfer history.
Tests must independently assert the excluded source's identity, amount and type,
not simply change expected totals to match today's response.

Iteration111 mistakenly called the new `/api/bills` October0 result financial
drift. The actual bug was `/api/kpi/pack` still including that internal voucher
while `/api/dashboard/stats` and `/api/bills` excluded it. KPI site/period scoping
also needed the established access boundary before caching and recent activity.

Additional test-integrity issue: iteration111 replaced PhaseC actor sessions
with owner aliases to evade login-rate errors. Restore real actor logins; rate
limits are a test pacing issue, not permission proof with an owner token.