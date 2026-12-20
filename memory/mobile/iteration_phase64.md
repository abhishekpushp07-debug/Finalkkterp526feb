# Iteration Phase 64: report audit and "Entry coming soon" (zero writes)

## App changes (small)
- `src/PlusSheet.tsx`: `<EntryRows/>` is replaced by `<EntrySoon/>`. That is one muted, non-tappable row "Entry — coming soon" (`plus-entry-soon`). The masters rows are unchanged.
- `src/create/Soon.tsx` (new): `EntrySoon` and `SoonScreen`.
- `app/(shell)/create/[type].tsx` now only renders `SoonScreen` ("Entry coming soon", `create-soon`) and makes no `/create` call.
- The Phase 63 form screen moved with `git mv` to `src/create/FormScreen.tsx`. It and the other `src/create/*` files (EntryRows, useCreate, CreateField, Lines, Result, Leave, model) are kept but unreachable.
- `src/ui/Sheet.tsx`: the panel gets `flexShrink: 1`. The rising sheet with `lift` gets `maxHeight: height*0.8 - lift`, so it stays inside 80 % and scrolls. This fixed `settings-dark-theme-persists`, whose scrim tap at y=80 had hit the sheet.

## Test-side
- `scripts/verify/audit64.py` + `audit64.js`: live audit, sharded (`SHARD=k/N`), resumable, with `FILL=` for reports that need a choice first. Output goes to `/tmp/p64/audit-*.jsonl` and `reports-check/audit64/{light,dark}`.
- `scripts/p64/audit_md.py` writes `CARDS-AUDIT.md` and the "needs open target" section of `/app/memory/product/WEBSITE-FINAL.md`.
- `scripts/p64/mock.py` + `mock.css` + `before_snap.py`: the before/after anatomy mocks. Output goes to `reports-check/audit64/mocks/`.
- `scripts/verify/check64.py`: JRN-940, JRN-941 and Q-941.
- `scripts/offline-checks/run.mjs`: 2 F-62-3 tester checks that need FU1750 or WA2606 live are now marked live-only.

## Left / pending
- 8 reports need a choice first (staff-ledger, work-programme, quick.people.transactions, ledger, wallet-ledger, bank-book, site-cost, view subcontract.cards). Their cards still need a live audit with `FILL=`. The preview was asleep (404).
- End-state check of phones `[]` and pins `[]` is pending: the preview was asleep. This phase linked no phone (website sign-in only) and changed no pins.
