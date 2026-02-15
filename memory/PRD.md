# Construction ERP - Product Requirements Document

## Profit Calculation Rules (FINAL)
- **Supplier** = Bill-based (accrual) — bill raised = expense even if unpaid
- **Non-supplier** = Payment-based (cash) — payment made = expense
- **Daily Kharch** (fuel, travel, petty) = expense from Expenses module
- **Challans** = NEVER expense (receiving record only)
- **Supplier payments** = cashflow/dues only, NOT profit expense
- Single source: `profit_engine.py`

## Key Modules
- **Outstanding Payables**: Universal — ALL party types (Supplier, Subcontractor, Labour, Staff, Interest). Pending = Billed - Paid. Filterable by type/site/date/party.
- **Outstanding Receivables**: Govt (expected - received) + Party receivables via Receivable Entries module. Pending = Expected - Received.
- **Expense Reports**: Total company expenses (Supplier Bills + Non-supplier Payments + Daily Kharch). NOT just daily kharch.
- **Profit Reports**: Gross/Net profit using corrected engine. Reconciliation view proves challan exclusion.
- **Daily Kharch**: Renamed from "Expenses" — for fuel/travel/petty cash entries only.

## Auth (No Passwords)
- Signup: name + phone → 4-digit code. Login: code + phone.

## Accounts
- Sharma Construction: 1234 / 9876543210
- Kkt Constructions: 8589 / 7004186276
