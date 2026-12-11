# 03 — Global lists aur "Global list check"

> Yeh file `backend/tools/owner_app_guide.py` se banti hai. Haath se mat badlo. Pipeline `owner-app/v1` · guide 4.1.0 · 11 Dec 2026.

## Global lists

Pata: `GET /api/owner-app/v1/lists` (suchi) aur `GET /api/owner-app/v1/lists/{key}?search=&limit=50&after=`.

| key | naam | website ka apna address | extra filter |
|---|---|---|---|
| `sites` | Sites | `/api/sites` | — |
| `party-types` | Individual types | `/api/party-types` | — |
| `parties` | Individuals | `/api/parties` | `type` |
| `items` | Items | `/api/items` | `category_id` |
| `item-categories` | Item categories | `/api/masters/item-categories` | — |
| `budget-heads` | Budget heads | `/api/budget/categories` | — |
| `bank-accounts` | Bank accounts | `/api/bank-accounts` | — |
| `cash-wallets` | Cash wallets | `/api/roznamcha/wallets` | — |
| `users` | Staff / users | `/api/access-control/users` | — |
| `bank-book-banks` | Bank accounts (Bank Book) | `/api/source-reports/bank-book/options` | — |
| `loan-interest-loans` | Loans (Loan & Interest) | `/api/source-reports/loan-interest/options` | — |
| `site-cost-sites` | Sites (Site Cost) | `/api/source-reports/site-cost/options` | — |
| `pc-officers` | Govt officers (PC) | `/api/pc/officers` | — |
| `income-sources` | Other income sources | `/api/detailed-reports/filter-options/income-sources` | — |
| `modules` | Modules (entry types) | `/api/checking/pending` | — |

Har jawab: `items` (id, name, ...), `total`, `next` (agla panna maangne ke liye `after` me bhejo; `null` = list khatm), `limit`, `search`.
Haq website jaise: jis list ka website par haq nahi, uska jawab 403. Site-limited user ko sirf apni sites.

## Global list check (har report × har filter)

| Report | Filter | Kaun si list | Website par poori | Pipeline me poori |
|---|---|---|---|---|
| Current Status | Site Filter | `sites` | haan | haan |
| Total Party Dues | Types | `party-types` | haan | haan |
| Total Party Dues | Sites | `sites` | haan | haan |
| Total Party Dues · one Individual type | Sites | `sites` | haan | haan |
| Total Party Dues · one Individual | Sites | `sites` | haan | haan |
| Company Insights · card popup (27 cards) | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Supplier Report | Suppliers | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Supplier Report | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Party Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Individuals | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Site Report | Suppliers | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Site Report | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party Report (Site-wise) | Sites | `sites` | haan | haan |
| Universal Report (paanchon books) | Sites | `sites` | haan — saari sites ek saath | haan |
| Universal Report (paanchon books) | Individual types | `party-types` | haan — saare types, ginti ke saath | haan |
| Universal Report (paanchon books) | Individuals | `parties` | haan — saare individuals ek saath | haan |
| Universal Report (paanchon books) | Item categories | `item-categories` | haan — saari categories | haan |
| Universal Report (paanchon books) | Items | `items` | haan — saare items | haan |
| Universal Report (paanchon books) | Chapters | report ki apni list | haan — saare 14 chapters | website jaisa (wahi naam) |
| Universal Report (paanchon books) | Chapter order | report ki apni list | haan — saare 14 chapters | website jaisa (wahi naam) |
| Universal Report (paanchon books) | Site cards (Current Status) | `sites` | haan — saari sites ek saath | haan |
| Dues & Advance Book | Individual type | report ki apni list | haan — is company ke saare types, ginti ke saath | website jaisa (wahi naam) |
| Dues & Advance Book | Individual | `parties` | haan — saare individuals ek saath (search ke saath) | haan |
| Dues & Advance Book | Sites | `sites` | haan | haan |
| Dues & Advance Book · one Individual type | Individual | `parties` | haan — saare individuals ek saath (search ke saath) | haan |
| Dues & Advance Book · one Individual type | Sites | `sites` | haan | haan |
| Dues & Advance Book · one Individual | Sites | `sites` | haan | haan |
| Bank Book | Bank account | `bank-book-banks` | nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | haan |
| Loan & Interest | Loan | `loan-interest-loans` | nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | haan |
| Site Cost | Site | `site-cost-sites` | nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | haan |
| Cash Day Book | Sites | `sites` | haan | haan |
| Cash Day Book · one site | Sites | `sites` | haan | haan |
| Audit (CA) | Sites | `sites` | haan | haan |
| Audit (CA) · one section | Sites | `sites` | haan | haan |
| CA Master Book | Sites | `sites` | haan | haan |
| Individual ledger (har type) | Party | `parties` | haan | haan |
| Individual ledger (har type) | Sites | `sites` | haan | haan |
| Lender Statements (monthly) | Month | report ki apni list | haan — pehle loan ke mahine se aaj tak, har mahina | website jaisa (wahi naam) |
| P2 Deal Summary | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Pending (Outstanding) | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Receipts Register | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Commission Cost | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| P2 Party Statement | Supplier / Party | `parties` | nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8) | haan |
| PC Register | Sites | `sites` | haan | haan |
| PC Register | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| Site-wise PC | Sites | `sites` | haan | haan |
| Site-wise PC | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| Officer-wise PC | Sites | `sites` | haan | haan |
| Officer-wise PC | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| PC Summary | Sites | `sites` | haan | haan |
| PC Summary | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| PC · one site / officer | Sites | `sites` | haan | haan |
| PC · one site / officer | Govt officer | `pc-officers` | haan — saare officers (band kiye hue bhi) | haan |
| Subcontract Report | Sites | `sites` | haan | haan |
| Subcontract Report | Subcontractors | report ki apni list | report ki apni list: jin ke subcontract hain | website jaisa (wahi naam) |
| Subcontract Report | Works | report ki apni list | report ki apni list: jin works par subcontract hain | website jaisa (wahi naam) |
| Subcontract Report · one subcontractor | Sites | `sites` | haan | haan |
| Subcontract Report · one subcontractor | Subcontractors | report ki apni list | report ki apni list: jin ke subcontract hain | website jaisa (wahi naam) |
| Subcontract Report · one subcontractor | Works | report ki apni list | report ki apni list: jin works par subcontract hain | website jaisa (wahi naam) |
| Subcontract cards | Site | `sites` | haan | haan |
| Real Stock Status | Sites | `sites` | haan | haan |
| Work Programme | Site | `sites` | haan | haan |
| TDS Register | Sites | `sites` | haan | haan |
| Salary TDS — Govt ko dena baaki | Salary month | report ki apni list | sirf woh mahine jinka Salary TDS baaki hai | website jaisa (wahi naam) |
| Employee Tracking · Monday report | Hafta (Monday se Sunday) | report ki apni list | chalta hafta + pichhle 12 hafte | website jaisa (wahi naam) |
| Global history | Employee | `users` | haan | haan |
| Checking dashboard (sirf dekhna) | Module | `modules` | haan — har entry type, ginti ke saath | haan |
| Checking dashboard (sirf dekhna) | Sites | report ki apni list | aapki sites + jin sites ki entry waiting hai | website jaisa (wahi naam) |
| Bills Register | Sites | `sites` | haan | haan |
| Bills Register | Individuals | `parties` | haan | haan |
| Payments Register | Sites | `sites` | haan | haan |
| Payments Register | Individuals | `parties` | haan | haan |
| Payments Register | Individual types | `party-types` | haan | haan |
| Payments Register | Banks | `bank-accounts` | haan | haan |
| Supplier Challan Register | Sites | `sites` | haan | haan |
| Supplier Challan Register | Individuals | `parties` | haan | haan |
| Govt Receipts (RA) Register | Sites | `sites` | haan | haan |
| Other Income Register | Sites | `sites` | haan | haan |
| Other Income Register | Income source | `income-sources` | haan | haan |
| Daily Kharch Register | Sites | `sites` | haan | haan |
| Site Transfer Register | Any site (from ya to) | `sites` | haan | haan |
| Site Transfer Register | From sites | `sites` | haan | haan |
| Site Transfer Register | To sites | `sites` | haan | haan |
| Salary Register | Site | `sites` | haan | haan |
| Labour Register | Sites | `sites` | haan | haan |
| Labour Register | Individual | `parties` | haan | haan |
| Fee Register | Sites | `sites` | haan | haan |
| Fee Register | Individual | `parties` | haan | haan |
| Kiraya Register | Sites | `sites` | haan | haan |
| Kiraya Register | Individual | `parties` | haan | haan |
| Trip Register | Sites | `sites` | haan | haan |
| Trip Register | Individual | `parties` | haan | haan |
| Stock Ledger | Items | `items` | haan | haan |
| Stock Ledger | Sites | `sites` | haan | haan |

Jahan website ki report me koi zaroori global list filter me nahi hai, woh `06-FINDINGS.md` me likha hai. Pipeline use chupchaap nahi jodta.

## Kis report ke filter me kaun si global list hai (website par)

`haan` = poori list filter me hai. `apni list` = sirf woh naam jo us report me aaye hain. `adhoori` = list hai par poori nahi (wajah saath me). `nahi` = website par yeh filter hai hi nahi.

| Report | Sites | Individual types | Individuals | Items | Item categories |
|---|---|---|---|---|---|
| Current Status | haan | nahi | nahi | nahi | nahi |
| Total Party Dues | haan | haan | nahi | nahi | nahi |
| Company Insights | nahi | nahi | nahi | nahi | nahi |
| Universal Report (paanchon books) | haan | haan | haan | haan | haan |
| Dues & Advance Book | haan | apni list | haan | nahi | nahi |
| Bank Book | nahi | nahi | nahi | nahi | nahi |
| Loan & Interest | nahi | nahi | nahi | nahi | nahi |
| Site Cost | adhoori: ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5) | nahi | nahi | nahi | nahi |
| Cash Day Book | haan | nahi | nahi | nahi | nahi |
| Audit (CA) | haan | nahi | nahi | nahi | nahi |
| Individual ledger (har type) | haan | nahi | haan | nahi | nahi |
| Lender Statements (monthly) | nahi | nahi | nahi | nahi | nahi |
| P2 Deal Summary | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Pending (Outstanding) | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Receipts Register | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Commission Cost | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| P2 Party Statement | nahi | nahi | adhoori: sirf Supplier type ke naam, 80 tak, search ke saath (F8) | nahi | nahi |
| PC Register | haan | nahi | nahi | nahi | nahi |
| Site-wise PC | haan | nahi | nahi | nahi | nahi |
| Officer-wise PC | haan | nahi | nahi | nahi | nahi |
| PC Summary | haan | nahi | nahi | nahi | nahi |
| Subcontract Report | haan | nahi | apni list | nahi | nahi |
| Subcontract cards | haan | nahi | nahi | nahi | nahi |
| Real Stock Status | haan | nahi | nahi | nahi | nahi |
| Work Programme | haan | nahi | nahi | nahi | nahi |
| TDS Register | haan | nahi | nahi | nahi | nahi |
| Salary TDS — Govt ko dena baaki | nahi | nahi | nahi | nahi | nahi |
| Tax Summary (GST + TDS) | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Roz ki report | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Sab employees | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Monday report | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Mera samay | nahi | nahi | nahi | nahi | nahi |
| Employee Tracking · Mahine ka score | nahi | nahi | nahi | nahi | nahi |
| Global history | nahi | nahi | nahi | nahi | nahi |
| Checking dashboard (sirf dekhna) | apni list | nahi | nahi | nahi | nahi |
| Bills Register | haan | nahi | haan | nahi | nahi |
| Payments Register | haan | haan | haan | nahi | nahi |
| Supplier Challan Register | haan | nahi | haan | nahi | nahi |
| Govt Receipts (RA) Register | haan | nahi | nahi | nahi | nahi |
| Other Income Register | haan | nahi | nahi | nahi | nahi |
| Daily Kharch Register | haan | nahi | nahi | nahi | nahi |
| Site Transfer Register | haan | nahi | nahi | nahi | nahi |
| Salary Register | haan | nahi | nahi | nahi | nahi |
| Labour Register | haan | nahi | haan | nahi | nahi |
| Fee Register | haan | nahi | haan | nahi | nahi |
| Kiraya Register | haan | nahi | haan | nahi | nahi |
| Trip Register | haan | nahi | haan | nahi | nahi |
| Stock Ledger | haan | nahi | nahi | haan | nahi |

