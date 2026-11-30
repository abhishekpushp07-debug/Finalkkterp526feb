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

