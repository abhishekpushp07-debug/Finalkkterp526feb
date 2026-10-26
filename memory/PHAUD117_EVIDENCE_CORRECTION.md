# Test evidence integrity correction (before further UI writes)

Iteration117 tester incorrectly used base220 rather than proposed base200. With
the preserved template (basic+10% HRA), independent gross is **220+22=242**.
The already-created payroll has gross242, no statutory deductions, and must not
be reduced to make the erroneous planned closing780 pass.

Original plan100+100 salary cash, recovery20 leaves **salary due22**, not0.
Correct CLOSED journey: bank opening1000; bank advance40; recovery20 (no cash);
salary payments100 desktop +100 mobile +22 final; bank refund20.
Bank closing1000-40-100-100-22+20 = **758**, accrued cost242, staffledger0,
advance0, salary0. The final22 is a disclosed additional settlement, not an
application balance fix. Original `frozen_expected_before_writes` must remain
unchanged; record this correction as a new version with original artifact hash.

The tester also ran generic cashadvance10 AND separate native cashadvance10,
but refunded only the latter. All outstanding PHAUD117-B generic source advances
must be completed by linked cashrefunds, preserving original IDs/audits; no deletion
or source rewrite. These net-zero cash cycles never affect the bank758 target.

Test safeguards corrected by main: idempotency mutation test now WRITE_SETUP opt-in;
source capture uses actual `amount`, `salary_slip_id`, date_from/date_to fields;
fault injection uses in-memory actor only (no transient auth user inserts).
Prior runs' temporary T117 user fixtures were cleanup-only fake-company records,
not new usable login credentials; no permanent account/password was created.

Public ledger contract is `/api/ledgers/{party_id}` and `/api/salary-v2/ledger/{staff_id}`.
Wrong route aliases in earlier testing brief were agent mistakes, not missing
user-requested features. Public bank list returns `accounts`; consumers now use it.