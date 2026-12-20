# CARDS-AUDIT — Phase 64 (read-only, ST7301 Owner, 390×844, light + dark)

Live catalogue: 105 main reports · 42 दिखाओ views · 25 main reports with a first drill level (their first card with an `open`). Audited screens: main 105 · views 42 · first levels 25 · light+dark pictures for 172 of 172 rows (`reports-check/audit64/{light,dark}/<shot>.jpg`).

## Rule
```
Clutter score (per screen, higher = more cluttered), from what the app draws above the fold (390x844, light,
the bottom ~96 px under the tab bar not counted):
  A = cards above the fold · L = mean text lines per card · F = mean figures (text pieces with a digit) per card ·
  C = distinct colours above the fold (text colours + card backgrounds)
  score = A + 3·max(0, L − 3) + 2·max(0, F − 1) + max(0, C − 4)
The proposed anatomy (label + one hero figure + at most one secondary line, 1 figure, ≤ 4 colours) scores just A.
```

## What the numbers say

- tiles above the fold: 1004; mean 2.2 text lines and 1.0 figures each; 34 have more than 3 lines.
- rows above the fold: 153; mean 4.2 text lines and 6.0 figures each; 82 have more than 3 lines.
- headlines above the fold: 5; mean 2.8 text lines and 1.6 figures each; 0 have more than 3 lines.
- facts above the fold: 1; mean 3.0 text lines and 1.0 figures each; 0 have more than 3 lines.
- Distinct colours above the fold: mean 8.2, up to 11.
- Rows: every column after title + amount is drawn as its own `label: value` piece under the row (Rows.tsx `rest`), which is where the 4+ lines and ~6 figures per row come from.
- Tiles: a tile that opens looks the same as one that does not (Tiles.tsx: no chevron, only a press glow). With ~90 % of tiles having no website `open`, the owner's "cards click nahi ho rahe" is mostly the website (no target) plus no visible sign on the few that do.

## Headline numbers

- cards (tiles, headlines, facts) in the audited website answers: 2363; with a website `open`: 227; without: 2136.
- table rows in the audited website answers: 18201; with a website `open`: 1718; without: 16483.
- Rows whose `_open` is only a website page path (no phone target): 0.
- Main reports with no card or row that opens anything: 80 of 105.
- Screens with at least one card without `open`: 148 of 172.

Worst 10 by clutter (main reports + views):

| # | report | score | A | L mean / max | F | C |
|---|---|---|---|---|---|---|
| 1 | `quick.people.staff-advance` Staff Salary & Advance | **66.5** | 2 | 12.5 / 13 | 19.0 | 3 |
| 2 | `full.projects.site-performance` Site Performance | **33.0** | 4 | 6.5 / 11 | 9.8 | 5 |
| 3 | `quick.sites.material-summary` Site Material Summary | **25.8** | 9 | 4.3 / 23 | 3.9 | 11 |
| 4 | `subcontract.report` Subcontract Report | **20.1** | 8 | 4.4 / 6 | 2.0 | 10 |
| 5 | `register.salary` Salary Register | **20.0** | 14 | 2.0 / 2 | 1.0 | 10 |
| 6 | `market-rates` Rate Intelligence | **20.0** | 5 | 4.0 / 4 | 7.0 | 3 |
| 7 | `register.other-income` Other Income Register | **19.0** | 10 | 2.4 / 4 | 2.0 | 11 |
| 8 | `register.site-transfers` Site Transfer Register | **18.4** | 10 | 2.4 / 4 | 1.7 | 11 |
| 9 | `quick.people.party-summary` Party Summary | **18.2** | 12 | 2.7 / 3 | 1.1 | 10 |
| 10 | `quick.suppliers.item-spend` Supplier Item Spend | **18.2** | 6 | 3.8 / 7 | 4.3 | 7 |

## Every screen

A = cards above fold · L = text lines per card (mean / max) · F = figures per card · C = colours above fold · open = cards with / without a website `open`

| kind | report | from | block types | A | L | F | C | clutter | open | shot |
|---|---|---|---|---|---|---|---|---|---|---|
| main | `p2.deal-summary` |  | note×2, tiles×1, table×1 | 8 | 3.0 / 6 | 3.0 | 9 | **17.0** | 0 / 86 | main__p2.deal-summary |
| main | `p2.party-statement` |  | note×3 | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | main__p2.party-statement |
| main | `real-stock-status` |  | tiles×1, table×3 | 7 | 2.7 / 3 | 3.1 | 6 | **13.3** | 0 / 304 | main__real-stock-status |
| main | `tax-summary` |  | tiles×1, table×3, note×1 | 12 | 2.5 / 3 | 1.0 | 10 | **18.0** | 0 / 268 | main__tax-summary |
| main | `register.challans` |  | tiles×2, table×1 | 9 | 2.0 / 2 | 1.0 | 9 | **14.0** | 100 / 11 | main__register.challans |
| drill-entry | `entry` | register.challans | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.challans |
| main | `register.site-transfers` |  | tiles×1, table×2 | 10 | 2.4 / 4 | 1.7 | 11 | **18.4** | 60 / 69 | main__register.site-transfers |
| drill-entry | `entry` | register.site-transfers | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.site-transfers |
| main | `register.kiraya` |  | tiles×1, table×1 | 7 | 3.4 / 6 | 3.3 | 8 | **16.9** | 63 / 5 | main__register.kiraya |
| drill-entry | `entry` | register.kiraya | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.kiraya |
| main | `register.roznamcha` |  | tiles×1, table×1 | 7 | 3.0 / 4 | 3.9 | 5 | **13.7** | 0 / 68 | main__register.roznamcha |
| main | `expense.summary` |  | note×2, tiles×1, table×3 | 8 | 2.1 / 3 | 1.1 | 10 | **14.2** | 0 / 129 | main__expense.summary |
| main | `inventory.rate-history` |  | note×2, tiles×1, table×3 | 6 | 2.7 / 6 | 2.3 | 8 | **12.7** | 0 / 227 | main__inventory.rate-history |
| main | `transfer.delayed-receipts` |  | note×2, tiles×1, table×5 | 9 | 2.3 / 3 | 1.0 | 10 | **15.0** | 0 / 10 | main__transfer.delayed-receipts |
| main | `roznamcha.wallet-balances` |  | note×2, tiles×1, table×3 | 6 | 3.5 / 6 | 3.0 | 7 | **14.5** | 0 / 201 | main__roznamcha.wallet-balances |
| main | `full.financial.receipts-analysis` |  | note×2, tiles×1, table×2 | 12 | 2.2 / 3 | 1.0 | 10 | **18.0** | 0 / 160 | main__full.financial.receipts-analysis |
| main | `full.projects.cost-analysis` |  | note×1, tiles×1, table×4, bullets×1 | 9 | 1.8 / 2 | 1.1 | 9 | **14.2** | 0 / 23 | main__full.projects.cost-analysis |
| main | `full.parties.supplier-analysis` |  | note×2, tiles×2, table×4 | 12 | 2.3 / 3 | 1.0 | 10 | **18.0** | 0 / 384 | main__full.parties.supplier-analysis |
| main | `full.parties.rate-comparison` |  | note×2, tiles×1, table×3 | 7 | 2.9 / 7 | 1.6 | 9 | **13.1** | 0 / 306 | main__full.parties.rate-comparison |
| main | `salary.site-cost-summary` |  | note×2, tiles×1, table×1 | 8 | 2.9 / 6 | 3.5 | 9 | **18.0** | 0 / 8 | main__salary.site-cost-summary |
| main | `quick.suppliers.due-summary` |  | note×2, tiles×2, table×4 | 9 | 2.3 / 3 | 0.2 | 10 | **15.0** | 0 / 384 | main__quick.suppliers.due-summary |
| main | `quick.sites.cost-split` |  | note×2, tiles×1, table×3 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 123 | main__quick.sites.cost-split |
| main | `quick.people.party-summary` |  | note×2, tiles×1, table×4 | 12 | 2.7 / 3 | 1.1 | 10 | **18.2** | 0 / 229 | main__quick.people.party-summary |
| main | `quick.company.gross-profit` |  | note×2, tiles×1, table×2 | 5 | 2.0 / 2 | 1.0 | 7 | **8.0** | 0 / 21 | main__quick.company.gross-profit |
| main | `quick.company.detailed-analysis` |  | note×2, tiles×1, table×3 | 10 | 2.1 / 3 | 1.0 | 10 | **16.0** | 0 / 101 | main__quick.company.detailed-analysis |
| main | `owner-alerts` |  | tiles×1, table×1, note×1 | 5 | 4.0 / 5 | 3.4 | 5 | **13.8** | 10 / 2 | main__owner-alerts |
| drill-entry | `entry` | owner-alerts | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__owner-alerts |
| main | `staff-ledger` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| view | `subcontract.cards` | subcontract.report | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| view | `expense.by-site` | expense.summary | note×2, tiles×1, table×3 | 6 | 2.2 / 3 | 1.2 | 8 | **10.3** | 0 / 129 | view__expense.by-site |
| view | `expense.top-expenses` | expense.summary | note×2, tiles×1, table×2 | 5 | 2.4 / 3 | 1.0 | 7 | **8.0** | 0 / 44 | view__expense.top-expenses |
| view | `full.inventory.movement-summary` | inventory.movement | note×2, tiles×2, table×4 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 232 | view__full.inventory.movement-summary |
| view | `fdbg.fd-bg-linked` | fdbg.fd-summary | note×2, tiles×1, table×1 | 7 | 2.1 / 3 | 1.0 | 9 | **12.0** | 0 / 78 | view__fdbg.fd-bg-linked |
| view | `roznamcha.pending-expenses` | roznamcha.site-expenses | note×2, tiles×1, table×2 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 84 | view__roznamcha.pending-expenses |
| view | `quick.payments.due-vs-paid` | full.financial.payments-analysis | note×2, tiles×2, table×4 | 9 | 2.3 / 3 | 0.2 | 10 | **15.0** | 0 / 384 | view__quick.payments.due-vs-paid |
| view | `full.operations.document-aging` | full.operations.approval-workflow | note×2, tiles×1, table×4 | 6 | 2.0 / 2 | 1.3 | 8 | **10.7** | 0 / 164 | view__full.operations.document-aging |
| view | `salary.ctc-period-wise` | salary.ctc-site-wise | note×2, tiles×1, table×2 | 7 | 2.3 / 4 | 1.9 | 9 | **13.7** | 0 / 206 | view__salary.ctc-period-wise |
| view | `outstanding.receivables` | outstanding.payables | tiles×2, table×3, note×1 | 10 | 2.1 / 3 | 1.0 | 10 | **16.0** | 0 / 100 | view__outstanding.receivables |
| main | `p2.pending` |  | note×2, tiles×2, table×1 | 9 | 2.2 / 3 | 1.0 | 7 | **12.0** | 0 / 59 | main__p2.pending |
| main | `pc.register` |  | tiles×1, note×1 | 4 | 2.0 / 2 | 1.0 | 5 | **5.0** | 0 / 4 | main__pc.register |
| main | `work-programme` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| main | `checking` |  | headline×1, tiles×1, table×2, note×1 | 7 | 2.1 / 3 | 1.3 | 7 | **10.6** | 33 / 51 | main__checking |
| drill | `checking` | checking | headline×1, tiles×1, table×2, note×1 | 7 | 2.1 / 3 | 1.3 | 7 | **10.6** | 33 / 51 | drill__checking |
| main | `register.govt-receipts` |  | tiles×1, table×2 | 12 | 2.2 / 3 | 1.0 | 10 | **18.0** | 144 / 16 | main__register.govt-receipts |
| drill-entry | `entry` | register.govt-receipts | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.govt-receipts |
| main | `register.salary` |  | tiles×2, table×2 | 14 | 2.0 / 2 | 1.0 | 10 | **20.0** | 200 / 20 | main__register.salary |
| drill-entry | `entry` | register.salary | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.salary |
| main | `register.trip` |  | tiles×1, table×1 | 7 | 3.4 / 6 | 3.1 | 8 | **16.6** | 100 / 5 | main__register.trip |
| drill-entry | `entry` | register.trip | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.trip |
| main | `register.p2-deals` |  | tiles×1, table×1 | 9 | 2.6 / 3 | 2.7 | 7 | **15.3** | 0 / 84 | main__register.p2-deals |
| main | `inventory.movement` |  | note×2, tiles×1, table×3 | 7 | 2.0 / 2 | 1.0 | 9 | **12.0** | 0 / 307 | main__inventory.movement |
| main | `inventory.consumption` |  | note×2, tiles×1, table×3 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 130 | main__inventory.consumption |
| main | `fdbg.fd-summary` |  | note×2, tiles×1, table×2 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 137 | main__fdbg.fd-summary |
| main | `roznamcha.site-expenses` |  | note×2, tiles×1, table×2 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 83 | main__roznamcha.site-expenses |
| main | `full.financial.profitability` |  | note×2, tiles×1, table×3 | 6 | 2.2 / 3 | 1.0 | 8 | **10.0** | 0 / 32 | main__full.financial.profitability |
| main | `full.projects.progress-tracking` |  | note×2, tiles×1, table×3 | 7 | 2.0 / 2 | 1.0 | 9 | **12.0** | 0 / 7 | main__full.projects.progress-tracking |
| main | `full.parties.subcontractor-analysis` |  | note×2, tiles×2, table×3 | 12 | 2.3 / 3 | 1.0 | 10 | **18.0** | 0 / 133 | main__full.parties.subcontractor-analysis |
| main | `full.operations.checking-status` |  | note×2, tiles×1, table×5 | 6 | 2.0 / 2 | 1.2 | 7 | **9.3** | 0 / 177 | main__full.operations.checking-status |
| main | `salary.staff-ledger-summary` |  | note×2, tiles×1, table×3 | 9 | 2.4 / 5 | 1.8 | 11 | **17.6** | 0 / 232 | main__salary.staff-ledger-summary |
| main | `quick.suppliers.item-spend` |  | note×2, tiles×1, table×4 | 6 | 3.8 / 7 | 4.3 | 7 | **18.2** | 0 / 404 | main__quick.suppliers.item-spend |
| main | `quick.sites.material-summary` |  | note×2, tiles×1, table×3 | 9 | 4.3 / 23 | 3.9 | 11 | **25.8** | 0 / 208 | main__quick.sites.material-summary |
| main | `quick.people.transactions` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| main | `quick.company.net-profit` |  | note×2, tiles×1, table×3 | 6 | 2.2 / 3 | 1.0 | 8 | **10.0** | 0 / 39 | main__quick.company.net-profit |
| main | `wp.S2-upcoming-need` |  | note×2, tiles×1, table×1 | 3 | 2.0 / 2 | 1.7 | 5 | **5.3** | 0 / 3 | main__wp.S2-upcoming-need |
| main | `audit-trail` |  | tiles×1, table×1 | 6 | 2.8 / 3 | 1.8 | 4 | **7.7** | 0 / 101 | main__audit-trail |
| view | `register.loans` | loan-interest | note×2, tiles×1, table×5 | 10 | 2.2 / 3 | 1.0 | 10 | **16.0** | 0 / 203 | view__register.loans |
| view | `quick.people.labour-subcontract` | subcontract.report | note×2, tiles×2, table×4 | 9 | 2.3 / 3 | 0.2 | 10 | **15.0** | 0 / 346 | view__quick.people.labour-subcontract |
| view | `expense.by-category` | expense.summary | note×2, tiles×1, table×3 | 6 | 2.2 / 3 | 1.2 | 8 | **10.3** | 0 / 222 | view__expense.by-category |
| view | `expense.by-party` | expense.summary | note×2, tiles×1, table×3 | 6 | 2.2 / 3 | 1.2 | 8 | **10.3** | 0 / 224 | view__expense.by-party |
| view | `full.inventory.consumption-analysis` | inventory.consumption | note×2, tiles×1, table×4 | 6 | 2.0 / 2 | 1.5 | 8 | **11.0** | 0 / 11 | view__full.inventory.consumption-analysis |
| view | `fdbg.bg-charges` | fdbg.bg-summary | note×2, tiles×1, table×2 | 8 | 2.2 / 3 | 2.0 | 9 | **15.0** | 0 / 116 | view__fdbg.bg-charges |
| view | `quick.payments.summary` | full.financial.payments-analysis | note×2, tiles×1, table×4 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 127 | view__quick.payments.summary |
| view | `quick.payments.recent` | full.financial.payments-analysis | note×2, tiles×1, table×1 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 60 | view__quick.payments.recent |
| view | `full.operations.exception-report` | full.operations.approval-workflow | note×2, tiles×1, table×4 | 6 | 2.2 / 3 | 1.2 | 7 | **9.3** | 0 / 167 | view__full.operations.exception-report |
| view | `quick.suppliers.unchecked` | quick.suppliers.due-summary | note×2, tiles×1, table×4 | 10 | 2.0 / 2 | 1.1 | 7 | **13.2** | 0 / 220 | view__quick.suppliers.unchecked |
| view | `full.operations.kpi-dashboard` | owner-alerts | note×2, tiles×1, table×2 | 6 | 2.0 / 2 | 1.0 | 8 | **10.0** | 0 / 29 | view__full.operations.kpi-dashboard |
| main | `ledger` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| main | `p2.receipts` |  | note×2, tiles×1, table×1 | 8 | 3.1 / 7 | 2.6 | 9 | **16.6** | 0 / 106 | main__p2.receipts |
| main | `pc.site-wise` |  | tiles×1, note×1 | 4 | 2.0 / 2 | 1.0 | 5 | **5.0** | 0 / 4 | main__pc.site-wise |
| main | `tds-register` |  | tiles×2, table×1, bullets×1 | 9 | 3.2 / 5 | 1.4 | 8 | **14.6** | 5 / 105 | main__tds-register |
| drill | `tds-register` | tds-register | tiles×2, table×1, bullets×1 | 9 | 3.2 / 5 | 1.4 | 8 | **14.6** | 5 / 105 | drill__tds-register |
| main | `register.bills` |  | tiles×2, table×1 | 11 | 2.0 / 2 | 1.0 | 10 | **17.0** | 100 / 14 | main__register.bills |
| drill-entry | `entry` | register.bills | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.bills |
| main | `register.other-income` |  | tiles×1, table×5 | 10 | 2.4 / 4 | 2.0 | 11 | **19.0** | 60 / 24 | main__register.other-income |
| drill-entry | `entry` | register.other-income | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.other-income |
| main | `register.labour` |  | tiles×1, table×1 | 6 | 3.7 / 6 | 3.2 | 7 | **15.3** | 100 / 4 | main__register.labour |
| drill-entry | `entry` | register.labour | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.labour |
| main | `stock-ledger` |  | tiles×1, table×2 | 8 | 2.4 / 3 | 2.9 | 7 | **14.8** | 100 / 105 | main__stock-ledger |
| drill | `stock-ledger` | stock-ledger | tiles×1, table×2 | 7 | 2.4 / 4 | 2.7 | 7 | **13.4** | 1 / 8 | drill__stock-ledger |
| main | `register.fd-bg` |  | note×2, tiles×1, table×4 | 12 | 2.0 / 2 | 1.0 | 10 | **18.0** | 0 / 249 | main__register.fd-bg |
| main | `inventory.low-stock` |  | note×2, tiles×1, table×3 | 9 | 2.4 / 6 | 2.0 | 11 | **18.0** | 0 / 210 | main__inventory.low-stock |
| main | `inventory.dead-stock` |  | note×2, tiles×1, table×3 | 7 | 2.0 / 2 | 1.0 | 9 | **12.0** | 0 / 208 | main__inventory.dead-stock |
| main | `fdbg.fd-maturity` |  | note×2, tiles×1, table×2 | 11 | 2.0 / 2 | 1.0 | 10 | **17.0** | 0 / 109 | main__fdbg.fd-maturity |
| main | `full.financial.bills-analysis` |  | note×2, tiles×1, table×7 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 242 | main__full.financial.bills-analysis |
| main | `full.financial.bank-reconciliation` |  | note×2, tiles×1, table×2 | 8 | 2.5 / 5 | 1.9 | 10 | **15.8** | 0 / 71 | main__full.financial.bank-reconciliation |
| main | `full.projects.material-consumption-vs-budget` |  | note×2, tiles×1, table×2 | 8 | 2.2 / 3 | 1.0 | 10 | **14.0** | 0 / 8 | main__full.projects.material-consumption-vs-budget |
| main | `full.parties.labour-contractor-analysis` |  | note×2, tiles×2, table×4 | 12 | 2.3 / 3 | 1.0 | 10 | **18.0** | 0 / 346 | main__full.parties.labour-contractor-analysis |
| main | `full.operations.approval-workflow` |  | note×2, tiles×1, table×2 | 8 | 2.0 / 2 | 1.2 | 7 | **11.5** | 0 / 119 | main__full.operations.approval-workflow |
| main | `salary.payment-status` |  | note×2, tiles×1, table×2 | 8 | 2.2 / 3 | 2.0 | 9 | **15.0** | 0 / 113 | main__salary.payment-status |
| main | `quick.suppliers.rate-compare` |  | note×2, tiles×1, table×4 | 6 | 3.8 / 7 | 4.3 | 7 | **18.2** | 0 / 404 | main__quick.suppliers.rate-compare |
| main | `quick.sites.due-snapshot` |  | note×2, tiles×2, table×4 | 9 | 2.3 / 3 | 0.2 | 10 | **15.0** | 0 / 269 | main__quick.sites.due-snapshot |
| main | `quick.people.staff-advance` |  | note×2, table×2, tiles×1 | 2 | 12.5 / 13 | 19.0 | 3 | **66.5** | 0 / 216 | main__quick.people.staff-advance |
| main | `quick.company.where-money-went` |  | note×2, tiles×1, table×3 | 8 | 2.4 / 3 | 1.8 | 9 | **14.5** | 0 / 203 | main__quick.company.where-money-went |
| main | `outstanding.payables` |  | tiles×1, table×2 | 8 | 2.0 / 2 | 2.1 | 5 | **11.2** | 100 / 10 | main__outstanding.payables |
| drill | `ledger` | outstanding.payables | headline×1, tiles×1, note×1, facts×1, table×1 | 8 | 3.5 / 4 | 1.0 | 9 | **14.5** | 0 / 71 | drill__outstanding.payables |
| main | `market-rates` |  | table×1 | 5 | 4.0 / 4 | 7.0 | 3 | **20.0** | 0 / 24 | main__market-rates |
| view | `pc.officer-wise` | pc.site-wise | tiles×1, note×1 | 4 | 2.0 / 2 | 1.0 | 5 | **5.0** | 0 / 4 | view__pc.officer-wise |
| view | `inventory.valuation` | real-stock-status | note×2, tiles×1, table×3 | 5 | 2.8 / 6 | 2.8 | 7 | **11.6** | 0 / 304 | view__inventory.valuation |
| view | `expense.monthly-trend` | expense.summary | note×2, tiles×1, table×3 | 6 | 2.2 / 3 | 1.2 | 8 | **10.3** | 0 / 127 | view__expense.monthly-trend |
| view | `expense.checking-status` | expense.summary | note×2, tiles×1, table×2 | 5 | 2.0 / 2 | 1.0 | 7 | **8.0** | 0 / 108 | view__expense.checking-status |
| view | `full.inventory.dead-stock` | inventory.dead-stock | note×2, tiles×1, table×2 | 7 | 2.0 / 2 | 1.0 | 9 | **12.0** | 0 / 9 | view__full.inventory.dead-stock |
| view | `roznamcha.transfers-summary` | roznamcha.wallet-balances | note×2, tiles×1, table×3 | 7 | 2.1 / 3 | 1.0 | 9 | **12.0** | 0 / 201 | view__roznamcha.transfers-summary |
| view | `quick.payments.by-bank` | full.financial.payments-analysis | note×2, tiles×1, table×2 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 126 | view__quick.payments.by-bank |
| view | `full.parties.payment-history` | full.financial.payments-analysis | note×2, tiles×1, table×4 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 230 | view__full.parties.payment-history |
| view | `register.salary-payments` | salary.payment-status | tiles×1, table×1 | 7 | 3.0 / 5 | 3.1 | 7 | **14.3** | 100 / 4 | view__register.salary-payments |
| view | `quick.suppliers.transactions` | quick.suppliers.due-summary | note×2, tiles×1, table×1 | 8 | 2.6 / 3 | 1.0 | 10 | **14.0** | 0 / 112 | view__quick.suppliers.transactions |
| view | `full.operations.audit-trail` | audit-trail | note×2, tiles×1, table×4 | 8 | 2.0 / 2 | 1.0 | 9 | **13.0** | 0 / 185 | view__full.operations.audit-trail |
| main | `lender-statements` |  | facts×1, tiles×1, table×1, note×1 | 9 | 2.7 / 6 | 2.0 | 8 | **15.0** | 1 / 8 | main__lender-statements |
| drill | `lender-statements.loan` | lender-statements | tiles×1, table×2, note×1, facts×1 | 7 | 2.6 / 4 | 1.9 | 7 | **11.7** | 0 / 9 | drill__lender-statements |
| main | `p2.commission-cost` |  | note×2, tiles×1, table×1 | 6 | 3.5 / 5 | 3.0 | 6 | **13.5** | 0 / 103 | main__p2.commission-cost |
| main | `subcontract.report` |  | tiles×2, table×1, note×1 | 8 | 4.4 / 6 | 2.0 | 10 | **20.1** | 1 / 8 | main__subcontract.report |
| drill | `subcontract.contractor` | subcontract.report | tiles×90, file×1, table×177, entity×88, facts×88, note×15 | 12 | 2.2 / 3 | 1.1 | 8 | **16.2** | 0 / 992 | drill__subcontract.report |
| main | `salary-tds-pending` |  | tiles×1, table×1, note×1 | 6 | 3.3 / 4 | 3.2 | 6 | **13.3** | 0 / 103 | main__salary-tds-pending |
| main | `register.payments` |  | tiles×2, table×2 | 12 | 2.0 / 2 | 1.0 | 10 | **18.0** | 100 / 29 | main__register.payments |
| drill-entry | `entry` | register.payments | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.payments |
| main | `register.daily-kharch` |  | tiles×1, table×2 | 8 | 2.6 / 4 | 1.8 | 9 | **14.5** | 2 / 7 | main__register.daily-kharch |
| drill-entry | `entry` | register.daily-kharch | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.daily-kharch |
| main | `register.fee` |  | tiles×1, table×1 | 7 | 3.1 / 6 | 3.3 | 8 | **16.0** | 20 / 5 | main__register.fee |
| drill-entry | `entry` | register.fee | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__register.fee |
| main | `register.other-expenses` |  | note×2, tiles×1, table×3 | 10 | 2.1 / 3 | 1.1 | 10 | **16.2** | 0 / 129 | main__register.other-expenses |
| main | `register.inventory-transactions` |  | tiles×1, table×1 | 7 | 2.7 / 3 | 3.9 | 5 | **13.7** | 0 / 102 | main__register.inventory-transactions |
| main | `inventory.by-site` |  | note×2, tiles×1, table×3 | 7 | 2.6 / 6 | 2.0 | 9 | **14.0** | 0 / 212 | main__inventory.by-site |
| main | `transfer.in-transit` |  | note×2, tiles×1, table×5 | 9 | 2.3 / 3 | 1.0 | 10 | **15.0** | 0 / 10 | main__transfer.in-transit |
| main | `fdbg.bg-summary` |  | note×2, tiles×1, table×2 | 8 | 2.5 / 4 | 2.5 | 9 | **16.0** | 0 / 116 | main__fdbg.bg-summary |
| main | `full.financial.payments-analysis` |  | note×2, tiles×1, table×6 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 228 | main__full.financial.payments-analysis |
| main | `full.projects.site-performance` |  | note×2, tiles×1, table×1, bullets×1 | 4 | 6.5 / 11 | 9.8 | 5 | **33.0** | 0 / 9 | main__full.projects.site-performance |
| main | `full.projects.daily-progress` |  | note×2, tiles×1, table×3 | 7 | 2.1 / 3 | 1.0 | 9 | **12.0** | 0 / 7 | main__full.projects.daily-progress |
| main | `full.parties.credit-analysis` |  | note×2, tiles×1, table×3 | 10 | 2.5 / 3 | 1.0 | 9 | **15.0** | 0 / 135 | main__full.parties.credit-analysis |
| main | `full.operations.user-activity` |  | note×2, tiles×1, table×2 | 8 | 2.5 / 6 | 2.0 | 9 | **15.0** | 0 / 43 | main__full.operations.user-activity |
| main | `salary.ctc-site-wise` |  | note×2, tiles×1, table×2 | 7 | 2.3 / 4 | 1.9 | 9 | **13.7** | 0 / 108 | main__salary.ctc-site-wise |
| main | `quick.sites.money-snapshot` |  | note×2, tiles×1, table×6 | 10 | 2.1 / 3 | 1.0 | 10 | **16.0** | 0 / 435 | main__quick.sites.money-snapshot |
| main | `quick.sites.unchecked-control` |  | note×1, table×1, tiles×1 | 6 | 3.0 / 3 | 5.7 | 3 | **15.3** | 0 / 12 | main__quick.sites.unchecked-control |
| main | `quick.company.money-summary` |  | note×2, tiles×1, table×7 | 12 | 2.1 / 3 | 1.0 | 10 | **18.0** | 0 / 510 | main__quick.company.money-summary |
| main | `quick.company.cashflow` |  | note×2, tiles×1, table×5 | 8 | 2.1 / 3 | 1.0 | 10 | **14.0** | 0 / 302 | main__quick.company.cashflow |
| main | `category-kharch` |  | tiles×1, table×3, note×1 | 7 | 2.7 / 5 | 2.3 | 7 | **12.6** | 68 / 6 | main__category-kharch |
| drill-entry | `entry` | category-kharch | entry sheet | 0 | 0 / 0 | 0 | 0 | **0.0** | 0 / 0 | drill__category-kharch |
| main | `wallet-ledger` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| view | `pc.summary` | pc.site-wise | tiles×1, note×1, table×4 | 4 | 2.0 / 2 | 1.0 | 5 | **5.0** | 0 / 4 | view__pc.summary |
| view | `full.operations.mismatch-report` | register.challans | note×2, tiles×1, table×4 | 6 | 2.0 / 2 | 1.0 | 8 | **10.0** | 0 / 209 | view__full.operations.mismatch-report |
| view | `expense.cash-vs-accrual` | expense.summary | note×2, tiles×1, table×4 | 7 | 2.3 / 3 | 1.1 | 9 | **12.3** | 0 / 220 | view__expense.cash-vs-accrual |
| view | `expense.daily` | expense.summary | note×2, tiles×1, table×2 | 6 | 2.2 / 3 | 1.2 | 8 | **10.3** | 0 / 148 | view__expense.daily |
| view | `fdbg.fd-ledger` | fdbg.fd-summary | note×2, tiles×1, table×2 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 137 | view__fdbg.fd-ledger |
| view | `roznamcha.staff-expenses` | roznamcha.site-expenses | note×2, tiles×1, table×2 | 8 | 2.0 / 2 | 1.0 | 10 | **14.0** | 0 / 14 | view__roznamcha.staff-expenses |
| view | `quick.payments.by-party-type` | full.financial.payments-analysis | note×2, tiles×1, table×3 | 10 | 2.0 / 2 | 1.0 | 10 | **16.0** | 0 / 221 | view__quick.payments.by-party-type |
| view | `full.projects.overview` | full.projects.site-performance | note×1, tiles×1, table×1, bullets×1 | 6 | 2.3 / 4 | 2.2 | 8 | **12.3** | 0 / 8 | view__full.projects.overview |
| view | `salary.ctc-month-wise` | salary.ctc-site-wise | note×2, tiles×1, table×2 | 7 | 2.3 / 4 | 1.9 | 9 | **13.7** | 0 / 113 | view__salary.ctc-month-wise |
| view | `full.financial.cash-flow` | quick.company.cashflow | note×2, tiles×1, table×4 | 6 | 2.0 / 2 | 1.0 | 8 | **10.0** | 0 / 216 | view__full.financial.cash-flow |
| main | `current-status` |  | tiles×20, heading×2, headline×8, table×4, facts×1, note×1, entity×7 | 9 | 2.9 / 6 | 1.0 | 8 | **13.0** | 150 / 50 | main__current-status |
| drill | `current-status.entries` | current-status | headline×1, table×1 | 5 | 3.8 / 4 | 5.2 | 3 | **15.8** | 0 / 101 | drill__current-status |
| main | `total-party-dues` |  | heading×2, tiles×1, table×1, bullets×1 | 7 | 3.0 / 5 | 2.7 | 7 | **13.4** | 12 / 5 | main__total-party-dues |
| drill | `total-party-dues.type` | total-party-dues | tiles×1, table×1 | 6 | 2.7 / 3 | 4.3 | 6 | **14.7** | 87 / 3 | drill__total-party-dues |
| main | `company-insights` |  | heading×4, tiles×13 | 11 | 2.5 / 4 | 1.2 | 9 | **16.4** | 67 / 0 | main__company-insights |
| drill | `company-insights.drill` | company-insights | tiles×1, table×1 | 6 | 2.0 / 2 | 3.3 | 5 | **11.7** | 4 / 2 | drill__company-insights |
| main | `universal-report` |  | tiles×1, table×3, note×2 | 7 | 3.9 / 8 | 1.0 | 7 | **12.6** | 0 / 24 | main__universal-report |
| main | `dues-advance-book` |  | note×2, heading×2, tiles×1, table×1, facts×1 | 6 | 4.0 / 5 | 2.8 | 7 | **15.7** | 11 / 5 | main__dues-advance-book |
| drill | `dues-advance-book.type` | dues-advance-book | note×1, tiles×1, table×1 | 6 | 3.0 / 3 | 4.0 | 5 | **13.0** | 87 / 2 | drill__dues-advance-book |
| main | `bank-book` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| main | `loan-interest` |  | tiles×1, table×1, note×1 | 8 | 2.9 / 5 | 2.8 | 9 | **16.5** | 0 / 31 | main__loan-interest |
| main | `site-cost` |  | — | — | — | — | — | — | — | needs a choice first: the picture is the filter prompt; its cards: live pending |
| main | `cash-day-book` |  | tiles×1, note×1, table×1 | 8 | 2.5 / 4 | 1.9 | 10 | **15.8** | 0 / 55 | main__cash-day-book |
| main | `audit-book` |  | tiles×2, table×2, note×2 | 6 | 5.3 / 8 | 1.8 | 7 | **17.7** | 21 / 12 | main__audit-book |
| drill | `audit-book.section` | audit-book | tiles×1, table×2 | 8 | 2.5 / 4 | 2.8 | 7 | **14.5** | 0 / 106 | drill__audit-book |

## Proposed card anatomy (not shipped)

One label (1 line, muted) · one hero figure (the website value, never cut; the type shrinks to fit) · at most one secondary line (the website `sub`, 1 line) · optional chip (state / trend from the website) · a chevron only when the website gives an `open`; a card without one is drawn flat so it no longer looks tappable. Table rows: title + amount on one line, one secondary line (first two other columns), the rest behind the tap. Before/after: `reports-check/audit64/mocks/<id>.before-after.png`.

| mock | kind | numbers from | clutter before (live audit) | clutter after (same rule) | picture |
|---|---|---|---|---|---|
| `current-status` | finance | live answer, both sides | 13.0 | 12.0 | `reports-check/audit64/mocks/current-status.before-after.png` |
| `full.projects.site-performance` | site | recorded answer, both sides (preview asleep) | 33.0 | 10.2 | `reports-check/audit64/mocks/full.projects.site-performance.before-after.png` |
| `register.other-income` | register | recorded answer, both sides (preview asleep) | 19.0 | 13.9 | `reports-check/audit64/mocks/register.other-income.before-after.png` |

## Phase 65 re-run (same rule, same recorded answers)

Screens compared: 139 (main reports + views that answered). Median clutter 14.22 → 8.00 (44 % lower). Worst before 66.5 → worst after 10.8.

| report | before | after | A | L | F | C | picture |
|---|---|---|---|---|---|---|---|
| `quick.people.staff-advance` | 66.5 | **9.0** | 5 | 2.0 | 3.0 | 3 | `reports-check/audit65/quick.people.staff-advance.before-after.png` |
| `full.projects.site-performance` | 33.0 | **6.2** | 5 | 2.0 | 1.6 | 3 | `reports-check/audit65/full.projects.site-performance.before-after.png` |
| `quick.sites.material-summary` | 25.8 | **8.0** | 8 | 2.1 | 1.0 | 3 | `reports-check/audit65/quick.sites.material-summary.before-after.png` |
| `subcontract.report` | 20.1 | **10.8** | 8 | 3.2 | 2.0 | 3 | `reports-check/audit65/subcontract.report.before-after.png` |
| `register.salary` | 20.0 | **10.0** | 10 | 2.1 | 1.0 | 3 | `reports-check/audit65/register.salary.before-after.png` |
| `market-rates` | 20.0 | **9.0** | 7 | 2.0 | 2.0 | 3 | `reports-check/audit65/market-rates.before-after.png` |
| `register.other-income` | 19.0 | **9.2** | 9 | 2.0 | 1.1 | 3 | `reports-check/audit65/register.other-income.before-after.png` |
| `register.site-transfers` | 18.4 | **9.0** | 9 | 2.2 | 1.0 | 3 | `reports-check/audit65/register.site-transfers.before-after.png` |
| `quick.people.party-summary` | 18.2 | **10.0** | 10 | 2.8 | 1.0 | 3 | `reports-check/audit65/quick.people.party-summary.before-after.png` |
| `quick.suppliers.rate-compare` | 18.2 | **8.7** | 7 | 2.4 | 1.9 | 3 | `reports-check/audit65/quick.suppliers.rate-compare.before-after.png` |

Worst 10 after: `subcontract.report` 10.8, `quick.sites.unchecked-control` 10.4, `register.salary` 10.0, `quick.people.party-summary` 10.0, `register.fd-bg` 10.0, `tax-summary` 10.0, `quick.company.money-summary` 10.0, `full.parties.labour-contractor-analysis` 10.0, `full.parties.supplier-analysis` 10.0, `register.payments` 10.0
