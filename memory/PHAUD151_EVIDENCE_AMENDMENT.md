# PHAUD151 test-execution variance — originals retained, not a bank/rounding fix

## Discovered after iteration152 (2026-10-26)
Original frozen plan/manifest and failing152 XML/report remain unchanged. Two
assertions failed because the TEST PLAN/SETUP was wrong, not because bank_book
or salary allocation arithmetic was wrong. Do NOT modify those algorithms.

1. Existing `payment_sources.allocate_salary_cost` uses largest remainder, with
   **site_id ascending** as the deterministic tie break. SiteB id starts3c41;
   SiteA startsf676. Therefore10001 paise split equally givesA5000+B5001 paise.
   Our earlier assumption “SiteA always gets the extra paise” was unsupported.
   Independently expected A50.00/B50.01, sum100.01, each of two identical slips.
2. Test helper `_find_or_create_staff_party` read nonexistent `.parties` instead
   of paginated `.data`. Setup ran twice, generated two DIFFERENT party+staff
   identities and paid both correctly. The manifest was overwritten with the
   second staff. These are two completed diagnostic payrolls, not a clean single
   employee story; do not present the original planned bank960/899.99 as achieved.
3. Bank-book actual source breakdown is **payments debit80, transactions2** in
   January; native salary_payments are correctly excluded as mirrors. There is
   no duplicated salary/native booking or stale-cache error to fix.

## Retained exact identities
Company014a960f-19ad-41ef-9348-f27d67d563a1, projectcd5da454-4dc9-44b3-a3ff-79940cbb621b,
bank98f245ba-dcab-4390-af17-812fae8d3875 opening1000.
SiteA f676eb1b-e4fa-4972-9ee6-0632980bdda8; SiteB3c41a3a0-137c-432b-85fe-4516019191bf.

First setup22:29:16:
- party9b32099a-2af9-4986-8665-ba8d95b465bc; staff9fd199aa-717a-408b-a4e5-38f5cc51a837
- slip566fdcdd-64b3-4729-8426-fd5b278b2e26
- Jan40 native64382536-8fc9-4130-bd4f-f6684557327b / mainb7fbb886-34ec-4a91-9562-a684c9f335cf
- Feb60.01 nativefe228854-38d8-4bd2-a9a5-d0012d470fce / maind3933276-8ed5-4916-9ade-967aaa63b6f3

Second setup22:29:56 (current originalmanifest):
- party64bd45eb-7281-4839-bbd8-265448cd6cf4; staff6c40bab3-4756-4662-8fc9-d7992a203367
- slip6d087ca2-00bd-4920-ae74-a2acd340391a
- Jan40 native0aea0dab-98e5-44d7-9364-e55956d65671 / maine436b191-8d15-4cdc-b7e4-5762a506e7e2
- Feb60.01 native734e78bc-99cb-451d-97e6-35a8e26ee2e1 / maina8be107d-7c34-4ea1-b882-dc5d96d905d1

## Independent amended acceptance (NOT read from report output)
- EACH staff: Januarycost100.01, Januarypayment40, Januarydue60.01,
  Februarypayment60.01, Februarycost0, finaldue0.
- BOTH sources combined: Januarycost200.02, SiteA100.00/SiteB100.02;
  bankJan1000-40-40=920; Febopening920-60.01-60.01=799.98.
- Exactly4 native +4main payment identities; bank counts4main only. No other
  transaction allowed on this dedicated bank. Budget cash80January/120.02February.
- All sources/audits remain; no deletion, fake reversal, staff balance reset,
  bank opening edit, or recalculation to hide this variance.
- Completed setup now freezes IDs and refuses reprovisioning. Readonly numerical
  verification is separate from opt-in staff edit/restore and RBAC test changes.

P0 scope remains bounded; this is NOT whole-ERP certification.