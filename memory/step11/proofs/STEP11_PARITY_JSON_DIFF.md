# STEP11 — Parity JSON Diff (Old Part-B vs summary_v1)
# PATH: /app/memory/step11/proofs/STEP11_PARITY_JSON_DIFF.md

Inputs: company=GOLDEN_A(0001), date_range=2025-04-01→2026-02-27, site_id=all
OLD: GET /api/simple-reports/company/detailed-analysis
NEW: GET /api/dashboard/company-report/summary_v1
Collected: 2026-02-27

---

## Raw Snippets (SITE_A1 + SITE_A2)

### OLD site_table[0] — SITE_A1 (Civil)
  total_bill_value: 73404     non_supplier_cost: 0       other_cost: 46287.5
  transfer_net_effect: 6000.0 total_cost: 46287.5        total_expense: 119691.5
  gross_received: 0           cheque_received: 0         income_from_source: 0
  status_value: -113691.5

### NEW site_table[0] — SITE_A1 (Civil)
  total_bill_value: 73404     non_supplier_cost: 0       other_cost: 46287.5
  transfer_net_effect: 6000.0 total_cost: 46287.5        total_expense: 119691.5
  gross_received: 0           cheque_received: 0         income_from_source: 0
  status_value: -113691.5

### OLD site_table[1] — SITE_A2 (Finishing)
  total_bill_value: 15080     non_supplier_cost: 0       other_cost: 30875.0
  transfer_net_effect: -6000.0 total_cost: 30875.0       total_expense: 45955.0
  gross_received: 0           cheque_received: 0         income_from_source: 0
  status_value: -51955.0

### NEW site_table[1] — SITE_A2 (Finishing)
  total_bill_value: 15080     non_supplier_cost: 0       other_cost: 30875.0
  transfer_net_effect: -6000.0 total_cost: 30875.0       total_expense: 45955.0
  gross_received: 0           cheque_received: 0         income_from_source: 0
  status_value: -51955.0

---

## Normalized Diff (all 10 canonical fields x 3 sites + company totals)

### Per-Site Fields (30 comparisons)

field                    | SITE_A1 OLD | SITE_A1 NEW | match | SITE_A2 OLD | SITE_A2 NEW | match | OFFICE OLD | OFFICE NEW | match
-------------------------|-------------|-------------|-------|-------------|-------------|-------|------------|------------|------
#1 total_bill_value      |    73404.00 |    73404.00 | Y     |    15080.00 |    15080.00 | Y     |       0.00 |       0.00 | Y
#2 non_supplier_cost     |        0.00 |        0.00 | Y     |        0.00 |        0.00 | Y     |       0.00 |       0.00 | Y
#3 other_cost            |    46287.50 |    46287.50 | Y     |    30875.00 |    30875.00 | Y     |       0.00 |       0.00 | Y
#4 transfer_net_effect   |     6000.00 |     6000.00 | Y     |    -6000.00 |    -6000.00 | Y     |       0.00 |       0.00 | Y
#5 total_cost            |    46287.50 |    46287.50 | Y     |    30875.00 |    30875.00 | Y     |       0.00 |       0.00 | Y
#10 total_expense        |   119691.50 |   119691.50 | Y     |    45955.00 |    45955.00 | Y     |       0.00 |       0.00 | Y
#6 gross_received        |        0.00 |        0.00 | Y     |        0.00 |        0.00 | Y     |       0.00 |       0.00 | Y
#7 cheque_received       |        0.00 |        0.00 | Y     |        0.00 |        0.00 | Y     |       0.00 |       0.00 | Y
#8 income_from_source    |        0.00 |        0.00 | Y     |        0.00 |        0.00 | Y     |       0.00 |       0.00 | Y
#9 status_value          |  -113691.50 |  -113691.50 | Y     |   -51955.00 |   -51955.00 | Y     |       0.00 |       0.00 | Y

Per-site: 30/30 match. PASS.

### Company Totals (10 comparisons)

field                    | OLD grand_totals | NEW company_totals | match | note
-------------------------|------------------|--------------------|-------|-----
total_bill_value         |        88484.00  |          88484.00  | Y     |
non_supplier_cost        |            0.00  |              0.00  | Y     |
other_cost               |        77162.50  |          77162.50  | Y     |
transfer_net_effect      |            0.00  |              0.00  | Y     |
total_cost               |        77162.50  |          77162.50  | Y     |
total_expense            |       165646.50  |         165646.50  | Y     |
gross_received           |            0.00  |              0.00  | Y     |
cheque_received          |            0.00  |              0.00  | Y     |
income_from_source       |            0.00  |              0.00  | Y     |
status_value             |          (NONE)  |       -165646.50   | *     | see note below

Company totals: 9/9 match on shared fields. PASS.

---

## Expected Structural Differences

### 1. Company-level status_value
OLD grand_totals does NOT contain a `status_value` key.
Old Part-B computes status_value per site row but never aggregates it to company level.
NEW company_totals ADDS this field: sum of per-site status_values = -165646.50.
This is a NEW ADDITION, not a formula change. No existing client depends on this field.

### 2. Key naming
OLD uses `grand_totals` → NEW uses `company_totals`
OLD uses `site_table` → NEW also uses `site_table` (same key)

### 3. Extra keys in NEW (context-only, not formula)
NEW site rows include: `is_office`, `transfer_sent`, `transfer_received`, `counts`
OLD site rows include: `sl_no`, `status` (color), `status_label`
These are UI-context fields. Canonical Data #1-#10 are identical.

### 4. Extra keys in OLD grand_totals (not in NEW)
OLD has company-level KPIs in grand_totals: gross_profit, net_profit, retention_money,
p2_commission, total_interest, etc. These are NOT Part-B site-table fields — they are
separate KPI calculations. NEW endpoint intentionally omits them (scope = Part-B only).

---

## Verdict

Per-site parity: 30/30 fields, 3 sites, 0 mismatches. PASS.
Company totals: 9/9 shared fields match. 1 new field added (status_value). PASS.
No formula change detected. Structural differences are additions only.
