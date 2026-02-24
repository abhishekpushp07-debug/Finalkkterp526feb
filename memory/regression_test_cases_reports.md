# P1-A: REGRESSION TEST CASES FOR REPORTS
# 35 test cases across all report catalogs
# Date: 2026-02-22

## Test Environment
- API Base: REACT_APP_BACKEND_URL from /app/frontend/.env
- Auth: POST /api/auth/login {"phone":"7004186276","company_code":"5524"}
- All tests require: Authorization: Bearer <token>

---

## TC-01: FY Default Dates — Simple Reports Detailed Analysis
- Endpoint: GET /api/simple-reports/company/detailed-analysis
- Filters: (none — should auto-default to FY Apr 1 → today)
- Expected: date range in response covers FY period
- Verify: Response contains data, no 500 error

## TC-02: FY With Custom Dates — Detailed Analysis
- Endpoint: GET /api/simple-reports/company/detailed-analysis?date_from=2025-04-01&date_to=2025-06-30
- Expected: Data limited to Q1 FY only
- Verify: Compare totals with TC-01 (should be <= TC-01 totals)

## TC-03: site_ids Empty = ALL Sites — Money Snapshot
- Endpoint: GET /api/simple-reports/sites/money-snapshot
- Filters: (none)
- Expected: Returns data for all active sites
- Verify: site count matches /api/sites active count

## TC-04: site_ids Multi-Select — Money Snapshot
- Endpoint: GET /api/simple-reports/sites/money-snapshot?site_ids=<site1_uuid>,<site2_uuid>
- Expected: Returns data only for specified sites
- Verify: Fewer rows than TC-03

## TC-05: include_office=true (default) — Detailed Analysis
- Endpoint: GET /api/simple-reports/company/detailed-analysis?include_office=true
- Expected: Office site included in calculations
- Verify: Response includes office site data

## TC-06: include_office=false — Detailed Analysis
- Endpoint: GET /api/simple-reports/company/detailed-analysis?include_office=false
- Expected: Office site excluded
- Verify: Different totals than TC-05 if office has data

## TC-07: party_types Filter — Detailed Analysis
- Endpoint: GET /api/simple-reports/company/detailed-analysis?party_types=supplier
- Expected: Only supplier-related KPIs populated
- Verify: bill_type filter applied correctly

## TC-08: checked=checked — Supplier Due Summary
- Endpoint: GET /api/simple-reports/suppliers/due-summary?checked=checked
- Expected: Only checked bills included
- Verify: unchecked_amount should be 0

## TC-09: checked=all (default) — Supplier Due Summary
- Endpoint: GET /api/simple-reports/suppliers/due-summary
- Expected: All bills included regardless of checked status
- Verify: Response may include unchecked amounts

## TC-10: Date Boundary IST — Bills Analysis (Comprehensive)
- Endpoint: GET /api/reports/financial/bills-analysis?from_date=2025-04-01&to_date=2025-04-01
- Expected: Only bills on April 1, 2025
- Verify: All bill dates within range

## TC-11: Period=fy — Financial Summary
- Endpoint: GET /api/reports/financial/summary?period=fy
- Expected: FY data returned
- Verify: No error, data structure intact

## TC-12: Period=month — Financial Summary
- Endpoint: GET /api/reports/financial/summary?period=month
- Expected: Current month data only
- Verify: Totals <= FY totals from TC-11

## TC-13: site_id Single — Stock Summary (Comprehensive)
- Endpoint: GET /api/reports/inventory/stock-summary?site_id=<uuid>
- Expected: Stock for that site only
- Verify: All items belong to specified site

## TC-14: No Filters — Stock Summary
- Endpoint: GET /api/reports/inventory/stock-summary
- Expected: All sites' stock
- Verify: More data than TC-13

## TC-15: Detailed Bills — Pagination
- Endpoint: GET /api/detailed-reports/bills?page=1&limit=5
- Expected: max 5 results
- Verify: data length <= 5, pagination info present

## TC-16: Detailed Bills — bill_types Filter
- Endpoint: GET /api/detailed-reports/bills?bill_types=supplier_bill
- Expected: Only supplier bills
- Verify: All results have bill_type=supplier_bill

## TC-17: Detailed Bills — Keyword Search
- Endpoint: GET /api/detailed-reports/bills?keyword=cement
- Expected: Bills matching "cement" in description/narration
- Verify: Results are relevant

## TC-18: Expense Summary — sites Filter
- Endpoint: GET /api/expense-reports/summary?sites=<uuid>
- Expected: Expense summary for that site
- Verify: by_site array filtered

## TC-19: Expense Summary — No Filter
- Endpoint: GET /api/expense-reports/summary
- Expected: All sites expense summary
- Verify: Summary totals match company totals

## TC-20: Inventory Valuation — sites Filter
- Endpoint: GET /api/inventory-reports/valuation?sites=<uuid>
- Expected: Stock value for that site
- Verify: total_value for site only

## TC-21: Inventory Movement — txn_types Filter
- Endpoint: GET /api/inventory-reports/movement?txn_types=grn_receive
- Expected: Only GRN receive transactions
- Verify: All rows have txn_type=grn_receive

## TC-22: FD Summary — status Filter
- Endpoint: GET /api/fd-bg-reports/fd-summary?status=ACTIVE
- Expected: Only active FDs
- Verify: All data items are active

## TC-23: FD Summary — No Filter
- Endpoint: GET /api/fd-bg-reports/fd-summary
- Expected: All FDs regardless of status
- Verify: May include CLOSED, MATURED

## TC-24: Roznamcha Wallet Balances — wallet_type Filter
- Endpoint: GET /api/roznamcha-reports/wallet-balances?wallet_type=STAFF
- Expected: Only staff wallets
- Verify: All wallet_type=STAFF

## TC-25: Site Transfer Summary — date_from/date_to
- Endpoint: GET /api/site-transfer-reports/summary?date_from=2025-04-01&date_to=2026-03-31
- Expected: Transfers within date range
- Verify: All transfer dates within range

## TC-26: Site Transfer — source_sites Filter
- Endpoint: GET /api/site-transfer-reports/summary?source_sites=<uuid>
- Expected: Only transfers FROM that site
- Verify: source matches filter

## TC-27: P2 Deal Summary — status Filter
- Endpoint: GET /api/p2-reports/deal-summary?status=active
- Expected: Only active deals
- Verify: All deals have active status

## TC-28: P2 Party Statement — party_id Required
- Endpoint: GET /api/p2-reports/party-statement?party_id=<uuid>
- Expected: Statement for that party
- Verify: Non-empty response

## TC-29: Salary CTC Site-wise — month Filter
- Endpoint: GET /api/salary-ctc-reports/site-wise?month=2026-01
- Expected: January 2026 salary data
- Verify: Data for specified month

## TC-30: WP Report S1 — site_id Required
- Endpoint: GET /api/wp-reports/S1-stock-vs-planned?site_id=<uuid>
- Expected: Stock vs planned for that site
- Verify: Non-empty response if WP configured

## TC-31: WP Report T1 — as_of_month Filter
- Endpoint: GET /api/wp-reports/T1-planned-vs-achieved?site_id=<uuid>&as_of_month=3
- Expected: Progress up to month 3
- Verify: stages show planned/achieved till month 3

## TC-32: Detailed Catalog Endpoint
- Endpoint: GET /api/detailed-reports/catalog
- Expected: Full catalog with all report groups
- Verify: Contains bills, payments, receipts, challans, etc.

## TC-33: Simple Report Catalog
- Endpoint: GET /api/simple-reports/catalog
- Expected: 5+ sections with multiple reports each
- Verify: All sections present

## TC-34: Net Profit Debug Mode
- Endpoint: GET /api/simple-reports/company/net-profit?debug=1
- Expected: canonical_version=2.0.0, reconciliation proof included
- Verify: debug fields present, diff close to 0

## TC-35: Comprehensive Export — Excel
- Endpoint: GET /api/reports/export/financial/summary?format=excel&period=fy
- Expected: Excel file downloaded or error if not data
- Verify: Content-Type is xlsx or proper error response
