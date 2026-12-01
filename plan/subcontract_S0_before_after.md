# Subcontract S0: Before / After sheet (2026-12-02)

Tool: `python backend/tests/tools/subcontract_snapshot.py > memory/subcontract_snapshots/<name>.json`
and `--compare a.json b.json`. It only reads. It counts and sums, for ST7301 / WA2606 / JO2026:
- Labour Register entries: all, active, billed
- Register bills and kist bills
- All bills: total and retention
- All payments
- Deals, Work Programme stages, service rates, labour categories, site works

Snapshot before S1: `memory/subcontract_snapshots/before_S1.json`.

## Rule for every pocket
A pocket adds its own new things and touches nothing else.
- **Before**: snapshot.
- **After the code** (before any test data): snapshot again and compare. Only the pocket's own new counts may change.

## What exists today and stays the same
| Area | Lives in | Promise |
|---|---|---|
| Labour Register entries (haazri / kaam, `charge_on`, day kinds, Checking, edit, cancel) | `labour_register.py`, `routers/labour_register.py`, `LabourEntryForm.jsx` | Old entries are never re-priced or moved. New fields only on new Subcontract entries. |
| Deals (site + contractor + parts, Fixed / Haazri / Kaam) | `labour_deals.py`, `DealsTab` | Not touched until S8. An entry is a Deal part's or a Subcontract work's, never both. |
| Register bill (entries → one bill) | `register_billing.py` | Same lines, same lock, same claim / release. |
| Kist bill (Fixed part installment) | `labour_kist.py` | Unchanged. |
| Bill totals (`grand_total` read in 300+ places) | `transaction_validation.py` (subtotal − discount + charges + GST) | The formula never changes. Katauti uses `discount_amount`, retention uses `retention_amount`. |
| Bill retention (`retention_amount`, `bill_retention_events`, release is not cash) | `routers/bill_settlements.py`, `bill_settlement_events.py` | Reused in S6, never copied. |
| Work Programme stages (`wp_stage`, system "Unstaged") | `routers/work_programme.py` | S2 creates stages only through Work Programme's own rules. S2 never renames or deletes a stage. |
| Backup / company reset | `backup_service.py`, `routers/company_reset.py` | Take every collection by themselves. New collections only get a module label. |
| History (global audit + legacy audit) | `JournalDatabase`, `create_audit_log` | Every new write goes through the same path, so it shows up in History. |

## Readers to recheck when S4 / S5 start
- `labour_register` collection: `backup_service.py`, `checking_types.py`, `labour_deals.py`, `labour_kist.py`, `labour_register.py`, `labour_reports.py`, `register_billing.py`.
- `charge_on`: `labour_register.py` (7), `register_billing.py` (`bill_lines`), `checking_types.py`, `routers/labour_register.py`.
- Frontend: `LabourEntryForm.jsx`, `RegisterBillDialog.jsx`, `RegisterRefsCard.jsx`, `HaazriAlert.jsx`, `lrKit.jsx`, `CheckingPage.js`, `BillDetailPage.js`, `useDirectBill.js`, `DirectBillSwitch.jsx`.
