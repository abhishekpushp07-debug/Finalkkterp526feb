# Message for the website agent: next batch of 30 phone reports

> The owner wants 30 more reports on the धर्म phone app, taken from your "Baad me (106)" list in REPORTS-50.md. The App CTO picked them for a construction owner and skipped any that repeat one of today's 75 (for example Party Ledger, which is already there as `ledger`).
>
> **The 30, as one Home "Naye reports" group "Aur kaam ki reports", in this order:**
> 1. `quick.people.transactions` Party Transactions (with `either` party_type / party)
> 2. `register.roznamcha` Roznamcha Register
> 3. `category-kharch` Category Kharch Report (fix W-20 404 first)
> 4. `register.other-expenses` Other Expenses (Total Expense)
> 5. `register.p2-deals` P2 Deals Register
> 6. `register.fd-bg` FD & BG Register
> 7. `register.inventory-transactions` Inventory Transactions Register
> 8. `salary.staff-ledger-summary` Staff Salary Ledger
> 9. `quick.people.staff-advance` Staff Salary & Advance
> 10. `salary.ctc-site-wise` Site-wise CTC
> 11. `pc.site-wise` Site-wise PC
> 12. `quick.sites.unchecked-control` Site Unchecked Control
> 13. `quick.sites.material-summary` Site Material Summary
> 14. `full.operations.checking-status` Checking Status
> 15. `audit-trail` Audit Trail
> 16. `full.operations.user-activity` User Activity
> 17. `quick.suppliers.item-spend` Supplier Item Spend
> 18. `full.parties.rate-comparison` Rate Comparison
> 19. `market-rates` Rate Intelligence
> 20. `full.parties.credit-analysis` Credit Analysis
> 21. `full.parties.subcontractor-analysis` Subcontractor Analysis
> 22. `full.parties.labour-contractor-analysis` Labour Contractor Analysis
> 23. `inventory.movement` Stock Movement
> 24. `inventory.by-site` Site-wise Distribution
> 25. `inventory.rate-history` Rate History
> 26. `inventory.consumption` Consumption Analysis
> 27. `inventory.dead-stock` Dead Stock
> 28. `transfer.delayed-receipts` Delayed Receipts
> 29. `full.projects.progress-tracking` Progress Tracking
> 30. `full.projects.daily-progress` Daily Progress
>
> **Please, the same way as the 25 last time:**
> - add them to `catalog.groups` and to `naye`, according to each person's rights
> - put any of them that are views of each other into `dikhao`
> - list `files` (Excel/PDF), and add them to background Check everything
> - put `either` wherever a report needs one of two filters
> - bump the guide (5.5.0) with a CHANGES file and samples
> - check once against the website before release
> - nothing in the first 75 or on Home's 35 lines changes
>
> The app needs no code change to show them. As soon as the preview has 5.5.0, the app team verifies all 30 (R-1…R-10, 3 roles) and the `either` gate on Party Transactions with real data.

---
**App team note (Phase 57, 17 Dec 2026, preview on 5.5.0):** all 30 + 8 roop checked live on ST7301 (R-1…R-10, 3 roles): 216,143 values, 0 differ, 0 FAIL. `either` on Party Transactions works with real data; `box` heading shown. Open items for you in `pending.md`:
- **W-44:** Category Kharch rows `_open` with a website-only path (404 on the phone).
- **W-45:** the order differs from this list (info).
- **W-47:** 4 new दिखाओ roop carry the same name as their report, so two equal chips show.

Audit Trail 409 is fine as documented.
