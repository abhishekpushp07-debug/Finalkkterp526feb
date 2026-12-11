# 04 — Number ka milaan (Report check)

> Yeh file `backend/tools/owner_app_guide.py --live` se banti hai: test companies me pipeline ka `GET /api/owner-app/v1/check`. 01 Dec 2026.

Har line me do number: pipeline wala aur website wala (ya ek level ka jod aur us ke upar wala number). Dono paisa-paisa barabar hon to OK.

## Test company: Test company A (Owner)

Poora nateeja: **sab OK**

### Current Status (`current-status`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Current Status: pipeline = website | -167068.83 | -167068.83 | OK |
| Total Expense: pipeline = website | 168218.83 | 168218.83 | OK |
| Recognised Income: pipeline = website (recognised govt revenue + income from source) | 1150.0 | 1150.0 | OK |
| Site cards on the pipeline = site cards on the website | 4 | 4 | OK |
| Active sites status + Inactive sites status = Company status | -167068.83 | -167068.83 | OK |
| Bill Value: every site card added = company card | 150000.0 | 150000.0 | OK |
| Gross Received: every site card added = company card | 1000.0 | 1000.0 | OK |
| Cheque Received: every site card added = company card | 970.0 | 970.0 | OK |
| Bill Value: entries behind the tab = the tab | 150000.0 | 150000.0 | OK |

### Total Party Dues (`total-party-dues`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Dues: pipeline = website | 197750.36 | 197750.36 | OK |
| Advance: pipeline = website | 0.0 | 0.0 | OK |
| Total Dues: party types added = card | 197750.36 | 197750.36 | OK |
| Advance: party types added = card | 0.0 | 0.0 | OK |
| Total Dues: every individual in DUE added = card | 197750.36 | 197750.36 | OK |
| Advance: every individual in ADVANCE added = card | 0 | 0.0 | OK |
| Lenders: principal due + interest due + other due = their dues | 76476.86 | 76476.86 | OK |
| Total Dues: card = Dues & Advance Book | 197750.36 | 197750.36 | OK |
| Advance: card = Dues & Advance Book | 0.0 | 0.0 | OK |

### Company Insights (`company-insights`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cards on the pipeline = cards on the website | 46 | 46 | OK |
| Every card: pipeline = website | 46 | 46 | OK |
| Gross Govt Receipt: popup total = card | 1000.0 | 1000.0 | OK |
| Total Payments: popup total = card | -1150.07 | -1150.07 | OK |
| P2 Commission: popup total = card | 15308.64 | 15308.64 | OK |
| Concurrent Supplier Report: grand total = website | 120000.0 | 120000.0 | OK |
| Concurrent Party: grand total = website | -197750.36 | -197750.36 | OK |
| Aggregate All Expense: total = card | 172097.04 | 172097.04 | OK |
| Aggregate All Expense: heads added = total | 172097.04 | 172097.04 | OK |

### Universal Report (paanchon books) (`universal-report`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Books: pipeline = website | 5 | 5 | OK |
| Chapters: pipeline = website | 14 | 14 | OK |
| Chapters of every book added: pipeline = website | 40 | 40 | OK |
| Saved views: pipeline = website | 0 | 0 | OK |
| Monthly books kept: pipeline = website | 0 | 0 | OK |

### Dues & Advance Book (`dues-advance-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Kul Dues: pipeline = website | 197750.36 | 197750.36 | OK |
| Kul Advance: pipeline = website | 0.0 | 0.0 | OK |
| Kul Dues: types added = Saar | 197750.36 | 197750.36 | OK |
| Kul Advance: types added = Saar | 0.0 | 0.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 197750.36 | 197750.36 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 0 | 0.0 | OK |
| Individuals: every site line added = his line | -197750.36 | -197750.36 | OK |

### Bank Book (`bank-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing balance: pipeline = website | 339799.93 | 339799.93 | OK |
| Money in: pipeline = website | 81620.07 | 81620.07 | OK |
| Money out: pipeline = website | 41820.14 | 41820.14 | OK |
| Opening + Money in − Money out = Closing | 339799.93 | 339799.93 | OK |
| Money in: every entry added (opening lines apart) = tile | 81620.07 | 81620.07 | OK |
| Money in: table footer = every line of the website's table added | 381620.07 | 381620.07 | OK |
| Money out: every entry added = tile | 41820.14 | 41820.14 | OK |

### Loan & Interest (`loan-interest`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Interest earned (cost): pipeline = website | 3956.86 | 3956.86 | OK |
| Interest cash paid: pipeline = website | 3630.0 | 3630.0 | OK |
| Closing principal: pipeline = website | 75800.0 | 75800.0 | OK |
| Loans on this page: pipeline = website | 3 | 3 | OK |
| Interest earned (cost): every loan on the page added = tile | 3956.86 | 3956.86 | OK |
| Closing principal: every loan on the page added = tile | 75800.0 | 75800.0 | OK |

### Site Cost (`site-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| External bill purchase cost: pipeline = website | 120000.0 | 120000.0 | OK |
| Closing stock value: pipeline = website | 145200.0 | 145200.0 | OK |
| Fuel allocation: pipeline = website | 0 | 0 | OK |
| Net fuel litres: pipeline = website | 0 | 0 | OK |

### Cash Day Book (`cash-day-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cash aaya: pipeline = website | 1000.5 | 1000.5 | OK |
| Cash gaya: pipeline = website | 180.0 | 180.0 | OK |
| Net cash: pipeline = website | 820.5 | 820.5 | OK |
| Cash aaya: sites added = tile | 1000.5 | 1000.5 | OK |
| Cash gaya: sites added = tile | 180.0 | 180.0 | OK |
| Net cash = Cash aaya − Cash gaya | 820.5 | 820.5 | OK |

### Audit (CA) (`audit-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Money paid (in Audit): pipeline = website | 42645.75 | 42645.75 | OK |
| Money received (in Audit): pipeline = website | 51120.0 | 51120.0 | OK |
| Bills with GST: pipeline = website | 0.0 | 0.0 | OK |
| Salary and staff advance: section line = the section's own total | 1750.08 | 1750.08 | OK |
| Salary and staff advance: entries counted = section line | 13 | 13 | OK |

### Individual ledger (har type) (`ledger`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Debits (Dr): pipeline = website | 114332.21 | 114332.21 | OK |
| Credits (Cr): pipeline = website | 38850.0 | 38850.0 | OK |
| Closing Balance: pipeline = website | 75482.21 | 75482.21 | OK |
| Opening + Debits − Credits = Closing | 75482.21 | 75482.21 | OK |
| Debits: every entry added = card | 114332.21 | 114332.21 | OK |
| Credits: every entry added = card | 38850.0 | 38850.0 | OK |

### Lender Statements (monthly) (`lender-statements`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing owed: pipeline = website | 76456.33 | 76456.33 | OK |
| Opening owed: pipeline = website | 75840.55 | 75840.55 | OK |
| Closing owed: loans added = total | 76456.33 | 76456.33 | OK |
| Interest this month: loans added = total | 615.78 | 615.78 | OK |

### P2 Deal Summary (`p2.deal-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Deals: pipeline = website | 3 | 3 | OK |
| Total Bill: pipeline = website | 35345.67 | 35345.67 | OK |
| Total Commission: pipeline = website | 15308.64 | 15308.64 | OK |
| Net Receivable: pipeline = website | 17037.03 | 17037.03 | OK |
| Received: pipeline = website | 17037.03 | 17037.03 | OK |
| Pending: pipeline = website | 0.0 | 0.0 | OK |
| Total Bill: every line added = tile | 35345.67 | 35345.67 | OK |
| Received: every line added = tile | 17037.03 | 17037.03 | OK |
| Pending: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 3 | 3 | OK |

### P2 Pending (Outstanding) (`p2.pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Open Deals: pipeline = website | 0 | 0 | OK |
| Total Pending: pipeline = website | 0.0 | 0.0 | OK |
| Excess Collection: pipeline = website | 0.0 | 0.0 | OK |
| Oldest Days: pipeline = website | 0 | 0 | OK |
| Total Pending: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 0 | 0 | OK |

### P2 Receipts Register (`p2.receipts`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Received: pipeline = website | 17037.03 | 17037.03 | OK |
| Receipt Count: pipeline = website | 5 | 5 | OK |
| Largest Receipt: pipeline = website | 7036.53 | 7036.53 | OK |
| Cash Received: pipeline = website | 1000.5 | 1000.5 | OK |
| Bank Received: pipeline = website | 12036.53 | 12036.53 | OK |
| UPI Received: pipeline = website | 4000.0 | 4000.0 | OK |
| Total Received: every line added = tile | 17037.03 | 17037.03 | OK |
| Records: pipeline = website | 5 | 5 | OK |

### P2 Commission Cost (`p2.commission-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Commission Period: pipeline = website | 15308.64 | 15308.64 | OK |
| Commission YTD: pipeline = website | 15308.64 | 15308.64 | OK |
| Origin Weighted Rate %: pipeline = website | 44.73 | 44.73 | OK |
| Records: pipeline = website | 4 | 4 | OK |

### P2 Party Statement (`p2.party-statement`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Records: pipeline = website | 0 | 0 | OK |

### PC Register (`pc.register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| PC total = Cash + Cash nahi | 0.0 | 0.0 | OK |
| PC total: register lines (not rejected) added = total | 0 | 0.0 | OK |
| PC total: sites added = total | 0 | 0.0 | OK |
| PC total: officers added = total | 0 | 0.0 | OK |

### Site-wise PC (`pc.site-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 0 | 0.0 | OK |
| Lines: pipeline = website | 0 | 0 | OK |
| PC total: every line on the pipeline added = total | 0 | 0.0 | OK |
| Entries: every line added = entries (rejected apart) | 0 | 0 | OK |

### Officer-wise PC (`pc.officer-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 0 | 0.0 | OK |
| Lines: pipeline = website | 0 | 0 | OK |
| PC total: every line on the pipeline added = total | 0 | 0.0 | OK |
| Entries: every line added = entries (rejected apart) | 0 | 0 | OK |

### PC Summary (`pc.summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Site × Mahina: footer total = PC total | 0 | 0.0 | OK |
| Site × Mahina: every site added = PC total | 0 | 0.0 | OK |
| Site × Mahina: every month added = PC total | 0 | 0.0 | OK |
| Cash vs Cash nahi: both added = PC total | 0 | 0.0 | OK |

### TDS Register (`tds-register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Individual TDS cut: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS cut = From bills + From payments + From salary | 0.0 | 0.0 | OK |
| To deposit = Before this period + cut − deposited | 0.0 | 0.0 | OK |
| Individual TDS cut: every individual added = tile | 0 | 0.0 | OK |
| To deposit: every individual added = tile | 0 | 0.0 | OK |
| Govt TDS: every receipt added = tile | 0 | 0.0 | OK |
| All individuals: table footer = tile | 0 | 0.0 | OK |
| All individuals: lines on the pipeline = lines on the website | 0 | 0 | OK |

### Salary TDS — Govt ko dena baaki (`salary-tds-pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Salary TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS to deposit: every slip added = total | 0 | 0.0 | OK |
| Slips: pipeline = website | 0 | 0 | OK |

### Tax Summary (GST + TDS) (`tax-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| GST on purchases: pipeline = website | 0.0 | 0.0 | OK |
| Taxable purchases: pipeline = website | 120000.0 | 120000.0 | OK |
| Purchase bills: pipeline = website | 1 | 1 | OK |
| Individual TDS withheld on bills: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS still to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Opening Individual TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS cut on slips: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS still to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Opening Salary TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt GST to recover: pipeline = website | 20.0 | 20.0 | OK |
| Govt other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt deductions expensed: pipeline = website | 30.0 | 30.0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| GST on purchases: every bill added = tile | 0.0 | 0.0 | OK |
| Purchase bills: lines = tile | 1 | 1 | OK |
| GST on purchase bills: lines on the pipeline = lines on the website | 1 | 1 | OK |
| Party withholding / remittance / retention events: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Govt receipt deductions & settlements: lines on the pipeline = lines on the website | 4 | 4 | OK |

### Employee Tracking · Roz ki report (`employee-tracking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 3 | 3 | OK |
| Employees in the table = website | 3 | 3 | OK |
| Entries banayi: pipeline = every employee of the website added | 0 | 0 | OK |
| Galtiyan pakdi: pipeline = every employee of the website added | 0 | 0 | OK |
| Kul kaam ka samay: pipeline = every employee of the website added | 0m | 0m | OK |

### Employee Tracking · Sab employees (`employee-tracking.team`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 3 | 3 | OK |
| Laal din: pipeline = website | 15 | 15 | OK |
| Laal din: every employee added = total | 15 | 15 | OK |
| Checking decisions: pipeline = website | 0 | 0 | OK |
| Employees in the table = website | 3 | 3 | OK |

### Employee Tracking · Monday report (`employee-tracking.weekly`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 3 | 3 | OK |
| Laal din: pipeline = website | 18 | 18 | OK |
| Laal din: every employee added = total | 18 | 18 | OK |
| Checked entry badli: pipeline = website | 0 | 0 | OK |

### Employee Tracking · Mera samay (`employee-tracking.me`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Not tracked on the website = one line on the pipeline, no figure | 1 | 1 | OK |

### Employee Tracking · Mahine ka score (`employee-tracking.score`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 3 | 3 | OK |
| Employee pages = employees | 3 | 3 | OK |

### Global history (`global-history`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Changes on the first page: pipeline = website | 25 | 25 | OK |
| Changes: the same ones, in the same order (changes saved between the two reads apart) | 25 | 25 | OK |
| Change pages = changes | 25 | 25 | OK |
| Secret fields written in full (must be 0) | 0 | 0 | OK |

### Checking dashboard (sirf dekhna) (`checking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Unchecked: pipeline = website | 45 | 45 | OK |
| All Pending: pipeline = website | 45 | 45 | OK |
| 2nd Opinion: pipeline = website | 0 | 0 | OK |
| Type-wise: every type added = website | 45 | 45 | OK |
| List (All Pending): entries on the pipeline = website | 45 | 45 | OK |

## Test company: Test company B (Owner)

Poora nateeja: **sab OK**

### Current Status (`current-status`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Current Status: pipeline = website | 0 | 0 | OK |
| Total Expense: pipeline = website | 0 | 0 | OK |
| Recognised Income: pipeline = website (recognised govt revenue + income from source) | 0 | 0 | OK |
| Site cards on the pipeline = site cards on the website | 3 | 3 | OK |
| Active sites status + Inactive sites status = Company status | 0.0 | 0.0 | OK |
| Bill Value: every site card added = company card | 0 | 0 | OK |
| Gross Received: every site card added = company card | 0 | 0 | OK |
| Cheque Received: every site card added = company card | 0 | 0 | OK |
| Bill Value: entries behind the tab = the tab | 0.0 | 0 | OK |

### Total Party Dues (`total-party-dues`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Dues: pipeline = website | 240142.46 | 240142.46 | OK |
| Advance: pipeline = website | 0.0 | 0.0 | OK |
| Total Dues: party types added = card | 240142.46 | 240142.46 | OK |
| Advance: party types added = card | 0.0 | 0.0 | OK |
| Total Dues: every individual in DUE added = card | 240142.46 | 240142.46 | OK |
| Advance: every individual in ADVANCE added = card | 0 | 0.0 | OK |
| Lenders: principal due + interest due + other due = their dues | 76942.46 | 76942.46 | OK |
| Total Dues: card = Dues & Advance Book | 240142.46 | 240142.46 | OK |
| Advance: card = Dues & Advance Book | 0.0 | 0.0 | OK |

### Company Insights (`company-insights`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cards on the pipeline = cards on the website | 44 | 44 | OK |
| Every card: pipeline = website | 44 | 44 | OK |
| Gross Govt Receipt: popup total = card | 0 | 0 | OK |
| Total Payments: popup total = card | 0 | 0 | OK |
| P2 Commission: popup total = card | 0 | 0 | OK |
| Concurrent Supplier Report: grand total = website | 0 | 0.0 | OK |
| Concurrent Party: grand total = website | -240142.46 | -240142.46 | OK |
| Aggregate All Expense: total = card | 0 | 0.0 | OK |
| Aggregate All Expense: heads added = total | 0 | 0 | OK |

### Universal Report (paanchon books) (`universal-report`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Books: pipeline = website | 5 | 5 | OK |
| Chapters: pipeline = website | 14 | 14 | OK |
| Chapters of every book added: pipeline = website | 40 | 40 | OK |
| Saved views: pipeline = website | 0 | 0 | OK |
| Monthly books kept: pipeline = website | 0 | 0 | OK |

### Dues & Advance Book (`dues-advance-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Kul Dues: pipeline = website | 240142.46 | 240142.46 | OK |
| Kul Advance: pipeline = website | 0.0 | 0.0 | OK |
| Kul Dues: types added = Saar | 240142.46 | 240142.46 | OK |
| Kul Advance: types added = Saar | 0.0 | 0.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 240142.46 | 240142.46 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 0 | 0.0 | OK |
| Individuals: every site line added = his line | -240142.46 | -240142.46 | OK |

### Bank Book (`bank-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing balance: pipeline = website | 639100.0 | 639100.0 | OK |
| Money in: pipeline = website | 302500.0 | 302500.0 | OK |
| Money out: pipeline = website | 163400.0 | 163400.0 | OK |
| Opening + Money in − Money out = Closing | 639100.0 | 639100.0 | OK |
| Money in: every entry added (opening lines apart) = tile | 302500.0 | 302500.0 | OK |
| Money in: table footer = every line of the website's table added | 302500.0 | 302500.0 | OK |
| Money out: every entry added = tile | 163400.0 | 163400.0 | OK |

### Loan & Interest (`loan-interest`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Interest earned (cost): pipeline = website | 0.0 | 0.0 | OK |
| Interest cash paid: pipeline = website | 0.0 | 0.0 | OK |
| Closing principal: pipeline = website | 0.0 | 0.0 | OK |
| Loans on this page: pipeline = website | 0 | 0 | OK |
| Interest earned (cost): every loan on the page added = tile | 0 | 0.0 | OK |
| Closing principal: every loan on the page added = tile | 0 | 0.0 | OK |

### Site Cost (`site-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| External bill purchase cost: pipeline = website | 0 | 0 | OK |
| Closing stock value: pipeline = website | 0 | 0 | OK |
| Fuel allocation: pipeline = website | 0 | 0 | OK |
| Net fuel litres: pipeline = website | 0 | 0 | OK |

### Cash Day Book (`cash-day-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cash aaya: pipeline = website | 0.0 | 0.0 | OK |
| Cash gaya: pipeline = website | 0.0 | 0.0 | OK |
| Net cash: pipeline = website | 0.0 | 0.0 | OK |
| Cash aaya: sites added = tile | 0.0 | 0.0 | OK |
| Cash gaya: sites added = tile | 0.0 | 0.0 | OK |
| Net cash = Cash aaya − Cash gaya | 0.0 | 0.0 | OK |

### Audit (CA) (`audit-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Money paid (in Audit): pipeline = website | 0.0 | 0.0 | OK |
| Money received (in Audit): pipeline = website | 0.0 | 0.0 | OK |
| Bills with GST: pipeline = website | 0.0 | 0.0 | OK |

### Individual ledger (har type) (`ledger`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Debits (Dr): pipeline = website | 88200.0 | 88200.0 | OK |
| Credits (Cr): pipeline = website | 23000.0 | 23000.0 | OK |
| Closing Balance: pipeline = website | 65200.0 | 65200.0 | OK |
| Opening + Debits − Credits = Closing | 65200.0 | 65200.0 | OK |
| Debits: every entry added = card | 88200.0 | 88200.0 | OK |
| Credits: every entry added = card | 23000.0 | 23000.0 | OK |

### Lender Statements (monthly) (`lender-statements`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing owed: pipeline = website | 0.0 | 0.0 | OK |
| Opening owed: pipeline = website | 0.0 | 0.0 | OK |
| Closing owed: loans added = total | 0 | 0.0 | OK |
| Interest this month: loans added = total | 0 | 0.0 | OK |

### P2 Deal Summary (`p2.deal-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Deals: pipeline = website | 1 | 1 | OK |
| Total Bill: pipeline = website | 20000.0 | 20000.0 | OK |
| Total Commission: pipeline = website | 15000.0 | 15000.0 | OK |
| Net Receivable: pipeline = website | 5000.0 | 5000.0 | OK |
| Received: pipeline = website | 5000.0 | 5000.0 | OK |
| Pending: pipeline = website | 0.0 | 0.0 | OK |
| Total Bill: every line added = tile | 20000.0 | 20000.0 | OK |
| Received: every line added = tile | 5000.0 | 5000.0 | OK |
| Pending: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 1 | 1 | OK |

### P2 Pending (Outstanding) (`p2.pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Open Deals: pipeline = website | 0 | 0 | OK |
| Total Pending: pipeline = website | 0.0 | 0.0 | OK |
| Excess Collection: pipeline = website | 0.0 | 0.0 | OK |
| Oldest Days: pipeline = website | 0 | 0 | OK |
| Total Pending: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 0 | 0 | OK |

### P2 Receipts Register (`p2.receipts`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Received: pipeline = website | 5000.0 | 5000.0 | OK |
| Receipt Count: pipeline = website | 1 | 1 | OK |
| Largest Receipt: pipeline = website | 5000.0 | 5000.0 | OK |
| Cash Received: pipeline = website | 0.0 | 0.0 | OK |
| Bank Received: pipeline = website | 5000.0 | 5000.0 | OK |
| UPI Received: pipeline = website | 0.0 | 0.0 | OK |
| Total Received: every line added = tile | 5000.0 | 5000.0 | OK |
| Records: pipeline = website | 1 | 1 | OK |

### P2 Commission Cost (`p2.commission-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Commission Period: pipeline = website | 15000.0 | 15000.0 | OK |
| Commission YTD: pipeline = website | 0.0 | 0.0 | OK |
| Origin Weighted Rate %: pipeline = website | 75.0 | 75.0 | OK |
| Records: pipeline = website | 1 | 1 | OK |

### P2 Party Statement (`p2.party-statement`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Records: pipeline = website | 0 | 0 | OK |

### PC Register (`pc.register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| PC total = Cash + Cash nahi | 0.0 | 0.0 | OK |
| PC total: register lines (not rejected) added = total | 0 | 0.0 | OK |
| PC total: sites added = total | 0 | 0.0 | OK |
| PC total: officers added = total | 0 | 0.0 | OK |

### Site-wise PC (`pc.site-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 0 | 0.0 | OK |
| Lines: pipeline = website | 0 | 0 | OK |
| PC total: every line on the pipeline added = total | 0 | 0.0 | OK |
| Entries: every line added = entries (rejected apart) | 0 | 0 | OK |

### Officer-wise PC (`pc.officer-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 0 | 0.0 | OK |
| Lines: pipeline = website | 0 | 0 | OK |
| PC total: every line on the pipeline added = total | 0 | 0.0 | OK |
| Entries: every line added = entries (rejected apart) | 0 | 0 | OK |

### PC Summary (`pc.summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Site × Mahina: footer total = PC total | 0 | 0.0 | OK |
| Site × Mahina: every site added = PC total | 0 | 0.0 | OK |
| Site × Mahina: every month added = PC total | 0 | 0.0 | OK |
| Cash vs Cash nahi: both added = PC total | 0 | 0.0 | OK |

### TDS Register (`tds-register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Individual TDS cut: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS cut = From bills + From payments + From salary | 0.0 | 0.0 | OK |
| To deposit = Before this period + cut − deposited | 0.0 | 0.0 | OK |
| Individual TDS cut: every individual added = tile | 0 | 0.0 | OK |
| To deposit: every individual added = tile | 0 | 0.0 | OK |
| Govt TDS: every receipt added = tile | 0 | 0.0 | OK |
| All individuals: table footer = tile | 0 | 0.0 | OK |
| All individuals: lines on the pipeline = lines on the website | 0 | 0 | OK |

### Salary TDS — Govt ko dena baaki (`salary-tds-pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Salary TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS to deposit: every slip added = total | 0 | 0.0 | OK |
| Slips: pipeline = website | 0 | 0 | OK |

### Tax Summary (GST + TDS) (`tax-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| GST on purchases: pipeline = website | 0.0 | 0.0 | OK |
| Taxable purchases: pipeline = website | 0.0 | 0.0 | OK |
| Purchase bills: pipeline = website | 0 | 0 | OK |
| Individual TDS withheld on bills: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS still to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Opening Individual TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS cut on slips: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS still to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Opening Salary TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt GST to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt deductions expensed: pipeline = website | 0.0 | 0.0 | OK |
| Needs review: pipeline = website | 1 | 1 | OK |
| GST on purchases: every bill added = tile | 0 | 0.0 | OK |
| Purchase bills: lines = tile | 0 | 0 | OK |
| GST on purchase bills: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Party withholding / remittance / retention events: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Govt receipt deductions & settlements: lines on the pipeline = lines on the website | 0 | 0 | OK |

### Employee Tracking · Roz ki report (`employee-tracking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 8 | 8 | OK |
| Employees in the table = website | 8 | 8 | OK |
| Entries banayi: pipeline = every employee of the website added | 0 | 0 | OK |
| Galtiyan pakdi: pipeline = every employee of the website added | 0 | 0 | OK |
| Kul kaam ka samay: pipeline = every employee of the website added | 0m | 0m | OK |

### Employee Tracking · Sab employees (`employee-tracking.team`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 8 | 8 | OK |
| Laal din: pipeline = website | 40 | 40 | OK |
| Laal din: every employee added = total | 40 | 40 | OK |
| Checking decisions: pipeline = website | 0 | 0 | OK |
| Employees in the table = website | 8 | 8 | OK |

### Employee Tracking · Monday report (`employee-tracking.weekly`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 8 | 8 | OK |
| Laal din: pipeline = website | 48 | 48 | OK |
| Laal din: every employee added = total | 48 | 48 | OK |
| Checked entry badli: pipeline = website | 0 | 0 | OK |

### Employee Tracking · Mera samay (`employee-tracking.me`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Not tracked on the website = one line on the pipeline, no figure | 1 | 1 | OK |

### Employee Tracking · Mahine ka score (`employee-tracking.score`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 8 | 8 | OK |
| Employee pages = employees | 8 | 8 | OK |

### Global history (`global-history`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Changes on the first page: pipeline = website | 25 | 25 | OK |
| Changes: the same ones, in the same order (changes saved between the two reads apart) | 25 | 25 | OK |
| Change pages = changes | 25 | 25 | OK |
| Secret fields written in full (must be 0) | 0 | 0 | OK |

### Checking dashboard (sirf dekhna) (`checking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Unchecked: pipeline = website | 20 | 20 | OK |
| All Pending: pipeline = website | 20 | 20 | OK |
| 2nd Opinion: pipeline = website | 0 | 0 | OK |
| Type-wise: every type added = website | 20 | 20 | OK |
| List (All Pending): entries on the pipeline = website | 20 | 20 | OK |

## Test company: Test company C, badi (Owner)

Poora nateeja: **sab OK**

### Current Status (`current-status`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Current Status: pipeline = website | -10262121.66 | -10262121.66 | OK |
| Total Expense: pipeline = website | 10313795.66 | 10313795.66 | OK |
| Recognised Income: pipeline = website (recognised govt revenue + income from source) | 51674.0 | 51674.0 | OK |
| Site cards on the pipeline = site cards on the website | 7 | 7 | OK |
| Active sites status + Inactive sites status = Company status | -10262121.66 | -10262121.66 | OK |
| Bill Value: every site card added = company card | 6284016.35 | 6284016.35 | OK |
| Gross Received: every site card added = company card | 16000.0 | 16000.0 | OK |
| Cheque Received: every site card added = company card | 14800.0 | 14800.0 | OK |
| Bill Value: entries behind the tab = the tab | 6284016.35 | 6284016.35 | OK |

### Total Party Dues (`total-party-dues`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Dues: pipeline = website | 5396839.34 | 5396839.34 | OK |
| Advance: pipeline = website | 788788.0 | 788788.0 | OK |
| Total Dues: party types added = card | 5396839.34 | 5396839.34 | OK |
| Advance: party types added = card | 788788.0 | 788788.0 | OK |
| Total Dues: every individual in DUE added = card | 5396839.34 | 5396839.34 | OK |
| Advance: every individual in ADVANCE added = card | 788788.0 | 788788.0 | OK |
| Total Dues: card = Dues & Advance Book | 5396839.34 | 5396839.34 | OK |
| Advance: card = Dues & Advance Book | 788788.0 | 788788.0 | OK |

### Company Insights (`company-insights`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cards on the pipeline = cards on the website | 48 | 48 | OK |
| Every card: pipeline = website | 48 | 48 | OK |
| Gross Govt Receipt: popup total = card | 16000.0 | 16000.0 | OK |
| Total Payments: popup total = card | 4769785.5 | 4769785.5 | OK |
| P2 Commission: popup total = card | 5580.0 | 5580.0 | OK |
| Concurrent Supplier Report: grand total = website | 6495661.4 | 6495661.4 | OK |
| Concurrent Party: grand total = website | -4608051.34 | -4608051.34 | OK |
| Aggregate All Expense: total = card | 10313795.66 | 10313795.66 | OK |
| Aggregate All Expense: heads added = total | 10313795.66 | 10313795.66 | OK |

### Universal Report (paanchon books) (`universal-report`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Books: pipeline = website | 5 | 5 | OK |
| Chapters: pipeline = website | 14 | 14 | OK |
| Chapters of every book added: pipeline = website | 40 | 40 | OK |
| Saved views: pipeline = website | 0 | 0 | OK |
| Monthly books kept: pipeline = website | 1 | 1 | OK |

### Dues & Advance Book (`dues-advance-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Kul Dues: pipeline = website | 5396839.34 | 5396839.34 | OK |
| Kul Advance: pipeline = website | 788788.0 | 788788.0 | OK |
| Kul Dues: types added = Saar | 5396839.34 | 5396839.34 | OK |
| Kul Advance: types added = Saar | 788788.0 | 788788.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 5396839.34 | 5396839.34 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 788788.0 | 788788.0 | OK |
| Individuals: every site line added = his line | -4608051.34 | -4608051.34 | OK |

### Bank Book (`bank-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing balance: pipeline = website | -6671734.0 | -6671734.0 | OK |
| Money in: pipeline = website | 5211557.5 | 5211557.5 | OK |
| Money out: pipeline = website | 11883291.5 | 11883291.5 | OK |
| Opening + Money in − Money out = Closing | -6671734.0 | -6671734.0 | OK |
| Money in: every entry added (opening lines apart) = tile | 5211557.5 | 5211557.5 | OK |
| Money in: table footer = every line of the website's table added | 5211557.5 | 5211557.5 | OK |
| Money out: every entry added = tile | 11883291.5 | 11883291.5 | OK |

### Loan & Interest (`loan-interest`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Interest earned (cost): pipeline = website | 0.0 | 0.0 | OK |
| Interest cash paid: pipeline = website | 0.0 | 0.0 | OK |
| Closing principal: pipeline = website | 0.0 | 0.0 | OK |
| Loans on this page: pipeline = website | 1 | 1 | OK |
| Interest earned (cost): every loan on the page added = tile | 0 | 0.0 | OK |
| Closing principal: every loan on the page added = tile | 0 | 0.0 | OK |

### Site Cost (`site-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| External bill purchase cost: pipeline = website | 233780.0 | 233780.0 | OK |
| Closing stock value: pipeline = website | 0 | 0 | OK |
| Fuel allocation: pipeline = website | 0 | 0 | OK |
| Net fuel litres: pipeline = website | 0 | 0 | OK |

### Cash Day Book (`cash-day-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cash aaya: pipeline = website | 52300.0 | 52300.0 | OK |
| Cash gaya: pipeline = website | 12300.0 | 12300.0 | OK |
| Net cash: pipeline = website | 40000.0 | 40000.0 | OK |
| Cash aaya: sites added = tile | 52300.0 | 52300.0 | OK |
| Cash gaya: sites added = tile | 12300.0 | 12300.0 | OK |
| Net cash = Cash aaya − Cash gaya | 40000.0 | 40000.0 | OK |

### Audit (CA) (`audit-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Money paid (in Audit): pipeline = website | 7023458.0 | 7023458.0 | OK |
| Money received (in Audit): pipeline = website | 20724.0 | 20724.0 | OK |
| Bills with GST: pipeline = website | 253851.4 | 253851.4 | OK |
| Bills with GST: section line = the section's own total | 253851.4 | 253851.4 | OK |
| Bills with GST: entries counted = section line | 69 | 69 | OK |

### Individual ledger (har type) (`ledger`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Debits (Dr): pipeline = website | 4012.0 | 4012.0 | OK |
| Credits (Cr): pipeline = website | 0.0 | 0.0 | OK |
| Closing Balance: pipeline = website | 4012.0 | 4012.0 | OK |
| Opening + Debits − Credits = Closing | 4012.0 | 4012.0 | OK |
| Debits: every entry added = card | 4012.0 | 4012.0 | OK |
| Credits: every entry added = card | 0 | 0.0 | OK |

### Lender Statements (monthly) (`lender-statements`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing owed: pipeline = website | 0.0 | 0.0 | OK |
| Opening owed: pipeline = website | 0.0 | 0.0 | OK |
| Closing owed: loans added = total | 0.0 | 0.0 | OK |
| Interest this month: loans added = total | 0.0 | 0.0 | OK |

### P2 Deal Summary (`p2.deal-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Deals: pipeline = website | 38 | 38 | OK |
| Total Bill: pipeline = website | 390000.0 | 390000.0 | OK |
| Total Commission: pipeline = website | 5580.0 | 5580.0 | OK |
| Net Receivable: pipeline = website | 237420.0 | 237420.0 | OK |
| Received: pipeline = website | 98000.0 | 98000.0 | OK |
| Pending: pipeline = website | 139420.0 | 139420.0 | OK |
| Total Bill: every line added = tile | 390000.0 | 390000.0 | OK |
| Received: every line added = tile | 98000.0 | 98000.0 | OK |
| Pending: every line added = tile | 139420.0 | 139420.0 | OK |
| Records: pipeline = website | 38 | 38 | OK |

### P2 Pending (Outstanding) (`p2.pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Open Deals: pipeline = website | 19 | 19 | OK |
| Total Pending: pipeline = website | 139420.0 | 139420.0 | OK |
| Excess Collection: pipeline = website | 0.0 | 0.0 | OK |
| Oldest Days: pipeline = website | 3 | 3 | OK |
| Total Pending: every line added = tile | 139420.0 | 139420.0 | OK |
| Records: pipeline = website | 19 | 19 | OK |

### P2 Receipts Register (`p2.receipts`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Received: pipeline = website | 98000.0 | 98000.0 | OK |
| Receipt Count: pipeline = website | 86 | 86 | OK |
| Largest Receipt: pipeline = website | 20000.0 | 20000.0 | OK |
| Cash Received: pipeline = website | 10000.0 | 10000.0 | OK |
| Bank Received: pipeline = website | 61000.0 | 61000.0 | OK |
| UPI Received: pipeline = website | 27000.0 | 27000.0 | OK |
| Total Received: every line added = tile | 98000.0 | 98000.0 | OK |
| Records: pipeline = website | 86 | 86 | OK |

### P2 Commission Cost (`p2.commission-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Commission Period: pipeline = website | 5580.0 | 5580.0 | OK |
| Commission YTD: pipeline = website | 5580.0 | 5580.0 | OK |
| Origin Weighted Rate %: pipeline = website | 3.15 | 3.15 | OK |
| Records: pipeline = website | 57 | 57 | OK |

### P2 Party Statement (`p2.party-statement`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Records: pipeline = website | 0 | 0 | OK |

### PC Register (`pc.register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| PC total = Cash + Cash nahi | 0.0 | 0.0 | OK |
| PC total: register lines (not rejected) added = total | 0 | 0.0 | OK |
| PC total: sites added = total | 0 | 0.0 | OK |
| PC total: officers added = total | 0 | 0.0 | OK |

### Site-wise PC (`pc.site-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 0 | 0.0 | OK |
| Lines: pipeline = website | 0 | 0 | OK |
| PC total: every line on the pipeline added = total | 0 | 0.0 | OK |
| Entries: every line added = entries (rejected apart) | 0 | 0 | OK |

### Officer-wise PC (`pc.officer-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 0 | 0.0 | OK |
| Lines: pipeline = website | 0 | 0 | OK |
| PC total: every line on the pipeline added = total | 0 | 0.0 | OK |
| Entries: every line added = entries (rejected apart) | 0 | 0 | OK |

### PC Summary (`pc.summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 0 | 0.0 | OK |
| Site × Mahina: footer total = PC total | 0 | 0.0 | OK |
| Site × Mahina: every site added = PC total | 0 | 0.0 | OK |
| Site × Mahina: every month added = PC total | 0 | 0.0 | OK |
| Cash vs Cash nahi: both added = PC total | 0 | 0.0 | OK |

### TDS Register (`tds-register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Individual TDS cut: pipeline = website | 137014.87 | 137014.87 | OK |
| Individual TDS deposited: pipeline = website | 57487.0 | 57487.0 | OK |
| Individual TDS to deposit: pipeline = website | 79527.87 | 79527.87 | OK |
| Govt TDS: pipeline = website | 310.0 | 310.0 | OK |
| Individual TDS cut = From bills + From payments + From salary | 137014.87 | 137014.87 | OK |
| To deposit = Before this period + cut − deposited | 79527.87 | 79527.87 | OK |
| Individual TDS cut: every individual added = tile | 137014.87 | 137014.87 | OK |
| To deposit: every individual added = tile | 79527.87 | 79527.87 | OK |
| Govt TDS: every receipt added = tile | 310.0 | 310.0 | OK |
| All individuals: table footer = tile | 137014.87 | 137014.87 | OK |
| All individuals: lines on the pipeline = lines on the website | 180 | 180 | OK |

### Salary TDS — Govt ko dena baaki (`salary-tds-pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Salary TDS to deposit: pipeline = website | 79111.87 | 79111.87 | OK |
| Salary TDS to deposit: every slip added = total | 79111.87 | 79111.87 | OK |
| Slips: pipeline = website | 94 | 94 | OK |

### Tax Summary (GST + TDS) (`tax-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| GST on purchases: pipeline = website | 5804.8 | 5804.8 | OK |
| Taxable purchases: pipeline = website | 6489766.6 | 6489766.6 | OK |
| Purchase bills: pipeline = website | 223 | 223 | OK |
| Individual TDS withheld on bills: pipeline = website | 2616.0 | 2616.0 | OK |
| Individual TDS deposited: pipeline = website | 2200.0 | 2200.0 | OK |
| Individual TDS still to deposit: pipeline = website | 416.0 | 416.0 | OK |
| Opening Individual TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS cut on slips: pipeline = website | 83111.87 | 83111.87 | OK |
| Salary TDS deposited: pipeline = website | 4000.0 | 4000.0 | OK |
| Salary TDS still to deposit: pipeline = website | 79111.87 | 79111.87 | OK |
| Opening Salary TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt GST to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt deductions expensed: pipeline = website | 950.0 | 950.0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| GST on purchases: every bill added = tile | 5804.8 | 5804.8 | OK |
| Purchase bills: lines = tile | 223 | 223 | OK |
| GST on purchase bills: lines on the pipeline = lines on the website | 223 | 223 | OK |
| Party withholding / remittance / retention events: lines on the pipeline = lines on the website | 28 | 28 | OK |
| Govt receipt deductions & settlements: lines on the pipeline = lines on the website | 27 | 27 | OK |

### Employee Tracking · Roz ki report (`employee-tracking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 2 | 2 | OK |
| Employees in the table = website | 2 | 2 | OK |
| Entries banayi: pipeline = every employee of the website added | 0 | 0 | OK |
| Galtiyan pakdi: pipeline = every employee of the website added | 0 | 0 | OK |
| Kul kaam ka samay: pipeline = every employee of the website added | 0m | 0m | OK |

### Employee Tracking · Sab employees (`employee-tracking.team`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 2 | 2 | OK |
| Laal din: pipeline = website | 10 | 10 | OK |
| Laal din: every employee added = total | 10 | 10 | OK |
| Checking decisions: pipeline = website | 309 | 309 | OK |
| Employees in the table = website | 2 | 2 | OK |

### Employee Tracking · Monday report (`employee-tracking.weekly`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 2 | 2 | OK |
| Laal din: pipeline = website | 12 | 12 | OK |
| Laal din: every employee added = total | 12 | 12 | OK |
| Checked entry badli: pipeline = website | 0 | 0 | OK |

### Employee Tracking · Mera samay (`employee-tracking.me`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Not tracked on the website = one line on the pipeline, no figure | 1 | 1 | OK |

### Employee Tracking · Mahine ka score (`employee-tracking.score`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 2 | 2 | OK |
| Employee pages = employees | 2 | 2 | OK |

### Global history (`global-history`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Changes on the first page: pipeline = website | 25 | 25 | OK |
| Changes: the same ones, in the same order (changes saved between the two reads apart) | 25 | 25 | OK |
| Change pages = changes | 25 | 25 | OK |
| Secret fields written in full (must be 0) | 0 | 0 | OK |

### Checking dashboard (sirf dekhna) (`checking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Unchecked: pipeline = website | 1562 | 1562 | OK |
| All Pending: pipeline = website | 1368 | 1368 | OK |
| 2nd Opinion: pipeline = website | 8 | 8 | OK |
| Type-wise: every type added = website | 1562 | 1562 | OK |
| List (All Pending): entries on the pipeline = website | 1368 | 1368 | OK |

## Test company: Test company D, wallet + PC (Owner)

Poora nateeja: **sab OK**

### Current Status (`current-status`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Current Status: pipeline = website | -43522.75 | -43522.75 | OK |
| Total Expense: pipeline = website | 44522.75 | 44522.75 | OK |
| Recognised Income: pipeline = website (recognised govt revenue + income from source) | 1000.0 | 1000.0 | OK |
| Site cards on the pipeline = site cards on the website | 2 | 2 | OK |
| Active sites status + Inactive sites status = Company status | -43522.75 | -43522.75 | OK |
| Bill Value: every site card added = company card | 37914.0 | 37914.0 | OK |
| Gross Received: every site card added = company card | 1000.0 | 1000.0 | OK |
| Cheque Received: every site card added = company card | 980.0 | 980.0 | OK |
| Bill Value: entries behind the tab = the tab | 37914.0 | 37914.0 | OK |

### Total Party Dues (`total-party-dues`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Dues: pipeline = website | 55793.97 | 55793.97 | OK |
| Advance: pipeline = website | 2650.0 | 2650.0 | OK |
| Total Dues: party types added = card | 55793.97 | 55793.97 | OK |
| Advance: party types added = card | 2650.0 | 2650.0 | OK |
| Total Dues: every individual in DUE added = card | 55793.97 | 55793.97 | OK |
| Advance: every individual in ADVANCE added = card | 2650.0 | 2650.0 | OK |
| Lenders: principal due + interest due + other due = their dues | 26080.97 | 26080.97 | OK |
| Total Dues: card = Dues & Advance Book | 55793.97 | 55793.97 | OK |
| Advance: card = Dues & Advance Book | 2650.0 | 2650.0 | OK |

### Company Insights (`company-insights`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cards on the pipeline = cards on the website | 48 | 48 | OK |
| Every card: pipeline = website | 48 | 48 | OK |
| Gross Govt Receipt: popup total = card | 1000.0 | 1000.0 | OK |
| Total Payments: popup total = card | 9925.0 | 9925.0 | OK |
| P2 Commission: popup total = card | 0 | 0 | OK |
| Concurrent Supplier Report: grand total = website | 36988.0 | 36988.0 | OK |
| Concurrent Party: grand total = website | -53143.97 | -53143.97 | OK |
| Aggregate All Expense: total = card | 44563.72 | 44563.72 | OK |
| Aggregate All Expense: heads added = total | 44563.72 | 44563.72 | OK |

### Universal Report (paanchon books) (`universal-report`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Books: pipeline = website | 5 | 5 | OK |
| Chapters: pipeline = website | 14 | 14 | OK |
| Chapters of every book added: pipeline = website | 40 | 40 | OK |
| Saved views: pipeline = website | 0 | 0 | OK |
| Monthly books kept: pipeline = website | 0 | 0 | OK |

### Dues & Advance Book (`dues-advance-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Kul Dues: pipeline = website | 55793.97 | 55793.97 | OK |
| Kul Advance: pipeline = website | 2650.0 | 2650.0 | OK |
| Kul Dues: types added = Saar | 55793.97 | 55793.97 | OK |
| Kul Advance: types added = Saar | 2650.0 | 2650.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 55793.97 | 55793.97 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 2650.0 | 2650.0 | OK |
| Individuals: every site line added = his line | -53143.97 | -53143.97 | OK |

### Bank Book (`bank-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing balance: pipeline = website | 513005.0 | 513005.0 | OK |
| Money in: pipeline = website | 17980.0 | 17980.0 | OK |
| Money out: pipeline = website | 4975.0 | 4975.0 | OK |
| Opening + Money in − Money out = Closing | 513005.0 | 513005.0 | OK |
| Money in: every entry added (opening lines apart) = tile | 17980.0 | 17980.0 | OK |
| Money in: table footer = every line of the website's table added | 17980.0 | 17980.0 | OK |
| Money out: every entry added = tile | 4975.0 | 4975.0 | OK |

### Loan & Interest (`loan-interest`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Interest earned (cost): pipeline = website | 40.97 | 40.97 | OK |
| Interest cash paid: pipeline = website | 0.0 | 0.0 | OK |
| Closing principal: pipeline = website | 26040.0 | 26040.0 | OK |
| Loans on this page: pipeline = website | 20 | 20 | OK |
| Interest earned (cost): every loan on the page added = tile | 40.97 | 40.97 | OK |
| Closing principal: every loan on the page added = tile | 26040.0 | 26040.0 | OK |

### Site Cost (`site-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| External bill purchase cost: pipeline = website | 0 | 0 | OK |
| Closing stock value: pipeline = website | 0 | 0 | OK |
| Fuel allocation: pipeline = website | 0 | 0 | OK |
| Net fuel litres: pipeline = website | 0 | 0 | OK |

### Cash Day Book (`cash-day-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cash aaya: pipeline = website | 26439.81 | 26439.81 | OK |
| Cash gaya: pipeline = website | 28288.56 | 28288.56 | OK |
| Net cash: pipeline = website | -1848.75 | -1848.75 | OK |
| Cash aaya: sites added = tile | 26439.81 | 26439.81 | OK |
| Cash gaya: sites added = tile | 28288.56 | 28288.56 | OK |
| Net cash = Cash aaya − Cash gaya | -1848.75 | -1848.75 | OK |

### Audit (CA) (`audit-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Money paid (in Audit): pipeline = website | 7513.0 | 7513.0 | OK |
| Money received (in Audit): pipeline = website | 17980.0 | 17980.0 | OK |
| Bills with GST: pipeline = website | 18054.0 | 18054.0 | OK |
| Bills with GST: section line = the section's own total | 18054.0 | 18054.0 | OK |
| Bills with GST: entries counted = section line | 34 | 34 | OK |

### Individual ledger (har type) (`ledger`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Debits (Dr): pipeline = website | 14602.0 | 14602.0 | OK |
| Credits (Cr): pipeline = website | 497.0 | 497.0 | OK |
| Closing Balance: pipeline = website | 14105.0 | 14105.0 | OK |
| Opening + Debits − Credits = Closing | 14105.0 | 14105.0 | OK |
| Debits: every entry added = card | 14602.0 | 14602.0 | OK |
| Credits: every entry added = card | 497.0 | 497.0 | OK |

### Lender Statements (monthly) (`lender-statements`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing owed: pipeline = website | 26072.39 | 26072.39 | OK |
| Opening owed: pipeline = website | 0.0 | 0.0 | OK |
| Closing owed: loans added = total | 26072.39 | 26072.39 | OK |
| Interest this month: loans added = total | 32.39 | 32.39 | OK |

### P2 Deal Summary (`p2.deal-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Deals: pipeline = website | 0 | 0 | OK |
| Total Bill: pipeline = website | 0.0 | 0.0 | OK |
| Total Commission: pipeline = website | 0.0 | 0.0 | OK |
| Net Receivable: pipeline = website | 0.0 | 0.0 | OK |
| Received: pipeline = website | 0.0 | 0.0 | OK |
| Pending: pipeline = website | 0.0 | 0.0 | OK |
| Total Bill: every line added = tile | 0 | 0.0 | OK |
| Received: every line added = tile | 0 | 0.0 | OK |
| Pending: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 0 | 0 | OK |

### P2 Pending (Outstanding) (`p2.pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Open Deals: pipeline = website | 0 | 0 | OK |
| Total Pending: pipeline = website | 0.0 | 0.0 | OK |
| Excess Collection: pipeline = website | 0.0 | 0.0 | OK |
| Oldest Days: pipeline = website | 0 | 0 | OK |
| Total Pending: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 0 | 0 | OK |

### P2 Receipts Register (`p2.receipts`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Received: pipeline = website | 0.0 | 0.0 | OK |
| Receipt Count: pipeline = website | 0 | 0 | OK |
| Largest Receipt: pipeline = website | 0 | 0 | OK |
| Cash Received: pipeline = website | 0.0 | 0.0 | OK |
| Bank Received: pipeline = website | 0.0 | 0.0 | OK |
| UPI Received: pipeline = website | 0.0 | 0.0 | OK |
| Total Received: every line added = tile | 0 | 0.0 | OK |
| Records: pipeline = website | 0 | 0 | OK |

### P2 Commission Cost (`p2.commission-cost`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Commission Period: pipeline = website | 0.0 | 0.0 | OK |
| Commission YTD: pipeline = website | 0.0 | 0.0 | OK |
| Records: pipeline = website | 0 | 0 | OK |

### P2 Party Statement (`p2.party-statement`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Records: pipeline = website | 0 | 0 | OK |

### PC Register (`pc.register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 4700.75 | 4700.75 | OK |
| PC total = Cash + Cash nahi | 4700.75 | 4700.75 | OK |
| PC total: register lines (not rejected) added = total | 4700.75 | 4700.75 | OK |
| PC total: sites added = total | 4700.75 | 4700.75 | OK |
| PC total: officers added = total | 4700.75 | 4700.75 | OK |

### Site-wise PC (`pc.site-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 4700.75 | 4700.75 | OK |
| Cash: pipeline = website | 4700.75 | 4700.75 | OK |
| Lines: pipeline = website | 2 | 2 | OK |
| PC total: every line on the pipeline added = total | 4700.75 | 4700.75 | OK |
| Entries: every line added = entries (rejected apart) | 137 | 137 | OK |

### Officer-wise PC (`pc.officer-wise`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 4700.75 | 4700.75 | OK |
| Cash: pipeline = website | 4700.75 | 4700.75 | OK |
| Lines: pipeline = website | 8 | 8 | OK |
| PC total: every line on the pipeline added = total | 4700.75 | 4700.75 | OK |
| Entries: every line added = entries (rejected apart) | 137 | 137 | OK |

### PC Summary (`pc.summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| PC total: pipeline = website | 4700.75 | 4700.75 | OK |
| Site × Mahina: footer total = PC total | 4700.75 | 4700.75 | OK |
| Site × Mahina: every site added = PC total | 4700.75 | 4700.75 | OK |
| Site × Mahina: every month added = PC total | 4700.75 | 4700.75 | OK |
| Cash vs Cash nahi: both added = PC total | 4700.75 | 4700.75 | OK |

### TDS Register (`tds-register`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Individual TDS cut: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS: pipeline = website | 20.0 | 20.0 | OK |
| Individual TDS cut = From bills + From payments + From salary | 0.0 | 0.0 | OK |
| To deposit = Before this period + cut − deposited | 0.0 | 0.0 | OK |
| Individual TDS cut: every individual added = tile | 0 | 0.0 | OK |
| To deposit: every individual added = tile | 0 | 0.0 | OK |
| Govt TDS: every receipt added = tile | 20.0 | 20.0 | OK |
| All individuals: table footer = tile | 0 | 0.0 | OK |
| All individuals: lines on the pipeline = lines on the website | 0 | 0 | OK |

### Salary TDS — Govt ko dena baaki (`salary-tds-pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Salary TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS to deposit: every slip added = total | 0 | 0.0 | OK |
| Slips: pipeline = website | 0 | 0 | OK |

### Tax Summary (GST + TDS) (`tax-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| GST on purchases: pipeline = website | 2754.0 | 2754.0 | OK |
| Taxable purchases: pipeline = website | 33660.0 | 33660.0 | OK |
| Purchase bills: pipeline = website | 100 | 100 | OK |
| Individual TDS withheld on bills: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Individual TDS still to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Opening Individual TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS cut on slips: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS still to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Opening Salary TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt GST to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt deductions expensed: pipeline = website | 20.0 | 20.0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| GST on purchases: every bill added = tile | 2754.0 | 2754.0 | OK |
| Purchase bills: lines = tile | 100 | 100 | OK |
| GST on purchase bills: lines on the pipeline = lines on the website | 100 | 100 | OK |
| Party withholding / remittance / retention events: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Govt receipt deductions & settlements: lines on the pipeline = lines on the website | 1 | 1 | OK |

### Employee Tracking · Roz ki report (`employee-tracking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 1 | 1 | OK |
| Employees in the table = website | 1 | 1 | OK |
| Entries banayi: pipeline = every employee of the website added | 0 | 0 | OK |
| Galtiyan pakdi: pipeline = every employee of the website added | 0 | 0 | OK |
| Kul kaam ka samay: pipeline = every employee of the website added | 0m | 0m | OK |

### Employee Tracking · Sab employees (`employee-tracking.team`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 1 | 1 | OK |
| Laal din: pipeline = website | 5 | 5 | OK |
| Laal din: every employee added = total | 5 | 5 | OK |
| Checking decisions: pipeline = website | 5 | 5 | OK |
| Employees in the table = website | 1 | 1 | OK |

### Employee Tracking · Monday report (`employee-tracking.weekly`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 1 | 1 | OK |
| Laal din: pipeline = website | 6 | 6 | OK |
| Laal din: every employee added = total | 6 | 6 | OK |
| Checked entry badli: pipeline = website | 0 | 0 | OK |

### Employee Tracking · Mera samay (`employee-tracking.me`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Not tracked on the website = one line on the pipeline, no figure | 1 | 1 | OK |

### Employee Tracking · Mahine ka score (`employee-tracking.score`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Employees: pipeline = website | 1 | 1 | OK |
| Employee pages = employees | 1 | 1 | OK |

### Global history (`global-history`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Changes on the first page: pipeline = website | 25 | 25 | OK |
| Changes: the same ones, in the same order (changes saved between the two reads apart) | 25 | 25 | OK |
| Change pages = changes | 25 | 25 | OK |
| Secret fields written in full (must be 0) | 0 | 0 | OK |

### Checking dashboard (sirf dekhna) (`checking`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Unchecked: pipeline = website | 430 | 430 | OK |
| All Pending: pipeline = website | 429 | 429 | OK |
| 2nd Opinion: pipeline = website | 1 | 1 | OK |
| Type-wise: every type added = website | 430 | 430 | OK |
| List (All Pending): entries on the pipeline = website | 429 | 429 | OK |

## Universal Report — book-by-book milaan

Universal Report website ka apna book-maker hai; pipeline use bina chhue paas karta hai. Saboot: ek hi book ke har chapter aur har page ka jawab pipeline se aur website se alag-alag maanga gaya aur dono akshar-akshar barabar nikle; PDF aur Excel ki file byte-byte wahi.

| Test company | Book | Chapters | Pages padhe | Farq | PDF (pages · bytes · website jaisi) | Excel (bytes · website jaisi) |
|---|---|---:|---:|---:|---|---|
| Test company C, badi | whole | 14 | 387 | 0 | 449 · 3430329 · haan | 134075 · haan |
| Test company C, badi | finance | 8 | 50 | 0 | 89 · 472680 · haan | 59618 · haan |
| Test company C, badi | site | 6 | 7 | 0 | 34 · 265476 · haan | 28441 · haan |
| Test company C, badi | stock | 6 | 22 | 0 | 41 · 275318 · haan | 26856 · haan |
| Test company C, badi | party | 6 | 308 | 0 | 337 · 2777250 · haan | 85099 · haan |
| Test company A | finance | 8 | 50 | 0 | 75 · 390651 · haan | 36323 · haan |
| Test company A | site | 6 | 4 | 0 | 28 · 232930 · haan | 27686 · haan |

Har filter (book ke `state` ka har field) alag se: estimate website ke barabar, book ne wahi state rakha, har chapter website ke barabar.

| Test company | Filter | Estimate = website | State wahi | Chapters | Farq |
|---|---|---|---|---|---:|
| Test company C, badi | site_ids | haan | haan | status, summary, sites | 0 |
| Test company C, badi | party_types | haan | haan | dues, register | 0 |
| Test company C, badi | party_ids | haan | haan | dues, parties | 0 |
| Test company C, badi | category_ids | haan | haan | stock, items, purchases | 0 |
| Test company C, badi | item_ids | haan | haan | stock, items | 0 |
| Test company C, badi | positions DUE | haan | haan | dues | 0 |
| Test company C, badi | positions ADVANCE+SETTLED | haan | haan | dues | 0 |
| Test company C, badi | due_above | haan | haan | dues | 0 |
| Test company C, badi | unpaid_days | haan | haan | dues | 0 |
| Test company C, badi | dates | haan | haan | status, summary | 0 |
| Test company C, badi | compare month | haan | haan | status, summary | 0 |
| Test company C, badi | compare quarter | haan | haan | summary | 0 |
| Test company C, badi | compare year | haan | haan | summary | 0 |
| Test company C, badi | compare custom | haan | haan | summary | 0 |
| Test company C, badi | unit cr | haan | haan | summary | 0 |
| Test company C, badi | unit lakh | haan | haan | summary | 0 |
| Test company C, badi | unit exact | haan | haan | summary | 0 |
| Test company C, badi | sections + order | haan | haan | checks, summary, status | 0 |
| Test company C, badi | card_site_ids | haan | haan | status | 0 |
| Test company C, badi | include_idle | haan | haan | status, sites | 0 |
| Test company C, badi | everything together | haan | haan | status, summary, dues, register, checks | 0 |
| Test company B | site_ids | haan | haan | status, summary, sites | 0 |
| Test company B | party_types | haan | haan | dues, register | 0 |
| Test company B | party_ids | haan | haan | dues, parties | 0 |
| Test company B | category_ids | haan | haan | stock, items, purchases | 0 |
| Test company B | item_ids | haan | haan | stock, items | 0 |
| Test company B | positions DUE | haan | haan | dues | 0 |
| Test company B | positions ADVANCE+SETTLED | haan | haan | dues | 0 |
| Test company B | due_above | haan | haan | dues | 0 |
| Test company B | unpaid_days | haan | haan | dues | 0 |
| Test company B | dates | haan | haan | status, summary | 0 |
| Test company B | compare month | haan | haan | status, summary | 0 |
| Test company B | compare quarter | haan | haan | summary | 0 |
| Test company B | compare year | haan | haan | summary | 0 |
| Test company B | compare custom | haan | haan | summary | 0 |
| Test company B | unit cr | haan | haan | summary | 0 |
| Test company B | unit lakh | haan | haan | summary | 0 |
| Test company B | unit exact | haan | haan | summary | 0 |
| Test company B | sections + order | haan | haan | checks, summary, status | 0 |
| Test company B | card_site_ids | haan | haan | status | 0 |
| Test company B | include_idle | haan | haan | status, sites | 0 |
| Test company B | everything together | haan | haan | status, summary, dues, register, checks | 0 |

## v4 — naye 13 register

Dono test companies (jahan test likhna mana nahi) me har naye register ka Report check, 11 Dec 2026.

### Test company S (Owner)

#### Bills Register (`register.bills`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Count: pipeline = website | 560 | 560 | OK |
| Total Amount: pipeline = website | 11081582.73 | 11081582.73 | OK |
| Total Amount = every entry added (internal transfers left out, website jaisa) | 11081582.73 | 11081582.73 | OK |
| Entries on the pipeline = entries on the website | 560 | 560 | OK |
| Invoice value: pipeline = website | 11081582.73 | 11081582.73 | OK |
| Paid: pipeline = website | 0 | 0.0 | OK |
| Outstanding: pipeline = website | 11078981.73 | 11078981.73 | OK |
| Payable now: pipeline = website | 11072542.87 | 11072542.87 | OK |
| Retention held: pipeline = website | 6438.86 | 6438.86 | OK |
| Individual TDS: pipeline = website | 2601.0 | 2601.0 | OK |
| GST: pipeline = website | 387799.02 | 387799.02 | OK |
| Bills: pipeline = website | 560 | 560 | OK |
| Unpaid: pipeline = website | 560 | 560 | OK |
| Part paid: pipeline = website | 0 | 0 | OK |
| From challans: pipeline = website | 191 | 191 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |

#### Payments Register (`register.payments`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Count: pipeline = website | 1350 | 1350 | OK |
| Total Amount: pipeline = website | 6764511.58 | 6764511.58 | OK |
| Total Amount = every entry added (internal transfers left out, website jaisa) | 6764511.58 | 6764511.58 | OK |
| Entries on the pipeline = entries on the website | 1350 | 1350 | OK |
| Net paid: pipeline = website | 6764511.58 | 6764511.58 | OK |
| Paid: pipeline = website | 12310957.58 | 12310957.58 | OK |
| Reversed: pipeline = website | -5533567.5 | -5533567.5 | OK |
| Refunds: pipeline = website | -12878.5 | -12878.5 | OK |
| Cash: pipeline = website | 1227.0 | 1227.0 | OK |
| Bank: pipeline = website | 6763284.58 | 6763284.58 | OK |
| Payments: pipeline = website | 918 | 918 | OK |
| Reversals: pipeline = website | 382 | 382 | OK |
| Against bills: pipeline = website | 15100.0 | 15100.0 | OK |
| Advance / on account: pipeline = website | 12295857.58 | 12295857.58 | OK |
| Pending check: pipeline = website | 6752511.58 | 6752511.58 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |
| Bank-wise Net added = Net paid | 6764511.58 | 6764511.58 | OK |

#### Supplier Challan Register (`register.challans`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Count: pipeline = website | 368 | 368 | OK |
| Total Amount: pipeline = website | 7782563.02 | 7782563.02 | OK |
| Total Amount = every entry added (internal transfers left out, website jaisa) | 7782563.02 | 7782563.02 | OK |
| Entries on the pipeline = entries on the website | 368 | 368 | OK |
| Challan value: pipeline = website | 7782563.02 | 7782563.02 | OK |
| Billed: pipeline = website | 7751882.07 | 7751882.07 | OK |
| To bill: pipeline = website | 30680.95 | 30680.95 | OK |
| Challans: pipeline = website | 301 | 301 | OK |
| Fully billed: pipeline = website | 171 | 171 | OK |
| Part billed: pipeline = website | 0 | 0 | OK |
| Unbilled: pipeline = website | 130 | 130 | OK |
| Internal transfer challans (total me nahi): pipeline = website | 67 | 67 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |

#### Govt Receipts (RA) Register (`register.govt-receipts`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cash received (period): pipeline = website | 239320.0 | 239320.0 | OK |
| Gross certified (net of reversals): pipeline = website | 250850.0 | 250850.0 | OK |
| Revenue recognised: pipeline = website | 247450.0 | 247450.0 | OK |
| Deductions expensed: pipeline = website | 8130.0 | 8130.0 | OK |
| Recoverable now (= Retention due): pipeline = website | 0.0 | 0.0 | OK |
| Govt recoverable incl. opening b/f: pipeline = website | 100.0 | 100.0 | OK |
| TDS to recover: pipeline = website | 100.0 | 100.0 | OK |
| GST to recover: pipeline = website | 0.0 | 0.0 | OK |
| Other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Retention due: pipeline = website | 0.0 | 0.0 | OK |
| Retention deferred: pipeline = website | 3950.0 | 3950.0 | OK |
| Receipts: pipeline = website | 42 | 42 | OK |
| Reversed: pipeline = website | 12 | 12 | OK |
| Receipt positions as of the end date: lines on the pipeline = lines on the website | 42 | 42 | OK |
| Receipt positions as of the end date · Gross: footer = every row added | 870850.0 | 870850.0 | OK |
| Receipt positions as of the end date · Deductions: footer = every row added | 64130.0 | 64130.0 | OK |
| Receipt positions as of the end date · Net cheque: footer = every row added | 807170.0 | 807170.0 | OK |
| Receipt positions as of the end date · Cash in period: footer = every row added | 239320.0 | 239320.0 | OK |
| Receipt positions as of the end date · TDS to recover: footer = every row added | 100.0 | 100.0 | OK |
| Receipt positions as of the end date · GST to recover: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · Other to recover: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · Retention due: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · Retention deferred: footer = every row added | 3950.0 | 3950.0 | OK |
| Receipt positions as of the end date: every row shown = the website's row, box by box | 42 | 42 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals): lines on the pipeline = lines on the website | 93 | 93 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Gross: footer = every row added | 250850.0 | 250850.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Cash: footer = every row added | 239320.0 | 239320.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Revenue: footer = every row added | 247450.0 | 247450.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Expensed: footer = every row added | 8130.0 | 8130.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals): every row shown = the website's row, box by box | 93 | 93 | OK |

#### Other Income Register (`register.other-income`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Other income: pipeline = website | 42497.65 | 42497.65 | OK |
| Cash: pipeline = website | 27756.45 | 27756.45 | OK |
| Bank: pipeline = website | 14741.2 | 14741.2 | OK |
| Entries: pipeline = website | 49 | 49 | OK |
| Sources: pipeline = website | 7 | 7 | OK |
| Largest entry: pipeline = website | 2500.0 | 2500.0 | OK |
| FD interest (auto): pipeline = website | 7906.2 | 7906.2 | OK |
| Other income entries: lines on the pipeline = lines on the website | 49 | 49 | OK |
| Other income entries · Cash: footer = every row added | 27756.45 | 27756.45 | OK |
| Other income entries · Bank amount: footer = every row added | 14741.2 | 14741.2 | OK |
| Other income entries · Total: footer = every row added | 42497.65 | 42497.65 | OK |
| Other income entries: every row shown = the website's row, box by box | 49 | 49 | OK |
| By income source: lines on the pipeline = lines on the website | 7 | 7 | OK |
| By income source · Cash: footer = every row added | 27756.45 | 27756.45 | OK |
| By income source · Bank: footer = every row added | 14741.2 | 14741.2 | OK |
| By income source · Total: footer = every row added | 42497.65 | 42497.65 | OK |
| By income source: every row shown = the website's row, box by box | 7 | 7 | OK |
| By site: lines on the pipeline = lines on the website | 4 | 4 | OK |
| By site · Cash: footer = every row added | 27756.45 | 27756.45 | OK |
| By site · Bank: footer = every row added | 14741.2 | 14741.2 | OK |
| By site · Total: footer = every row added | 42497.65 | 42497.65 | OK |
| By site: every row shown = the website's row, box by box | 4 | 4 | OK |
| Cash / bank received: lines on the pipeline = lines on the website | 3 | 3 | OK |
| Cash / bank received · Amount: footer = every row added | 42497.65 | 42497.65 | OK |
| Cash / bank received: every row shown = the website's row, box by box | 3 | 3 | OK |
| Monthly: lines on the pipeline = lines on the website | 2 | 2 | OK |
| Monthly · Total: footer = every row added | 42497.65 | 42497.65 | OK |
| Monthly: every row shown = the website's row, box by box | 2 | 2 | OK |

#### Daily Kharch Register (`register.daily-kharch`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Daily kharch: pipeline = website | 0.0 | 0.0 | OK |
| Cost entries: pipeline = website | 0 | 0 | OK |
| Minus rows (corrections): pipeline = website | 0.0 | 0.0 | OK |
| Checked: pipeline = website | 0.0 | 0.0 | OK |
| Not yet checked: pipeline = website | 0.0 | 0.0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| Every Daily Kharch entry (minus rows = reversals / corrections): lines on the pipeline = lines on the website | 0 | 0 | OK |
| Every Daily Kharch entry (minus rows = reversals / corrections): every row shown = the website's row, box by box | 0 | 0 | OK |
| By site (original site): lines on the pipeline = lines on the website | 0 | 0 | OK |
| By site (original site): every row shown = the website's row, box by box | 0 | 0 | OK |

#### Site Transfer Register (`register.site-transfers`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Transfers: pipeline = website | 57 | 57 | OK |
| Dispatched (period): pipeline = website | 24236.34 | 24236.34 | OK |
| Received (period): pipeline = website | 17581.46 | 17581.46 | OK |
| Returned (period): pipeline = website | 6654.88 | 6654.88 | OK |
| In transit: pipeline = website | 0.0 | 0.0 | OK |
| Known dispatched value: pipeline = website | 24236.34 | 24236.34 | OK |
| Known in transit: pipeline = website | 0.0 | 0.0 | OK |
| Company profit impact: pipeline = website | 0 | 0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| Every transfer: lines on the pipeline = lines on the website | 57 | 57 | OK |
| Every transfer · Dispatched: footer = every row added | 24236.34 | 24236.34 | OK |
| Every transfer · Received: footer = every row added | 17581.46 | 17581.46 | OK |
| Every transfer · Returned: footer = every row added | 6654.88 | 6654.88 | OK |
| Every transfer · In transit: footer = every row added | 0.0 | 0.0 | OK |
| Every transfer: every row shown = the website's row, box by box | 57 | 57 | OK |
| Items in the transfers: lines on the pipeline = lines on the website | 57 | 57 | OK |
| Items in the transfers · Dispatched value: footer = every row added | 24236.34 | 24236.34 | OK |
| Items in the transfers: every row shown = the website's row, box by box | 57 | 57 | OK |

#### Salary Register (`register.salary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Payslips: pipeline = website | 329 | 329 | OK |
| Staff: pipeline = website | 321 | 321 | OK |
| Gross: pipeline = website | 6267485.94 | 6267485.94 | OK |
| Employee deductions: pipeline = website | 225762.7 | 225762.7 | OK |
| Salary TDS cut: pipeline = website | 142500.2 | 142500.2 | OK |
| Salary TDS deposited: pipeline = website | 26730.0 | 26730.0 | OK |
| Salary TDS to deposit: pipeline = website | 115770.2 | 115770.2 | OK |
| Advance recovered: pipeline = website | 0.0 | 0.0 | OK |
| Net payable: pipeline = website | 6041723.24 | 6041723.24 | OK |
| Paid: pipeline = website | 935092.08 | 935092.08 | OK |
| Due: pipeline = website | 5106631.16 | 5106631.16 | OK |
| CTC: pipeline = website | 6347440.07 | 6347440.07 | OK |
| Paid slips: pipeline = website | 6 | 6 | OK |
| Partial slips: pipeline = website | 101 | 101 | OK |
| Unpaid slips: pipeline = website | 222 | 222 | OK |
| Every payslip: lines on the pipeline = lines on the website | 329 | 329 | OK |
| Every payslip: every row shown = the website's row, box by box | 100 | 100 | OK |
| Net payable − Paid = Due | 5106631.16 | 5106631.16 | OK |
| Payout total: pipeline = website | 935492.08 | 935492.08 | OK |
| Payout total = every payout added (Rejected chhod kar) | 935492.08 | 935492.08 | OK |
| Payouts on the pipeline = payouts on the website | 301 | 301 | OK |
| Salary payments: every row shown = the website's row, box by box | 100 | 100 | OK |

#### Labour Register (`register.labour`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Kul kaam ki rakam: pipeline = website | 90942.0 | 90942.0 | OK |
| Bill baaki: pipeline = website | 16200.0 | 16200.0 | OK |
| Bill bana: pipeline = website | 74742.0 | 74742.0 | OK |
| Entries: pipeline = website | 145 | 145 | OK |
| Lines on the pipeline = lines on the website | 580 | 580 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |
| Rakam = every live entry added (cancel / Rejected chhod kar) | 90942.0 | 90942.0 | OK |
| Bill bana + Bill baaki = Rakam | 90942.0 | 90942.0 | OK |
| Entries = live entries | 145 | 145 | OK |

#### Fee Register (`register.fee`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Entries: pipeline = website | 17 | 17 | OK |
| Fees: pipeline = website | 318500.0 | 318500.0 | OK |
| GST: pipeline = website | 45720.0 | 45720.0 | OK |
| Kul (dena hai): pipeline = website | 364220.0 | 364220.0 | OK |
| TDS katega: pipeline = website | 24840.0 | 24840.0 | OK |
| Lines on the pipeline = lines on the website | 17 | 17 | OK |
| Entries: every row shown = the website's row, box by box | 17 | 17 | OK |
| Kul = every bill added (Rejected chhod kar) | 364220.0 | 364220.0 | OK |
| Fees = every bill's fees added | 318500.0 | 318500.0 | OK |

#### Kiraya Register (`register.kiraya`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Istemal: pipeline = website | 45 | 45 | OK |
| Rakam: pipeline = website | 233200.0 | 233200.0 | OK |
| Bill baaki: pipeline = website | 51000.0 | 51000.0 | OK |
| Bill bana: pipeline = website | 182200.0 | 182200.0 | OK |
| Katauti: pipeline = website | 33100.0 | 33100.0 | OK |
| Lines on the pipeline = lines on the website | 60 | 60 | OK |
| Entries: every row shown = the website's row, box by box | 60 | 60 | OK |
| Rakam = every live entry added (cancel / Rejected chhod kar) | 233200.0 | 233200.0 | OK |
| Bill bana + Bill baaki = Rakam | 233200.0 | 233200.0 | OK |
| Entries = live entries | 45 | 45 | OK |

#### Trip Register (`register.trip`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Trip: pipeline = website | 104 | 104 | OK |
| Rakam: pipeline = website | 234500.0 | 234500.0 | OK |
| Bill baaki: pipeline = website | 64000.0 | 64000.0 | OK |
| Bill bana: pipeline = website | 170500.0 | 170500.0 | OK |
| Katauti: pipeline = website | 32800.0 | 32800.0 | OK |
| Lines on the pipeline = lines on the website | 124 | 124 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |
| Rakam = every live entry added (cancel / Rejected chhod kar) | 234500.0 | 234500.0 | OK |
| Bill bana + Bill baaki = Rakam | 234500.0 | 234500.0 | OK |
| Entries = live entries | 104 | 104 | OK |

#### Stock Ledger (`stock-ledger`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Entries: pipeline = website | 568 | 568 | OK |
| Items: pipeline = website | 245 | 245 | OK |
| Ledger lines on the pipeline = lines on the website | 568 | 568 | OK |
| Ledger: every row shown = the website's row, box by box | 100 | 100 | OK |
| Every item: opening + in − out = closing | 0 | 0 | OK |

### Test company W, wallet (Owner)

#### Bills Register (`register.bills`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Count: pipeline = website | 104 | 104 | OK |
| Total Amount: pipeline = website | 41708.0 | 41708.0 | OK |
| Total Amount = every entry added (internal transfers left out, website jaisa) | 41708.0 | 41708.0 | OK |
| Entries on the pipeline = entries on the website | 104 | 104 | OK |
| Invoice value: pipeline = website | 41708.0 | 41708.0 | OK |
| Paid: pipeline = website | 0 | 0.0 | OK |
| Outstanding: pipeline = website | 41708.0 | 41708.0 | OK |
| Payable now: pipeline = website | 41708.0 | 41708.0 | OK |
| Retention held: pipeline = website | 0 | 0.0 | OK |
| Individual TDS: pipeline = website | 0 | 0.0 | OK |
| GST: pipeline = website | 3474.0 | 3474.0 | OK |
| Bills: pipeline = website | 104 | 104 | OK |
| Unpaid: pipeline = website | 104 | 104 | OK |
| Part paid: pipeline = website | 0 | 0 | OK |
| From challans: pipeline = website | 65 | 65 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |

#### Payments Register (`register.payments`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Count: pipeline = website | 168 | 168 | OK |
| Total Amount: pipeline = website | 14635.0 | 14635.0 | OK |
| Total Amount = every entry added (internal transfers left out, website jaisa) | 14635.0 | 14635.0 | OK |
| Entries on the pipeline = entries on the website | 168 | 168 | OK |
| Net paid: pipeline = website | 14635.0 | 14635.0 | OK |
| Paid: pipeline = website | 16754.0 | 16754.0 | OK |
| Reversed: pipeline = website | -2119.0 | -2119.0 | OK |
| Refunds: pipeline = website | 0 | 0.0 | OK |
| Cash: pipeline = website | 8003.0 | 8003.0 | OK |
| Bank: pipeline = website | 6632.0 | 6632.0 | OK |
| Payments: pipeline = website | 148 | 148 | OK |
| Reversals: pipeline = website | 20 | 20 | OK |
| Against bills: pipeline = website | 0 | 0.0 | OK |
| Advance / on account: pipeline = website | 16754.0 | 16754.0 | OK |
| Pending check: pipeline = website | 5518.0 | 5518.0 | OK |
| Entries: every row shown = the website's row, box by box | 100 | 100 | OK |
| Bank-wise Net added = Net paid | 14635.0 | 14635.0 | OK |

#### Supplier Challan Register (`register.challans`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Count: pipeline = website | 65 | 65 | OK |
| Total Amount: pipeline = website | 13534.0 | 13534.0 | OK |
| Total Amount = every entry added (internal transfers left out, website jaisa) | 13534.0 | 13534.0 | OK |
| Entries on the pipeline = entries on the website | 65 | 65 | OK |
| Challan value: pipeline = website | 13534.0 | 13534.0 | OK |
| Billed: pipeline = website | 12608.0 | 12608.0 | OK |
| To bill: pipeline = website | 926.0 | 926.0 | OK |
| Challans: pipeline = website | 65 | 65 | OK |
| Fully billed: pipeline = website | 42 | 42 | OK |
| Part billed: pipeline = website | 0 | 0 | OK |
| Unbilled: pipeline = website | 23 | 23 | OK |
| Internal transfer challans (total me nahi): pipeline = website | 0 | 0 | OK |
| Entries: every row shown = the website's row, box by box | 65 | 65 | OK |

#### Govt Receipts (RA) Register (`register.govt-receipts`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cash received (period): pipeline = website | 980.0 | 980.0 | OK |
| Gross certified (net of reversals): pipeline = website | 1000.0 | 1000.0 | OK |
| Revenue recognised: pipeline = website | 1000.0 | 1000.0 | OK |
| Deductions expensed: pipeline = website | 20.0 | 20.0 | OK |
| Recoverable now (= Retention due): pipeline = website | 0.0 | 0.0 | OK |
| Govt recoverable incl. opening b/f: pipeline = website | 0.0 | 0.0 | OK |
| TDS to recover: pipeline = website | 0.0 | 0.0 | OK |
| GST to recover: pipeline = website | 0.0 | 0.0 | OK |
| Other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Retention due: pipeline = website | 0.0 | 0.0 | OK |
| Retention deferred: pipeline = website | 0.0 | 0.0 | OK |
| Receipts: pipeline = website | 1 | 1 | OK |
| Reversed: pipeline = website | 0 | 0 | OK |
| Receipt positions as of the end date: lines on the pipeline = lines on the website | 1 | 1 | OK |
| Receipt positions as of the end date · Gross: footer = every row added | 1000.0 | 1000.0 | OK |
| Receipt positions as of the end date · Deductions: footer = every row added | 20.0 | 20.0 | OK |
| Receipt positions as of the end date · Net cheque: footer = every row added | 980.0 | 980.0 | OK |
| Receipt positions as of the end date · Cash in period: footer = every row added | 980.0 | 980.0 | OK |
| Receipt positions as of the end date · TDS to recover: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · GST to recover: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · Other to recover: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · Retention due: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date · Retention deferred: footer = every row added | 0.0 | 0.0 | OK |
| Receipt positions as of the end date: every row shown = the website's row, box by box | 1 | 1 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals): lines on the pipeline = lines on the website | 1 | 1 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Gross: footer = every row added | 1000.0 | 1000.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Cash: footer = every row added | 980.0 | 980.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Revenue: footer = every row added | 1000.0 | 1000.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals) · Expensed: footer = every row added | 20.0 | 20.0 | OK |
| Receipts, settlements & reversals in the period (minus rows = reversals): every row shown = the website's row, box by box | 1 | 1 | OK |

#### Other Income Register (`register.other-income`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Other income: pipeline = website | 0.0 | 0.0 | OK |
| Cash: pipeline = website | 0.0 | 0.0 | OK |
| Bank: pipeline = website | 0.0 | 0.0 | OK |
| Entries: pipeline = website | 0 | 0 | OK |
| Sources: pipeline = website | 0 | 0 | OK |
| Largest entry: pipeline = website | 0.0 | 0.0 | OK |
| FD interest (auto): pipeline = website | 0.0 | 0.0 | OK |
| Other income entries: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Other income entries: every row shown = the website's row, box by box | 0 | 0 | OK |
| By income source: lines on the pipeline = lines on the website | 0 | 0 | OK |
| By income source: every row shown = the website's row, box by box | 0 | 0 | OK |
| By site: lines on the pipeline = lines on the website | 0 | 0 | OK |
| By site: every row shown = the website's row, box by box | 0 | 0 | OK |
| Cash / bank received: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Cash / bank received: every row shown = the website's row, box by box | 0 | 0 | OK |
| Monthly: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Monthly: every row shown = the website's row, box by box | 0 | 0 | OK |

#### Daily Kharch Register (`register.daily-kharch`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Daily kharch: pipeline = website | 331.0 | 331.0 | OK |
| Cost entries: pipeline = website | 39 | 39 | OK |
| Minus rows (corrections): pipeline = website | -85.0 | -85.0 | OK |
| Checked: pipeline = website | 14.0 | 14.0 | OK |
| Not yet checked: pipeline = website | 317.0 | 317.0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| Every Daily Kharch entry (minus rows = reversals / corrections): lines on the pipeline = lines on the website | 39 | 39 | OK |
| Every Daily Kharch entry (minus rows = reversals / corrections) · Amount: footer = every row added | 331.0 | 331.0 | OK |
| Every Daily Kharch entry (minus rows = reversals / corrections): every row shown = the website's row, box by box | 39 | 39 | OK |
| By site (original site): lines on the pipeline = lines on the website | 1 | 1 | OK |
| By site (original site) · Daily kharch: footer = every row added | 331.0 | 331.0 | OK |
| By site (original site): every row shown = the website's row, box by box | 1 | 1 | OK |

#### Site Transfer Register (`register.site-transfers`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Transfers: pipeline = website | 0 | 0 | OK |
| Dispatched (period): pipeline = website | 0.0 | 0.0 | OK |
| Received (period): pipeline = website | 0.0 | 0.0 | OK |
| Returned (period): pipeline = website | 0.0 | 0.0 | OK |
| In transit: pipeline = website | 0.0 | 0.0 | OK |
| Known dispatched value: pipeline = website | 0.0 | 0.0 | OK |
| Known in transit: pipeline = website | 0.0 | 0.0 | OK |
| Company profit impact: pipeline = website | 0 | 0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| Every transfer: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Every transfer: every row shown = the website's row, box by box | 0 | 0 | OK |
| Items in the transfers: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Items in the transfers: every row shown = the website's row, box by box | 0 | 0 | OK |

#### Salary Register (`register.salary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Payslips: pipeline = website | 0 | 0 | OK |
| Staff: pipeline = website | 0 | 0 | OK |
| Gross: pipeline = website | 0.0 | 0.0 | OK |
| Employee deductions: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS cut: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS deposited: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS to deposit: pipeline = website | 0.0 | 0.0 | OK |
| Advance recovered: pipeline = website | 0.0 | 0.0 | OK |
| Net payable: pipeline = website | 0.0 | 0.0 | OK |
| Paid: pipeline = website | 0.0 | 0.0 | OK |
| Due: pipeline = website | 0.0 | 0.0 | OK |
| CTC: pipeline = website | 0.0 | 0.0 | OK |
| Paid slips: pipeline = website | 0 | 0 | OK |
| Partial slips: pipeline = website | 0 | 0 | OK |
| Unpaid slips: pipeline = website | 0 | 0 | OK |
| Every payslip: lines on the pipeline = lines on the website | 0 | 0 | OK |
| Every payslip: every row shown = the website's row, box by box | 0 | 0 | OK |
| Net payable − Paid = Due | 0.0 | 0.0 | OK |
| Payout total: pipeline = website | 0 | 0 | OK |
| Payout total = every payout added (Rejected chhod kar) | 0 | 0 | OK |
| Payouts on the pipeline = payouts on the website | 0 | 0 | OK |
| Salary payments: every row shown = the website's row, box by box | 0 | 0 | OK |

#### Labour Register (`register.labour`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Kul kaam ki rakam: pipeline = website | 0 | 0.0 | OK |
| Bill baaki: pipeline = website | 0 | 0.0 | OK |
| Bill bana: pipeline = website | 0 | 0.0 | OK |
| Entries: pipeline = website | 0 | 0 | OK |
| Lines on the pipeline = lines on the website | 0 | 0 | OK |
| Rakam = every live entry added (cancel / Rejected chhod kar) | 0 | 0.0 | OK |
| Bill bana + Bill baaki = Rakam | 0 | 0.0 | OK |
| Entries = live entries | 0 | 0 | OK |

#### Fee Register (`register.fee`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Entries: pipeline = website | 0 | 0 | OK |
| Fees: pipeline = website | 0 | 0.0 | OK |
| GST: pipeline = website | 0 | 0.0 | OK |
| Kul (dena hai): pipeline = website | 0 | 0.0 | OK |
| TDS katega: pipeline = website | 0 | 0.0 | OK |
| Lines on the pipeline = lines on the website | 0 | 0 | OK |
| Kul = every bill added (Rejected chhod kar) | 0 | 0.0 | OK |
| Fees = every bill's fees added | 0 | 0.0 | OK |

#### Kiraya Register (`register.kiraya`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Istemal: pipeline = website | 0 | 0 | OK |
| Rakam: pipeline = website | 0 | 0.0 | OK |
| Bill baaki: pipeline = website | 0 | 0.0 | OK |
| Bill bana: pipeline = website | 0 | 0.0 | OK |
| Katauti: pipeline = website | 0 | 0.0 | OK |
| Lines on the pipeline = lines on the website | 0 | 0 | OK |
| Rakam = every live entry added (cancel / Rejected chhod kar) | 0 | 0.0 | OK |
| Bill bana + Bill baaki = Rakam | 0 | 0.0 | OK |
| Entries = live entries | 0 | 0 | OK |

#### Trip Register (`register.trip`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Trip: pipeline = website | 0 | 0 | OK |
| Rakam: pipeline = website | 0 | 0.0 | OK |
| Bill baaki: pipeline = website | 0 | 0.0 | OK |
| Bill bana: pipeline = website | 0 | 0.0 | OK |
| Katauti: pipeline = website | 0 | 0.0 | OK |
| Lines on the pipeline = lines on the website | 0 | 0 | OK |
| Rakam = every live entry added (cancel / Rejected chhod kar) | 0 | 0.0 | OK |
| Bill bana + Bill baaki = Rakam | 0 | 0.0 | OK |
| Entries = live entries | 0 | 0 | OK |

#### Stock Ledger (`stock-ledger`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Entries: pipeline = website | 80 | 80 | OK |
| Items: pipeline = website | 1 | 1 | OK |
| Ledger lines on the pipeline = lines on the website | 80 | 80 | OK |
| Ledger: every row shown = the website's row, box by box | 80 | 80 | OK |
| Every item: opening + in − out = closing | 0 | 0 | OK |

