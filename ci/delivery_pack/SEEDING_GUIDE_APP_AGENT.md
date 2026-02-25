# ERP TEST DATA SEEDING GUIDE
## Logical + Chronological Order — App Agent Reference

**Company:** Mkt (code: 5524, phone: 7004186276)  
**Auth endpoint:** `POST /api/auth/login` → `{"phone":"7004186276","company_code":"5524"}`  
**Rule:** Always auth first. Every request needs `Authorization: Bearer {token}`.  
**Base URL:** From `REACT_APP_BACKEND_URL` env var.

---

## WHY ORDER MATTERS

ERP entities have strict dependencies:
```
Company/Auth
  └── Sites (projects)
       └── Masters (parties, items, units, banks)
            └── Challans (material inflow — pre-bill)
                 └── Bills (financial commitment — converts challan OR direct)
                      └── Payments (money out — against bill)
                           └── Ledger (auto-computed from bills + payments)
                                └── Budget (planning — reads bills/expenses as actuals)
                                     └── Reports (aggregated from all above)
```

**Breaking this order = broken seeds.** E.g., a Bill without a valid `party_id` → 422. A Payment without a `bill_id` → orphan entry.

---

## LAYER 0 — AUTH (must be first every run)

```http
POST /api/auth/login
Content-Type: application/json
{"phone": "7004186276", "company_code": "5524"}
```

Extract: `token` → use in all subsequent calls.

**Existing in QA DB:**  
- Company: Mkt (a1a09abb-d201-4014-923f-8fc901d209c7)  
- Sites: OFFICE (76b27932…) + 520 (43d5fc82…)  
- User: ee5a0a8c… (Super Admin)

---

## LAYER 1 — MASTERS (seed before any transactions)

### 1.1 Parties (one per type needed)
```http
POST /api/masters/parties
{"name":"Sunrise Steel", "party_type":"supplier", "phone":"9900000001"}
POST /api/masters/parties
{"name":"Ram Constructions", "party_type":"subcontractor", "phone":"9900000002"}
POST /api/masters/parties
{"name":"Lallu Mistri Gang", "party_type":"labour_contractor", "phone":"9900000003"}
POST /api/masters/parties
{"name":"Ashok Kumar", "party_type":"staff", "phone":"9900000004"}
POST /api/masters/parties
{"name":"Axis Bank Loan", "party_type":"lender", "phone":"9900000005"}
```

Extract: `party_id` from each response. Save as `SUPPLIER_ID`, `SUBCON_ID`, etc.

**Existing:** Sunny (2529ca91… | supplier)

### 1.2 Items (materials)
```http
POST /api/items
{"name":"Cement", "unit":"BAGS", "category":"material"}
POST /api/items
{"name":"Steel TMT", "unit":"MT", "category":"material"}
POST /api/items
{"name":"Bricks", "unit":"NOS", "category":"material"}
POST /api/items
{"name":"Sand", "unit":"CUMS", "category":"material"}
```

Extract: `item_id` from each response.

**Existing:** Iron (b3690165… | MT)

### 1.3 Bank Accounts (for non-cash payments)
```http
POST /api/bank-accounts
{"bank_name":"SBI Current", "account_no":"12345678901", "ifsc":"SBIN0001234",
 "account_type":"current", "opening_balance":500000}
```

### 1.4 Units (only if custom units needed)
Already has: MT, BAGS, NOS, CUMS, etc. — check `/api/items` response.

---

## LAYER 2 — CHALLANS (material receipts — before billing)

Challans represent material arriving at site BEFORE the bill is raised. Always create challan BEFORE the corresponding bill if testing challan→bill conversion flow.

```http
POST /api/challans
{
  "challan_date": "2025-04-15",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "party_id": "<SUPPLIER_ID>",
  "party_type": "supplier",
  "vehicle_no": "UP32AB1234",
  "line_items": [
    {"item_id":"<CEMENT_ID>","item_name":"Cement","unit":"BAGS","quantity":500,"rate":350,"amount":175000}
  ],
  "remarks": "Cement delivery batch 1 — foundation slab"
}
```

→ Response: `{"challan": {"id": "...", "challan_no": "CH00001/2025-26", "status":"draft"}}`  
Save: `CHALLAN_ID`, `CHALLAN_NO`

**Chronological rule:** Use dates that match the actual fiscal year (Apr 2025 – Mar 2026 for FY2025-26). Don't use future dates or dates before company creation.

### 2.1 Approve Challan (optional — needed before bill conversion)
```http
POST /api/challans/{CHALLAN_ID}/approve
```

### 2.2 Convert Challan to Bill (optional — if testing conversion flow)
```http
POST /api/challans/{CHALLAN_ID}/convert-to-bill
```
→ Creates a bill automatically. The bill will have `source_challan_id` set.

---

## LAYER 3 — BILLS (financial commitments)

Bills can be:
- **Direct** (no challan): supplier bill, labour bill, staff claim, office expense
- **From Challan**: via convert-to-bill (above)

### 3.1 Direct Supplier Bill
```http
POST /api/bills
{
  "bill_date": "2025-04-20",
  "bill_type": "supplier_bill",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "party_id": "<SUPPLIER_ID>",
  "party_type": "supplier",
  "line_items": [
    {"item_id":"<IRON_ID>","item_name":"Iron","unit":"MT","quantity":10,"rate":50000,"amount":500000,"tax_percent":18}
  ],
  "gst_percent": 18,
  "due_date": "2025-05-20",
  "remarks": "Iron supply for ground floor columns"
}
```

→ Response: `{"bill": {"id":"...","bill_no":"BILL00001/2025-26","grand_total":590000}}`  
Save: `BILL_ID`, `BILL_NO`

### 3.2 Labour Bill (no items, just amount)
```http
POST /api/bills
{
  "bill_date": "2025-04-30",
  "bill_type": "labour_bill",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "party_id": "<LABOUR_ID>",
  "party_type": "labour_contractor",
  "line_items": [
    {"item_id":"","item_name":"Labour Charges","unit":"DAYS","quantity":20,"rate":3000,"amount":60000}
  ],
  "remarks": "April labour — foundation work"
}
```

### 3.3 Subcontractor Bill
Same as supplier_bill but `bill_type: "subcontractor_bill"` and `party_type: "subcontractor"`.

**Chronological rule:** Bill date MUST be >= challan date if linked. Bills should be in chronological order for realistic ledger.

---

## LAYER 4 — PAYMENTS (money out)

Payments settle bills. ALWAYS reference the bill being paid.

### 4.1 Full Payment (cash)
```http
POST /api/payments
{
  "payment_date": "2025-05-10",
  "payment_type": "supplier_payment",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "party_id": "<SUPPLIER_ID>",
  "party_type": "supplier",
  "amount": 200000,
  "is_cash": true,
  "bill_id": "<BILL_ID>",
  "bill_no": "<BILL_NO>",
  "remarks": "Advance against iron supply bill"
}
```

### 4.2 Bank Transfer Payment
```http
POST /api/payments
{
  "payment_date": "2025-05-20",
  "payment_type": "supplier_payment",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "party_id": "<SUPPLIER_ID>",
  "party_type": "supplier",
  "amount": 390000,
  "is_cash": false,
  "bank_account_id": "<BANK_ID>",
  "reference_no": "NEFT20250520001",
  "bill_id": "<BILL_ID>",
  "remarks": "Balance payment — iron supply"
}
```

**Rule:** Payment date MUST be >= bill date. Payment amount <= bill amount for realistic scenario.

---

## LAYER 5 — EXPENSES (direct expenses, not through bills)

```http
POST /api/expenses
{
  "expense_date": "2025-04-25",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "expense_type": "site_expense",
  "amount": 5000,
  "description": "Petrol and vehicle expenses",
  "remarks": "April petrol — site visits"
}
```

---

## LAYER 6 — INVENTORY / STOCK (if testing inventory features)

### 6.1 GRN (Goods Receipt Note)
```http
POST /api/grn
{
  "grn_date": "2025-04-15",
  "site_id": "43d5fc82-fb94-4875-82f9-84c48405d02a",
  "challan_id": "<CHALLAN_ID>",
  "items": [
    {"item_id":"<CEMENT_ID>","quantity_received":500,"rate":350}
  ]
}
```

---

## LAYER 7 — BUDGET (planning layer — reads actual bills/expenses)

Budget depends on bills/expenses existing for auto-values to populate.

### 7.1 Recalculate (always call before budget testing)
```http
POST /api/budget/recalculate?month=2025-04-01&site_id=43d5fc82-fb94-4875-82f9-84c48405d02a
```

### 7.2 Get rows (will show 0 if budget_amount=0 — this is normal)
```http
GET /api/budget/monthly?month=2025-04-01
```

### 7.3 Set budget amounts (for testing PATCH)
```http
PATCH /api/budget/monthly/{row_id}
{"budget_amount": 1000000, "reason": "QA seed — monthly budget"}
```

**Note:** GET /budget/monthly only shows rows with budget_amount > 0.  
To find row_id when rows appear empty: use DB read or set budget_amount first.

---

## LAYER 8 — LEDGER VERIFICATION

Ledger is auto-computed from bills + payments. No seeding needed.

```http
GET /api/ledgers/{SUPPLIER_ID}?from_date=2025-04-01&to_date=2026-03-31
```

Expected: entries showing BILL, PAYMENT rows with running balance.

---

## COMPLETE SCENARIO: REALISTIC QA SEED SEQUENCE

For a realistic QA session covering all modules, follow this exact sequence:

```
Day 1 (2025-04-01):
  SEED: Party (Sunrise Steel - supplier)
  SEED: Item (Cement, Steel TMT)

Day 5 (2025-04-05):  
  SEED: Challan CH-01 — Cement 500 bags from Sunrise, site 520
  
Day 6 (2025-04-06):
  ACTION: Approve Challan CH-01

Day 10 (2025-04-10):
  ACTION: Convert CH-01 → Bill BL-01 (500 bags × ₹350 = ₹175,000)

Day 15 (2025-04-15):
  SEED: Direct bill BL-02 — Steel TMT 10MT × ₹50,000 = ₹5,00,000 (GST 18%)
  SEED: Labour bill BL-03 — 20 days × ₹3,000 = ₹60,000

Day 20 (2025-04-20):
  SEED: Payment PAY-01 — ₹1,00,000 cash advance to Sunrise (against BL-01)

Day 30 (2025-04-30):
  SEED: Payment PAY-02 — ₹75,000 NEFT to Sunrise (BL-01 balance)
  SEED: Labour payment PAY-03 — ₹60,000 cash to Lallu Gang (BL-03)

Month end (2025-04-30):
  SEED: Budget PATCH — Set ₹10,00,000 for cement category
  VERIFY: GET /api/ledgers/{SUNRISE_ID} — should show BL-01 + PAY-01 + PAY-02
  VERIFY: GET /api/simple-reports/suppliers/due-summary — Sunrise outstanding
```

---

## KEY IDs IN CURRENT QA DB

| Entity | ID | Value |
|--------|-----|-------|
| Company | a1a09abb-d201-4014-923f-8fc901d209c7 | Mkt |
| Site OFFICE | 76b27932-2d40-48c4-90bd-56813d566a79 | OFFICE (is_office=true) |
| Site 520 | 43d5fc82-fb94-4875-82f9-84c48405d02a | 520 (test site) |
| Party Sunny | 2529ca91-b82d-4750-b433-3e8afcd4487c | supplier |
| Item Iron | b3690165-76cb-42de-b238-b4075f3465a7 | MT |
| Bill 1 | 0afc2ad1-5700-484d-9bab-06bdf244faf2 | BILL00001/2025-26 ₹0 |
| Bill 2 | (BILL00002) | ₹7.5Cr test bill |
| Challan | 04fe0f48-5384-4ffc-8095-1b6671729ae6 | CH00001/2025-26 |
| Payment | f09b2be9-0a79-441d-864e-915a25e9769a | PAY00001/2025-26 ₹500 |
| Budget row | 0f0a43ae-e83e-4ce6-9dc1-a9f513875449 | month=2026-02-01, amount=0 |

---

## ANTI-PATTERNS (DO NOT DO)

| Bad | Why | Fix |
|-----|-----|-----|
| Create payment before bill | Orphan payment, ledger wrong | Bill first, then payment |
| Use future dates | FY filter misses them | Use dates within 2025-04-01 to 2026-03-31 |
| Create bill without party_id | 422 error | Seed party first |
| Skip recalculate for budget | rows=0 even though rows exist | Always POST /budget/recalculate first |
| PATCH budget without row_id | 404 | Get row_id from DB or after recalculate |
| Create challan after bill date | Chronologically wrong | Challan date <= bill date |
| Use OFFICE site for bills | is_office site may have different rules | Use site 520 for test bills |
| Random large amounts | Makes reports unreadable | Use realistic amounts (₹10K–₹10L) |

---

## CLEANUP (REVERSIBLE SEEDS)

If you need to undo test data:
- Bills: Check if linked to payment/challan before deleting
- Payments: `DELETE /api/payments/{id}` (if API allows)
- Challans: Only delete if status=draft (converted challans cannot be deleted)
- Budget: PATCH back to 0
- Parties: Do NOT delete if has transactions (would break ledger)

**Safe cleanup order:** Payments → Bills → Challans → (leave parties/items)

---

*Generated: Feb 2026 | Company: Mkt 5524 | Backend FROZEN*
