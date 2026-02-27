# STEP11 — Golden Table Proof
# PATH: /app/memory/step11/proofs/STEP11_PARTB_GOLDEN_TABLE.md

Date range: 2025-04-01 to 2026-02-27
Source: GET /api/dashboard/company-report/summary_v1
Collected: 2026-02-27T13:34 UTC

---

## Company 1: GOLDEN_A (code 0001, 3 sites)

### Site: SITE_A1 (Civil) | is_office=false | transfer_net=POSITIVE
| Field | Value |
|-------|-------|
| #1 total_bill_value | 73404.00 |
| #2 non_supplier_cost | 0.00 |
| #3 other_cost | 46287.50 |
| transfer_sent | 7600.00 |
| transfer_received | 1600.00 |
| #4 transfer_net_effect | 6000.00 |
| #5 total_cost | 46287.50 |
| #10 total_expense | 119691.50 |
| #6 gross_received | 0.00 |
| #7 cheque_received | 0.00 |
| #8 income_from_source | 0.00 |
| #9 status_value | -113691.50 |
| counts.bills | 3 |
| counts.payments | 0 |
| counts.other_cost_entries | 8 |
| counts.govt_receipts | 0 |
| counts.transfers | 2 |

### Site: SITE_A2 (Finishing) | is_office=false | transfer_net=NEGATIVE
| Field | Value |
|-------|-------|
| #1 total_bill_value | 15080.00 |
| #2 non_supplier_cost | 0.00 |
| #3 other_cost | 30875.00 |
| transfer_sent | 1600.00 |
| transfer_received | 7600.00 |
| #4 transfer_net_effect | -6000.00 |
| #5 total_cost | 30875.00 |
| #10 total_expense | 45955.00 |
| #6 gross_received | 0.00 |
| #7 cheque_received | 0.00 |
| #8 income_from_source | 0.00 |
| #9 status_value | -51955.00 |
| counts.bills | 2 |
| counts.payments | 0 |
| counts.other_cost_entries | 9 |
| counts.govt_receipts | 0 |
| counts.transfers | 2 |

### Site: OFFICE | is_office=true | transfer_net=ZERO
| Field | Value |
|-------|-------|
| All fields | 0.00 |
| All counts | 0 |

### GOLDEN_A Company Totals
| Field | Value |
|-------|-------|
| total_bill_value | 88484.00 |
| non_supplier_cost | 0.00 |
| other_cost | 77162.50 |
| transfer_net_effect | 0.00 |
| total_cost | 77162.50 |
| total_expense | 165646.50 |
| gross_received | 0.00 |
| cheque_received | 0.00 |
| income_from_source | 0.00 |
| status_value | -165646.50 |
| active_sites | 3 |

---

## Company 2: Mkt (code 5524, 2 sites)

### Site: 520 | is_office=false | transfer_net=ZERO
| Field | Value |
|-------|-------|
| #1 total_bill_value | 75000000.00 |
| #2 non_supplier_cost | 0.00 |
| #3 other_cost | 0.00 |
| transfer_sent | 0.00 |
| transfer_received | 0.00 |
| #4 transfer_net_effect | 0.00 |
| #5 total_cost | 0.00 |
| #10 total_expense | 75000000.00 |
| #6 gross_received | 50000000.00 |
| #7 cheque_received | 46445001.00 |
| #8 income_from_source | 0.00 |
| #9 status_value | -28554999.00 |
| counts.bills | 2 |
| counts.payments | 0 |
| counts.other_cost_entries | 0 |
| counts.govt_receipts | 1 |
| counts.transfers | 0 |

### Site: OFFICE | is_office=true | transfer_net=ZERO
| Field | Value |
|-------|-------|
| All fields | 0.00 |
| All counts | 0 |

### Mkt Company Totals
| Field | Value |
|-------|-------|
| total_bill_value | 75000000.00 |
| non_supplier_cost | 0.00 |
| other_cost | 0.00 |
| transfer_net_effect | 0.00 |
| total_cost | 0.00 |
| total_expense | 75000000.00 |
| gross_received | 50000000.00 |
| cheque_received | 46445001.00 |
| income_from_source | 0.00 |
| status_value | -28554999.00 |
| active_sites | 2 |

---

## Transfer Status Proof (count(status != "completed") == 0)

| Company | Total transfers in range | status != "completed" | PASS |
|---------|------------------------|-----------------------|------|
| GOLDEN_A | 2 | 0 | YES |
| Mkt | 0 | 0 | YES |

Conclusion: Zero non-completed transfers exist. status="completed" filter has zero impact on results. Parity with old Part-B guaranteed.

---

## P2 "No Date Filter" Parity Proof

| Company | P2 total (no date filter) | P2 total (with date filter) | Match | PASS |
|---------|--------------------------|---------------------------|-------|------|
| GOLDEN_A | 0.00 | 0.00 | YES | YES |
| Mkt | 0.00 | 0.00 | YES | YES |

Conclusion: No P2 deals exist with dates outside FY range. No-date-filter canonical behavior produces identical results.

---

## Caps Truncation Proof (no cap hit)

| Company | sites (cap 500) | sal_pmts (cap 10K) | staff (cap 500) | roznamcha (cap 50K) | transfers (cap 5K) |
|---------|----------------|-------------------|----------------|--------------------|--------------------|
| GOLDEN_A | 3 | 4 | 5 | 0 | 2 |
| Mkt | 2 | 0 | 0 | 0 | 0 |

Conclusion: All collections far below caps. Zero truncation risk for current dataset.

---

## Derived Field Verification (spot check)

### GOLDEN_A SITE_A1:
- #5 total_cost = #2(0) + #3(46287.5) = 46287.5 ✓
- #10 total_expense = #1(73404) + #5(46287.5) = 119691.5 ✓
- #9 status (transfer>=0): (0 + 0 + 6000) - 119691.5 = -113691.5 ✓

### GOLDEN_A SITE_A2:
- #5 total_cost = #2(0) + #3(30875) = 30875.0 ✓
- #10 total_expense = #1(15080) + #5(30875) = 45955.0 ✓
- #9 status (transfer<0): (0 + 0) - (45955 + 6000) = -51955.0 ✓

### Mkt 520:
- #5 total_cost = #2(0) + #3(0) = 0.0 ✓
- #10 total_expense = #1(75000000) + #5(0) = 75000000.0 ✓
- #9 status (transfer=0): (46445001 + 0 + 0) - 75000000 = -28554999.0 ✓

### Company totals (GOLDEN_A):
- total_bill_value = 73404 + 15080 + 0 = 88484.0 ✓
- transfer_net = 6000 + (-6000) + 0 = 0.0 ✓
- status_value = (-113691.5) + (-51955.0) + 0 = -165646.5 ✓
