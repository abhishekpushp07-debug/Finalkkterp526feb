# 04 — Number ka milaan (Report check)

> Yeh file `backend/tools/owner_app_guide.py --live` se banti hai: test companies me pipeline ka `GET /api/owner-app/v1/check`. 30 Nov 2026.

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
| Total Dues: pipeline = website | 197729.83 | 197729.83 | OK |
| Advance: pipeline = website | 0.0 | 0.0 | OK |
| Total Dues: party types added = card | 197729.83 | 197729.83 | OK |
| Advance: party types added = card | 0.0 | 0.0 | OK |
| Total Dues: every individual in DUE added = card | 197729.83 | 197729.83 | OK |
| Advance: every individual in ADVANCE added = card | 0 | 0.0 | OK |
| Lenders: principal due + interest due + other due = their dues | 76456.33 | 76456.33 | OK |
| Total Dues: card = Dues & Advance Book | 197729.83 | 197729.83 | OK |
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
| Concurrent Party: grand total = website | -197729.83 | -197729.83 | OK |
| Aggregate All Expense: total = card | 172076.51 | 172076.51 | OK |
| Aggregate All Expense: heads added = total | 172076.51 | 172076.51 | OK |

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
| Kul Dues: pipeline = website | 197729.83 | 197729.83 | OK |
| Kul Advance: pipeline = website | 0.0 | 0.0 | OK |
| Kul Dues: types added = Saar | 197729.83 | 197729.83 | OK |
| Kul Advance: types added = Saar | 0.0 | 0.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 197729.83 | 197729.83 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 0 | 0.0 | OK |
| Individuals: every site line added = his line | -197729.83 | -197729.83 | OK |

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
| Interest earned (cost): pipeline = website | 3936.33 | 3936.33 | OK |
| Interest cash paid: pipeline = website | 3630.0 | 3630.0 | OK |
| Closing principal: pipeline = website | 75800.0 | 75800.0 | OK |
| Loans on this page: pipeline = website | 3 | 3 | OK |
| Interest earned (cost): every loan on the page added = tile | 3936.33 | 3936.33 | OK |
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
| Debits (Dr): pipeline = website | 114312.48 | 114312.48 | OK |
| Credits (Cr): pipeline = website | 38850.0 | 38850.0 | OK |
| Closing Balance: pipeline = website | 75462.48 | 75462.48 | OK |
| Opening + Debits − Credits = Closing | 75462.48 | 75462.48 | OK |
| Debits: every entry added = card | 114312.48 | 114312.48 | OK |
| Credits: every entry added = card | 38850.0 | 38850.0 | OK |

### Lender Statements (monthly) (`lender-statements`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing owed: pipeline = website | 75840.55 | 75840.55 | OK |
| Opening owed: pipeline = website | 81704.24 | 81704.24 | OK |
| Closing owed: loans added = total | 75840.55 | 75840.55 | OK |
| Interest this month: loans added = total | 636.31 | 636.31 | OK |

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
| Team ka average: pipeline = website | 7 | 7 | OK |
| Team ka average = scores added ÷ employees with a score | 7 | 7 | OK |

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
| Team ka average: pipeline = website | 3 | 3 | OK |
| Team ka average = scores added ÷ employees with a score | 3 | 3 | OK |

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
| Current Status: pipeline = website | -10079621.66 | -10079621.66 | OK |
| Total Expense: pipeline = website | 10131295.66 | 10131295.66 | OK |
| Recognised Income: pipeline = website (recognised govt revenue + income from source) | 51674.0 | 51674.0 | OK |
| Site cards on the pipeline = site cards on the website | 7 | 7 | OK |
| Active sites status + Inactive sites status = Company status | -10079621.66 | -10079621.66 | OK |
| Bill Value: every site card added = company card | 6284016.35 | 6284016.35 | OK |
| Gross Received: every site card added = company card | 16000.0 | 16000.0 | OK |
| Cheque Received: every site card added = company card | 14800.0 | 14800.0 | OK |
| Bill Value: entries behind the tab = the tab | 6284016.35 | 6284016.35 | OK |

### Total Party Dues (`total-party-dues`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Total Dues: pipeline = website | 5224054.34 | 5224054.34 | OK |
| Advance: pipeline = website | 788788.0 | 788788.0 | OK |
| Total Dues: party types added = card | 5224054.34 | 5224054.34 | OK |
| Advance: party types added = card | 788788.0 | 788788.0 | OK |
| Total Dues: every individual in DUE added = card | 5224054.34 | 5224054.34 | OK |
| Advance: every individual in ADVANCE added = card | 788788.0 | 788788.0 | OK |
| Total Dues: card = Dues & Advance Book | 5224054.34 | 5224054.34 | OK |
| Advance: card = Dues & Advance Book | 788788.0 | 788788.0 | OK |

### Company Insights (`company-insights`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Cards on the pipeline = cards on the website | 48 | 48 | OK |
| Every card: pipeline = website | 48 | 48 | OK |
| Gross Govt Receipt: popup total = card | 16000.0 | 16000.0 | OK |
| Total Payments: popup total = card | 4780286.0 | 4780286.0 | OK |
| P2 Commission: popup total = card | 5580.0 | 5580.0 | OK |
| Concurrent Supplier Report: grand total = website | 6494071.4 | 6494071.4 | OK |
| Concurrent Party: grand total = website | -4435266.34 | -4435266.34 | OK |
| Aggregate All Expense: total = card | 10131295.66 | 10131295.66 | OK |
| Aggregate All Expense: heads added = total | 10131295.66 | 10131295.66 | OK |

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
| Kul Dues: pipeline = website | 5224054.34 | 5224054.34 | OK |
| Kul Advance: pipeline = website | 788788.0 | 788788.0 | OK |
| Kul Dues: types added = Saar | 5224054.34 | 5224054.34 | OK |
| Kul Advance: types added = Saar | 788788.0 | 788788.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 5224054.34 | 5224054.34 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 788788.0 | 788788.0 | OK |
| Individuals: every site line added = his line | -4435266.34 | -4435266.34 | OK |

### Bank Book (`bank-book`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Closing balance: pipeline = website | -6670934.0 | -6670934.0 | OK |
| Money in: pipeline = website | 5194782.0 | 5194782.0 | OK |
| Money out: pipeline = website | 11865716.0 | 11865716.0 | OK |
| Opening + Money in − Money out = Closing | -6670934.0 | -6670934.0 | OK |
| Money in: every entry added (opening lines apart) = tile | 5194782.0 | 5194782.0 | OK |
| Money in: table footer = every line of the website's table added | 5194782.0 | 5194782.0 | OK |
| Money out: every entry added = tile | 11865716.0 | 11865716.0 | OK |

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
| Money paid (in Audit): pipeline = website | 7022658.0 | 7022658.0 | OK |
| Money received (in Audit): pipeline = website | 20724.0 | 20724.0 | OK |
| Bills with GST: pipeline = website | 253261.4 | 253261.4 | OK |
| Bills with GST: section line = the section's own total | 253261.4 | 253261.4 | OK |
| Bills with GST: entries counted = section line | 68 | 68 | OK |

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
| Oldest Days: pipeline = website | 2 | 2 | OK |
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
| Individual TDS cut: pipeline = website | 128109.87 | 128109.87 | OK |
| Individual TDS deposited: pipeline = website | 56687.0 | 56687.0 | OK |
| Individual TDS to deposit: pipeline = website | 71422.87 | 71422.87 | OK |
| Govt TDS: pipeline = website | 310.0 | 310.0 | OK |
| Individual TDS cut = From bills + From payments + From salary | 128109.87 | 128109.87 | OK |
| To deposit = Before this period + cut − deposited | 71422.87 | 71422.87 | OK |
| Individual TDS cut: every individual added = tile | 128109.87 | 128109.87 | OK |
| To deposit: every individual added = tile | 71422.87 | 71422.87 | OK |
| Govt TDS: every receipt added = tile | 310.0 | 310.0 | OK |
| All individuals: table footer = tile | 128109.87 | 128109.87 | OK |
| All individuals: lines on the pipeline = lines on the website | 169 | 169 | OK |

### Salary TDS — Govt ko dena baaki (`salary-tds-pending`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| Salary TDS to deposit: pipeline = website | 71011.87 | 71011.87 | OK |
| Salary TDS to deposit: every slip added = total | 71011.87 | 71011.87 | OK |
| Slips: pipeline = website | 85 | 85 | OK |

### Tax Summary (GST + TDS) (`tax-summary`) — khuli: haan

| Jaanch | Pehla number | Doosra number | Nateeja |
|---|---:|---:|---|
| GST on purchases: pipeline = website | 5714.8 | 5714.8 | OK |
| Taxable purchases: pipeline = website | 6488266.6 | 6488266.6 | OK |
| Purchase bills: pipeline = website | 221 | 221 | OK |
| Individual TDS withheld on bills: pipeline = website | 2611.0 | 2611.0 | OK |
| Individual TDS deposited: pipeline = website | 2200.0 | 2200.0 | OK |
| Individual TDS still to deposit: pipeline = website | 411.0 | 411.0 | OK |
| Opening Individual TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Salary TDS cut on slips: pipeline = website | 74211.87 | 74211.87 | OK |
| Salary TDS deposited: pipeline = website | 3200.0 | 3200.0 | OK |
| Salary TDS still to deposit: pipeline = website | 71011.87 | 71011.87 | OK |
| Opening Salary TDS due: pipeline = website | 0.0 | 0.0 | OK |
| Govt TDS to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt GST to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt other to recover: pipeline = website | 0.0 | 0.0 | OK |
| Govt deductions expensed: pipeline = website | 950.0 | 950.0 | OK |
| Needs review: pipeline = website | 0 | 0 | OK |
| GST on purchases: every bill added = tile | 5714.8 | 5714.8 | OK |
| Purchase bills: lines = tile | 221 | 221 | OK |
| GST on purchase bills: lines on the pipeline = lines on the website | 221 | 221 | OK |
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
| Checking decisions: pipeline = website | 300 | 300 | OK |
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
| Team ka average: pipeline = website | 28 | 28 | OK |
| Team ka average = scores added ÷ employees with a score | 28 | 28 | OK |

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
| Unchecked: pipeline = website | 1525 | 1525 | OK |
| All Pending: pipeline = website | 1341 | 1341 | OK |
| 2nd Opinion: pipeline = website | 8 | 8 | OK |
| Type-wise: every type added = website | 1525 | 1525 | OK |
| List (All Pending): entries on the pipeline = website | 1341 | 1341 | OK |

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
| Total Dues: pipeline = website | 55785.39 | 55785.39 | OK |
| Advance: pipeline = website | 2650.0 | 2650.0 | OK |
| Total Dues: party types added = card | 55785.39 | 55785.39 | OK |
| Advance: party types added = card | 2650.0 | 2650.0 | OK |
| Total Dues: every individual in DUE added = card | 55785.39 | 55785.39 | OK |
| Advance: every individual in ADVANCE added = card | 2650.0 | 2650.0 | OK |
| Lenders: principal due + interest due + other due = their dues | 26072.39 | 26072.39 | OK |
| Total Dues: card = Dues & Advance Book | 55785.39 | 55785.39 | OK |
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
| Concurrent Party: grand total = website | -53135.39 | -53135.39 | OK |
| Aggregate All Expense: total = card | 44555.14 | 44555.14 | OK |
| Aggregate All Expense: heads added = total | 44555.14 | 44555.14 | OK |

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
| Kul Dues: pipeline = website | 55785.39 | 55785.39 | OK |
| Kul Advance: pipeline = website | 2650.0 | 2650.0 | OK |
| Kul Dues: types added = Saar | 55785.39 | 55785.39 | OK |
| Kul Advance: types added = Saar | 2650.0 | 2650.0 | OK |
| Kul Dues: individuals in DUES added = Saar | 55785.39 | 55785.39 | OK |
| Kul Advance: individuals in ADVANCE added = Saar | 2650.0 | 2650.0 | OK |
| Individuals: every site line added = his line | -53135.39 | -53135.39 | OK |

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
| Interest earned (cost): pipeline = website | 32.39 | 32.39 | OK |
| Interest cash paid: pipeline = website | 0.0 | 0.0 | OK |
| Closing principal: pipeline = website | 26040.0 | 26040.0 | OK |
| Loans on this page: pipeline = website | 20 | 20 | OK |
| Interest earned (cost): every loan on the page added = tile | 32.39 | 32.39 | OK |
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
| Checking decisions: pipeline = website | 8 | 8 | OK |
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
| Team ka average: pipeline = website | 50 | 50 | OK |
| Team ka average = scores added ÷ employees with a score | 50 | 50 | OK |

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

