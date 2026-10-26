# PHAUD122 test integrity — 2026-10-26

The first tester used `select_option(index=1)` for the desktop refund bank,
not the story's specified bank ID. Therefore ₹61.50 was posted to another
existing XX0000 company bank. This was valid application behavior for the
submitted request, but **not** the planned same-bank story.

- Original source/manifests remain preserved. No silent bank-ID/source edits,
  reopening a closed loan, expectation replacement or data deletion.
- Planned bank closing: ₹9961.50; actual story bank: ₹9900.00; other company
  bank received ₹61.50. Company combined bank delta is therefore -₹38.50.
- Earned cost ₹38.50 and loan principal/unpaid/prepaid balances zero are distinct
  from per-bank reconciliation. Do not claim the planned same-bank result passed.
- Tester used an invalid desktop height1080 instead of mandated800; old desktop
  screenshots are diagnostic only, not accepted viewport verification.
- Mobile close failed and tester closed via API fallback. API closure is NOT UI
  closure proof. Sidebar close probe also tried a translated-offscreen (closed)
  button. No product decision needed: by-party endpoint is a repayment picker,
  active-only intentionally; historical closed loans are accessible in All/Closed.
- Required next proof: labelled PHAUD123 UI closed loop on existing story bank,
  explicit bank ID selections, exact1920x800 and390x844, no API fallback for
  refund/close. Preserve9900 baseline; rate0 limit100 draw100/prepay10,
  repay100/refund10/close => same9900 baseline and zero additional cost.

## Root cause/fix independently accepted in iteration123
Global index.css `.overflow-y-auto` transform overrode dialog's translation.
Erroneous selector chain also applied hidden-select 1px sizing to overflow-auto
and scroll containers. Removed broad GPU transforms/incorrect selector chain;
dialog width bounded to viewport minus32px; closed mobile sidebar visibility
now hidden rather than merely translated, so hidden controls leave focus order.

Iteration123 all-UI PHAUD123 roundtrip completed at required exact viewports:
draw100 Mar01/prepay10 Mar02/repay100 Mar03/refund10 and close Mar04, rate0;
explicit target bank unchanged9900, all source balances0, no API fallback.
This proves the mobile fix, not a retroactive correction of the original wrong-
bank test submission. Original sources remain unchanged and auditable.