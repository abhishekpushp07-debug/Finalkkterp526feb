# 02 — Poori report list (har report ke 10 point)

> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ki apni report list se. Haath se mat badlo. Pipeline `owner-app/v1` · guide 4.2.1 · 12 Dec 2026.

Kul 73 report / level: 73 ki pipeline bani hai, 0 abhi baaki.

## Suchi
## Home (app ka pehla report parda)

`GET /api/owner-app/v1/catalog` ka `home`: 34 report, 4 group, owner ke kram me. Baaki har bani report `more` ("Aur reports") me. Line par `query` = report kholte waqt pehle se laga filter; `also` = usi report ka doosra button.

| # | Group | Line | Report id | Pehla filter |
|---:|---|---|---|---|
| 1 | Company Report aur Current Insights | Company Report (Current Status) | `current-status` | — |
| 2 | Company Report aur Current Insights | Company Insights | `company-insights` | — |
| 3 | Company Report aur Current Insights | Profit (Gross aur Net) · aur: Gross Profit | `company-insights.drill` | `type=profit_net` |
| 4 | Company Report aur Current Insights | Total Party Dues | `total-party-dues` | — |
| 5 | Company Report aur Current Insights | Concurrent Supplier Report | `company-insights.suppliers` | — |
| 6 | Company Report aur Current Insights | Concurrent Party (Except Suppliers) | `company-insights.parties` | — |
| 7 | Company Report aur Current Insights | Concurrent Site Report | `company-insights.site-suppliers` | — |
| 8 | Company Report aur Current Insights | Concurrent Party Report (Site-wise) | `company-insights.site-parties` | — |
| 9 | Company Report aur Current Insights | Loan Aggregate Report | `company-insights.loans` | — |
| 10 | Company Report aur Current Insights | Aggregate All Expense | `company-insights.expenses` | — |
| 11 | Saare Register | Bills Register | `register.bills` | — |
| 12 | Saare Register | Payments Register | `register.payments` | — |
| 13 | Saare Register | Govt Receipts (RA) Register | `register.govt-receipts` | — |
| 14 | Saare Register | Daily Kharch Register | `register.daily-kharch` | — |
| 15 | Saare Register | Other Income Register | `register.other-income` | — |
| 16 | Saare Register | Supplier Challan Register | `register.challans` | — |
| 17 | Saare Register | Site Transfer Register | `register.site-transfers` | — |
| 18 | Saare Register | Salary Register | `register.salary` | — |
| 19 | Saare Register | Labour Register | `register.labour` | — |
| 20 | Saare Register | Kiraya Register | `register.kiraya` | — |
| 21 | Saare Register | Trip Register | `register.trip` | — |
| 22 | Saare Register | Fee Register | `register.fee` | — |
| 23 | Saare Register | TDS Register | `tds-register` | — |
| 24 | Saare Register | PC Register | `pc.register` | — |
| 25 | Saare Register | P2 Receipts Register | `p2.receipts` | — |
| 26 | Stock aur kaam | Real Stock Status | `real-stock-status` | — |
| 27 | Stock aur kaam | Stock Ledger | `stock-ledger` | — |
| 28 | Stock aur kaam | Site Cost | `site-cost` | — |
| 29 | Stock aur kaam | Work Programme | `work-programme` | — |
| 30 | Books aur hisaab | Dues & Advance Book | `dues-advance-book` | — |
| 31 | Books aur hisaab | Bank Book | `bank-book` | — |
| 32 | Books aur hisaab | Cash Day Book | `cash-day-book` | — |
| 33 | Books aur hisaab | Individual Ledger | `ledger` | — |
| 34 | Books aur hisaab | Universal Report | `universal-report` | — |
| 35 | Books aur hisaab | Checking | `None` | — |


| Group | Report | id | Phase | Pipeline |
|---|---|---|---|---|
| Current Status | Current Status | `current-status` | 1 | bani hai |
| Current Status | Current Status · entries behind a tab | `current-status.entries` | 1 | bani hai |
| Current Status | Current Status · FD / BG (sirf jaankari) | `current-status.fdbg` | 1 | bani hai |
| Total Party Dues | Total Party Dues | `total-party-dues` | 1 | bani hai |
| Total Party Dues | Total Party Dues · one Individual type | `total-party-dues.type` | 1 | bani hai |
| Total Party Dues | Total Party Dues · one Individual | `total-party-dues.party` | 1 | bani hai |
| Company Insights | Company Insights | `company-insights` | 2 | bani hai |
| Company Insights | Company Insights · card detail | `company-insights.kpi` | 2 | bani hai |
| Company Insights | Company Insights · card popup (27 cards) | `company-insights.drill` | 2 | bani hai |
| Company Insights | Concurrent Supplier Report | `company-insights.suppliers` | 2 | bani hai |
| Company Insights | Concurrent Party (Except Suppliers) | `company-insights.parties` | 2 | bani hai |
| Company Insights | Concurrent Site Report | `company-insights.site-suppliers` | 2 | bani hai |
| Company Insights | Concurrent Party Report (Site-wise) | `company-insights.site-parties` | 2 | bani hai |
| Company Insights | Loan Aggregate Report | `company-insights.loans` | 2 | bani hai |
| Company Insights | Aggregate All Expense | `company-insights.expenses` | 2 | bani hai |
| Universal Report | Universal Report (paanchon books) | `universal-report` | 2 | bani hai |
| Books | Dues & Advance Book | `dues-advance-book` | 2 | bani hai |
| Books | Dues & Advance Book · one Individual type | `dues-advance-book.type` | 2 | bani hai |
| Books | Dues & Advance Book · one Individual | `dues-advance-book.party` | 2 | bani hai |
| Books | Bank Book | `bank-book` | 2 | bani hai |
| Books | Loan & Interest | `loan-interest` | 2 | bani hai |
| Books | Site Cost | `site-cost` | 2 | bani hai |
| Books | Cash Day Book | `cash-day-book` | 2 | bani hai |
| Books | Cash Day Book · one site | `cash-day-book.site` | 2 | bani hai |
| Books | Audit (CA) | `audit-book` | 2 | bani hai |
| Books | Audit (CA) · one section | `audit-book.section` | 2 | bani hai |
| Books | CA Master Book | `audit-book.master` | 2 | bani hai |
| Individual ledgers | Individual ledger (har type) | `ledger` | 2 | bani hai |
| Individual ledgers | Lender Statements (monthly) | `lender-statements` | 2 | bani hai |
| Individual ledgers | Lender Statement · one loan | `lender-statements.loan` | 2 | bani hai |
| P2 reports | P2 Deal Summary | `p2.deal-summary` | 2 | bani hai |
| P2 reports | P2 Pending (Outstanding) | `p2.pending` | 2 | bani hai |
| P2 reports | P2 Receipts Register | `p2.receipts` | 2 | bani hai |
| P2 reports | P2 Commission Cost | `p2.commission-cost` | 2 | bani hai |
| P2 reports | P2 Party Statement | `p2.party-statement` | 2 | bani hai |
| PC reports | PC Register | `pc.register` | 2 | bani hai |
| PC reports | Site-wise PC | `pc.site-wise` | 2 | bani hai |
| PC reports | Officer-wise PC | `pc.officer-wise` | 2 | bani hai |
| PC reports | PC Summary | `pc.summary` | 2 | bani hai |
| PC reports | PC · one site / officer | `pc.group` | 2 | bani hai |
| Subcontract | Subcontract Report | `subcontract.report` | 2 | bani hai |
| Subcontract | Subcontract Report · one subcontractor | `subcontract.contractor` | 2 | bani hai |
| Subcontract | Subcontract cards | `subcontract.cards` | 2 | bani hai |
| Work Programme | Real Stock Status | `real-stock-status` | 2 | bani hai |
| Work Programme | Work Programme | `work-programme` | 2 | bani hai |
| Government money | TDS Register | `tds-register` | 2 | bani hai |
| Government money | Salary TDS — Govt ko dena baaki | `salary-tds-pending` | 2 | bani hai |
| Government money | Tax Summary (GST + TDS) | `tax-summary` | 2 | bani hai |
| Employee tracking | Employee Tracking · Roz ki report | `employee-tracking` | 2 | bani hai |
| Employee tracking | Employee Tracking · one employee (Roz ki report) | `employee-tracking.person` | 2 | bani hai |
| Employee tracking | Employee Tracking · Sab employees | `employee-tracking.team` | 2 | bani hai |
| Employee tracking | Employee Tracking · one employee's days | `employee-tracking.days` | 2 | bani hai |
| Employee tracking | Employee Tracking · one day | `employee-tracking.day` | 2 | bani hai |
| Employee tracking | Employee Tracking · checking decisions of a day | `employee-tracking.checks` | 2 | bani hai |
| Employee tracking | Employee Tracking · edits and photos of a day | `employee-tracking.activity` | 2 | bani hai |
| Employee tracking | Employee Tracking · Monday report | `employee-tracking.weekly` | 2 | bani hai |
| Employee tracking | Employee Tracking · Mera samay | `employee-tracking.me` | 2 | bani hai |
| Employee tracking | Employee Tracking · Mahine ka score | `employee-tracking.score` | 2 | bani hai |
| Global history | Global history | `global-history` | 2 | bani hai |
| Checking dashboard | Checking dashboard (sirf dekhna) | `checking` | 2 | bani hai |
| Registers | Bills Register | `register.bills` | 2 | bani hai |
| Registers | Payments Register | `register.payments` | 2 | bani hai |
| Registers | Supplier Challan Register | `register.challans` | 2 | bani hai |
| Registers | Govt Receipts (RA) Register | `register.govt-receipts` | 2 | bani hai |
| Registers | Other Income Register | `register.other-income` | 2 | bani hai |
| Registers | Daily Kharch Register | `register.daily-kharch` | 2 | bani hai |
| Registers | Site Transfer Register | `register.site-transfers` | 2 | bani hai |
| Registers | Salary Register | `register.salary` | 2 | bani hai |
| Registers | Labour Register | `register.labour` | 2 | bani hai |
| Registers | Fee Register | `register.fee` | 2 | bani hai |
| Registers | Kiraya Register | `register.kiraya` | 2 | bani hai |
| Registers | Trip Register | `register.trip` | 2 | bani hai |
| Registers | Stock Ledger | `stock-ledger` | 2 | bani hai |

## Current Status

### Current Status

`current-status` · group: Current Status · Phase 1

1. **Naam:** Current Status
2. **Pata:** website par: /company-report. Pipeline: `GET /api/owner-app/v1/reports/current-status`. Website ka apna address (jahan se number aata hai): `/api/dashboard/company-report/current_status_v1`, `/api/fd-bg/card-blocks`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company aur har site ka poora haal ek card me: kitna bill, kitna kharcha, kitna aaya, aur ant me Status (income − expense).
5. **Iraada:** Roz subah ek nazar me dekhna ki company aur har site fayde me hai ya ghaate me, aur paisa kis tab me ja raha hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Site Filter | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ka 1 April. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |

7. **Kya samajhna hai:** Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense. Total Expense = Bill Value + Total expense excl suppl + Site transfer kharcha. 'Supplier payment', 'Advance to Supplier' aur 'FD / BG' sirf jaankari hain, kisi jod me nahi. Har site card ka jod Company card se milta hai, sirf site transfer ko chhod kar (dikhayi gayi sites ke beech ka transfer company card par cancel hota hai). 'Recognised Income' = Recognised Govt Revenue + Income from Source (yeh jod website ki screen khud lagati hai; pipeline wahi jod deta hai).
8. **Global lists aur levels:** levels: Company → Site → Tab (entries) → Entry.
   - `sites` (Site Filter): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line aati hai. 'Report check' me: company card ka Status = Active + Inactive segment; har site ke Bill Value / Gross Received ka jod = company card. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Current Status · entries behind a tab

`current-status.entries` · group: Current Status · Phase 1 · level of `current-status`

1. **Naam:** Current Status · entries behind a tab
2. **Pata:** website par: /company-report (tab par click). Pipeline: `GET /api/owner-app/v1/reports/current-status.entries`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/partb-drilldown`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Card ke kisi ek tab (jaise Bill Value, Other cost) ke peeche ki har entry, uske formula aur total ke saath.
5. **Iraada:** Number par shak ho to turant dekhna ki woh kin entries se bana hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `field` | Tab | diye gaye me se ek | `bill_value`, `advance_to_supplier`, `non_supplier_cost`, `other_cost`, `pc_cost`, `total_cost`, `transfer_kharcha`, `total_expense`, `transfer_income`, `gross_received`, `income_from_source`, `cheque_received`, `retention_money`, `retention_outstanding`, `jama_outstanding`, `p2_receivables`, `bg_amount`, `interest_accrued`, `supplier_payment`, `transfer_net` | app khud bhejta hai (tap se) |  |
   | `site` | Site | ek chunna hai | global list `sites` | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = is financial year ka 1 April. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Upar likha Total hi us tab ka number hai. Table ke rows us Total ko banate hain. 'Sirf jaankari' wale tab kisi jod me nahi jaate.
8. **Global lists aur levels:** levels: Entry.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Galat tab ka naam aaye to saaf error. 'Report check' me: Total = card ka wahi tab. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Current Status · FD / BG (sirf jaankari)

`current-status.fdbg` · group: Current Status · Phase 1 · level of `current-status`

1. **Naam:** Current Status · FD / BG (sirf jaankari)
2. **Pata:** website par: /company-report (FD / BG block par click). Pipeline: `GET /api/owner-app/v1/reports/current-status.fdbg`. Website ka apna address (jahan se number aata hai): `/api/fd-bg/card-blocks`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Card par dikhne wali chalu FD aur BG ki list, aaj ki sthiti me: rakam, roki / khuli, maturity / expiry, din baaki.
5. **Iraada:** Dekhna ki kaun si FD / BG jaldi poori ya khatm ho rahi hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Yeh sirf jaankari hai: kisi total, Status ya profit me nahi judti. 'Jod' line card ke block ke number se milti hai.
8. **Global lists aur levels:** levels: FD / BG.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** FD & BG dekhne ka haq na ho to yeh block app me dikhta hi nahi (website jaisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Total Party Dues

### Total Party Dues

`total-party-dues` · group: Total Party Dues · Phase 1

1. **Naam:** Total Party Dues
2. **Pata:** website par: Company Insights → card 'Total Dues (All Party Types)'. Pipeline: `GET /api/owner-app/v1/reports/total-party-dues`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/total-party-dues`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har party ka apna ledger, shuru se aaj tak: kis ko kitna dena baaki hai (Dues) aur kis ke paas hamara kitna advance pada hai (Advance).
5. **Iraada:** Roz dekhna ki bazaar me kul kitna dena hai, kis type me sabse zyada, aur lender ka principal aur interest kitna baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party_types` | Types | kai chun sakte hain | global list `party-types` | owner chunta hai | Koi type na chuno = All Party Types. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `q` | Search party | likha hua | — | owner chunta hai | Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa). |

7. **Kya samajhna hai:** Dues aur Advance do alag number hain, kabhi aapas me ghataye nahi jaate. Status = Paid − (Bill − TDS): minus = DUE, plus = ADVANCE. TDS (to Govt) party ko dena nahi hota, Govt ko jaata hai. Lender ka Due = Loan principal due + Loan interest due (+ Other). Yeh card hamesha 'shuru se aaj tak' hai; tareekh ka filter is par nahi lagta (website jaisa). Card = types ka jod = Individuals ka jod = Dues & Advance Book.
8. **Global lists aur levels:** levels: Company (card) → Individual type → Individual → Site.
   - `party_types` (Types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 8/8 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kisi party ka ledger na padha ja sake to uska naam 'Not counted' line me aata hai. 'Report check' me: card = types ka jod = Individuals ka jod. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Total Party Dues · one Individual type

`total-party-dues.type` · group: Total Party Dues · Phase 1 · level of `total-party-dues`

1. **Naam:** Total Party Dues · one Individual type
2. **Pata:** website par: Company Insights → card 'Total Dues (All Party Types)'. Pipeline: `GET /api/owner-app/v1/reports/total-party-dues.type`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/total-party-dues`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek party type (jaise Supplier, Lender, Staff) ke saare Individuals: Bill, TDS (to Govt), Paid, Status aur Remark.
5. **Iraada:** Dekhna ki us type me kaun-kaun DUE me hai aur kaun ADVANCE me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Party Type | ek chunna hai | global list `party-types` | app khud bhejta hai (tap se) |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `q` | Search party | likha hua | — | owner chunta hai | Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Har line us party ke apne ledger ka jod hai. Type ka Dues = sirf DUE walon ka jod; Advance = sirf ADVANCE walon ka jod. Lender me principal / interest alag.
8. **Global lists aur levels:** levels: Individual type → Individual.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 8/8 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Type me koi na ho to 'No data found'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Total Party Dues · one Individual

`total-party-dues.party` · group: Total Party Dues · Phase 1 · level of `total-party-dues.type`

1. **Naam:** Total Party Dues · one Individual
2. **Pata:** website par: Company Insights → card 'Total Dues (All Party Types)'. Pipeline: `GET /api/owner-app/v1/reports/total-party-dues.party`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/total-party-dues`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek Individual ka poora haal: uski har site par Bill, TDS, Paid, Status; aur ledger ke bill side aur paid side ke tukde.
5. **Iraada:** Kisi ek party se baat karne se pehle uska poora hisaab ek jagah dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Party Type | ek chunna hai | global list `party-types` | app khud bhejta hai (tap se) |  |
   | `party` | Party | ek chunna hai | global list `parties` | app khud bhejta hai (tap se) |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |

7. **Kya samajhna hai:** Status = Paid − (Bill − TDS). Lender ke liye Due = Principal + Interest + Other. Site ke lines ka jod = upar ka total.
8. **Global lists aur levels:** levels: Individual → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Party in filters me na mile to saaf line: 'this party is not in the list for these filters'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Company Insights

### Company Insights

`company-insights` · group: Company Insights · Phase 2

1. **Naam:** Company Insights
2. **Pata:** website par: Home → Company Insights (/dashboard → Insights). Pipeline: `GET /api/owner-app/v1/reports/company-insights`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company ke saare KPI card ek jagah, 3 tab me: Financials, Status, Ad-Hoc. Har card ek number hai; card par tap se uska popup khulta hai.
5. **Iraada:** Poori company ka revenue, kharcha, profit, dues, finance ek nazar me; aur kisi bhi number ke peeche jaana.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |

7. **Kya samajhna hai:** Har card ka number us period ka hai jo upar likha hai (khaali = is financial year ka 1 April se aaj). 'Dues' aur 'Total Dues' wale card hamesha shuru se aaj tak hain. Card ka formula us ke popup me likha hai. Bills + Suppliers + Parties + Expense wale card website par 'Current Reports' me saath dikhte hain.
8. **Global lists aur levels:** levels: Company (cards) → Card popup → Group (site / party) → Entry.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Site-limited user ko yeh report suchi me nahi aati (website bhi mana karti hai: 'Company detailed analysis needs company-wide access'). Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Company Insights · card detail

`company-insights.kpi` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Company Insights · card detail
2. **Pata:** website par: Company Insights → card par click (jis card ka alag popup nahi). Pipeline: `GET /api/owner-app/v1/reports/company-insights.kpi`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek card ka matlab, formula, data source, formula ke tukde aur site-wise breakdown.
5. **Iraada:** Samajhna ki card ka number kaise bana aur kis site se kitna aaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `no` | Card number | number | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | From ke saath hi bharein: dono ya koi nahi. |

7. **Kya samajhna hai:** 'Share' har site ka hissa hai (popup ki apni patti). Extra sections me '=' wali line us hisse ka jod hai.
8. **Global lists aur levels:** levels: Card → Site.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Card us period me na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Company Insights · card popup (27 cards)

`company-insights.drill` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Company Insights · card popup (27 cards)
2. **Pata:** website par: Company Insights → card par click. Pipeline: `GET /api/owner-app/v1/reports/company-insights.drill`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/kpi-drilldown`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Card ke peeche ka popup: upar total, phir groups (site / party / staff / item ke hisaab se), aur group kholne par us ki entries.
5. **Iraada:** Card ke number ko site, party aur entry tak todna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Card kind | diye gaye me se ek | `revenue_gross`, `revenue_retention`, `revenue_net`, `revenue_gst`, `revenue_tds`, `revenue_other_ded`, `cost_dk`, `cost_wallet`, `cost_salary`, `cost_p2`, `cost_other`, `cost_total_expense`, `profit_gross`, `profit_gross_pct`, `profit_net`, `profit_net_pct`, `payment_by_type`, `payment_all`, `dues_by_type`, `finance_fd`, `finance_bg`, `finance_interest`, `analysis_bill_pct`, `income_total`, `income_by_source`, `material_rates`, `salary_all` | app khud bhejta hai (tap se) |  |
   | `party_type` | Party type of the card | likha hua | — | app khud bhejta hai (tap se) |  |
   | `source_key` | Income source of the card | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Popup ki apni site list (jawab ke 'choices' me aati hai). |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `group` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles popup ke apne total hain (search se nahi badalte). Har group ka subtotal us ki line me hai. 27 tarah ke card isi ek pate se khulte hain: Revenue (6), Cost (6), Profit (4), Payments (2), Dues by type, Salary, Finance (FD, BG, Interest), Analysis, Income (2), Material rates.
8. **Global lists aur levels:** levels: Popup totals → Group (site / party / item) → Entry.
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Galat card kind par saaf error. Loan ka schedule bahut lamba ho to website khud 409 deti hai: wahi line aati hai. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Supplier Report

`company-insights.suppliers` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Concurrent Supplier Report
2. **Pata:** website par: Company Insights → 'Concurrent Supplier Report' / 'Total Supplier Bills' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.suppliers`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/supplier-aggregate`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har supplier ka period ka hisaab: Bill Value, Paid, Period Status, aur ant tak ka Balance; supplier kholne par site-wise.
5. **Iraada:** Dekhna ki kis supplier ka kitna maal aaya, kitna diya, aur ant me kis par kitna baaki / advance hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `suppliers` | Suppliers | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke apne suppliers (jawab ke 'choices' me). |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ki apni sites (jawab ke 'choices' me). |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Period Status = Paid − Bill (sirf is period ka). Balance till end = pehle ka balance + Period Status = party ledger ka closing. Grand Total dikhaye gaye suppliers ka jod hai (website ki screen khud jodti hai; pipeline wahi jod deta hai).
8. **Global lists aur levels:** levels: Company (grand total) → Supplier → Site.
   - `suppliers` (Suppliers): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Jis party ka ledger na ban sake uska naam 'not included in totals' line me. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Party (Except Suppliers)

`company-insights.parties` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Concurrent Party (Except Suppliers)
2. **Pata:** website par: Company Insights → 'Concurrent Party (Except Suppliers)' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.parties`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/party-individual-aggregate`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier ke alawa har party (staff, lender, contractor ...) ka period ka hisaab, type ke hisaab se.
5. **Iraada:** Dekhna ki staff, lender, contractor me kis ka kitna bana, kitna diya gaya aur kitna baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `party_types` | Party Types | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke apne types (supplier ko chhod kar). |
   | `individuals` | Individuals | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Chune hue types ke Individuals. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ki apni sites. |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `types_out` | Types left out | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | app khud bhejta hai (tap se) | Yeh party types report me nahi aate (client portal: lender / bank / government); total dikhayi gayi parties ka jod. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Lender: loan principal + interest vs repayments. Staff: salary earned vs salary paid + advance. Type ka total us ke Individuals ka jod; Grand Total types ka jod (website ki screen khud jodti hai).
8. **Global lists aur levels:** levels: Company (grand total) → Individual type → Individual → Site.
   - `party_types` (Party Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `individuals` (Individuals): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Ledger error wale Individual ke naam ke saath 'Ledger error' likha aata hai. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Site Report

`company-insights.site-suppliers` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Concurrent Site Report
2. **Pata:** website par: Company Insights → 'Concurrent Site Report (Site-wise)' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.site-suppliers`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/concurrent-suppliers`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har site par kaam kar rahe suppliers ka hisaab: site ka total aur us ke andar har supplier.
5. **Iraada:** Site ke hisaab se dekhna ki kis supplier par kitna baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `suppliers` | Suppliers | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ke apne suppliers. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Report ki apni sites. |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Site ka total us site ke suppliers ka jod; Grand Total sites ka jod (website ki screen khud jodti hai). Transfer bill isme nahi.
8. **Global lists aur levels:** levels: Company (grand total) → Site → Supplier.
   - `suppliers` (Suppliers): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Concurrent Party Report (Site-wise)

`company-insights.site-parties` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Concurrent Party Report (Site-wise)
2. **Pata:** website par: Company Insights → 'Concurrent Party Report (Site-wise)' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.site-parties`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/concurrent-parties`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har party (har type) ka period ka hisaab, aur us ke andar site-wise.
5. **Iraada:** Ek hi list me saari parties: kis par kitna baaki, kis ke paas advance.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Site filter server lagata hai. |
   | `q` | Search | likha hua | — | owner chunta hai | Popup ka apna search box. |
   | `open` | Opened line | likha hua | — | app khud bhejta hai (tap se) |  |
   | `types_out` | Types left out | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | app khud bhejta hai (tap se) | Yeh party types report me nahi aate (client portal: lender / bank / government); total dikhayi gayi parties ka jod. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Grand Total server ka apna number hai; search karne par dikhayi gayi parties ka jod (website jaisa).
8. **Global lists aur levels:** levels: Company (grand total) → Individual → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Loan Aggregate Report

`company-insights.loans` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Loan Aggregate Report
2. **Pata:** website par: Company Insights → 'Loan Aggregate Report' / 'Active Loans' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.loans`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har chalu loan ki aaj ki sthiti: principal, outstanding, interest bana / dena baaki / diya, agli due date.
5. **Iraada:** Dekhna ki kul kitna loan baaki hai aur kis loan ka interest dena hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `no` | Card number | number | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | From ke saath hi bharein: dono ya koi nahi. |
   | `q` | Search loan or lender | likha hua | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Yeh aaj ki sthiti hai, period ki nahi. Upar ke 3 tile popup ke apne jod hain. List wahi hai jo tap kiye gaye card ke saath aati hai.
8. **Global lists aur levels:** levels: Company (totals) → Loan.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Aggregate All Expense

`company-insights.expenses` · group: Company Insights · Phase 2 · level of `company-insights`

1. **Naam:** Aggregate All Expense
2. **Pata:** website par: Company Insights → 'Aggregate All Expense Report' card. Pipeline: `GET /api/owner-app/v1/reports/company-insights.expenses`. Website ka apna address (jahan se number aata hai): `/api/simple-reports/company/detailed-analysis`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Period ka har kharche ka head (Bills, payments, P2, interest, Daily Kharch, wallet, salary, Govt) jo jud kar Total Expense banta hai.
5. **Iraada:** Dekhna ki paisa kis head me kitna gaya, aur total ka milaan.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `no` | Card number | number | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | From ke saath hi bharein: dono ya koi nahi. |

7. **Kya samajhna hai:** 1 = 2 se 9 ka jod. 'Reconciliation Check' me MATCHES TOTAL aana chahiye. Special Expense alag hai, total me nahi. Supplier Payments sirf jaankari.
8. **Global lists aur levels:** levels: Company (heads).
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK; Test company D, wallet + PC (Owner): 9/9 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Period ka data na aaye to saaf line. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Universal Report

### Universal Report (paanchon books)

`universal-report` · group: Universal Report · Phase 2

1. **Naam:** Universal Report (paanchon books)
2. **Pata:** website par: /universal-report. Pipeline: `GET /api/owner-app/v1/reports/universal-report` (pehla panna) aur book ke liye `/api/owner-app/v1/universal/...` (dekho `01-PIPELINE.md`). Website ka apna address (jahan se number aata hai): `/api/universal-report/options`, `/api/universal-report/estimate`, `/api/universal-report/jobs`, `/api/universal-report/jobs/{id}`, `/api/universal-report/jobs/{id}/outline`, `/api/universal-report/jobs/{id}/sections/{key}`, `/api/universal-report/jobs/{id}/sections/{key}/page`, `/api/universal-report/jobs/{id}/files/{pdf|xlsx}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek hi book me poori company: 14 chapters, 5 tarah ki book (Whole-company, Finance, Site, Stock, Party). Website ka apna book-maker; pipeline use bina chhue paas karta hai.
5. **Iraada:** Mahine ya kisi bhi period ki poori report ek jagah padhna aur PDF / Excel bhejna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site_ids` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |
   | `party_types` | Individual types | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `party_ids` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `category_ids` | Item categories | kai chun sakte hain | global list `item-categories` | owner chunta hai |  |
   | `item_ids` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `positions` | Due / Advance / Settled | kai chun sakte hain | `DUE`, `ADVANCE`, `SETTLED` | owner chunta hai |  |
   | `due_above` | Due above (₹) | number | — | owner chunta hai |  |
   | `unpaid_days` | Not paid for N days | number | — | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `include_idle` | Include sites with no activity | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `compare` | Comparison | diye gaye me se ek | `none`, `month`, `quarter`, `year`, `custom` | owner chunta hai |  |
   | `compare_from` | Comparison From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `compare_to` | Comparison To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `unit` | Amount unit | diye gaye me se ek | `exact` | owner chunta hai |  |
   | `sections` | Chapters | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Book ke chapters (`/universal/options` ke `books[].sections` / `chapters[].key`). Khaali = saare 14. |
   | `order` | Chapter order | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Chapters ka apna kram. Khaali = company ka usual order. |
   | `card_site_ids` | Site cards (Current Status) | kai chun sakte hain | global list `sites` | owner chunta hai | Current Status chapter me kin sites ke card chhapen. Khaali = har site. |

7. **Kya samajhna hai:** Yeh report `/reports/...` se nahi, `/universal/...` darwaze se chalti hai (`door: universal`): pehle book banti hai (POST), phir `status: done` hone par outline, chapter aur page padhe jaate hain. Filters query me nahi, book ke `state` (JSON body) me jaate hain; `empty_state` se shuru karo. Har chapter / page pehle se pipeline ke block shabdon me hai. Website par bane saved views `views[].state` ke saath aate hain: wahi state bhej kar book banao. App se view save / delete nahi hota. Ek user ki 3 books rakhi jaati hain; chauthi banane par sabse purani hat jaati hai (website par bani book bhi). Ek company me ek samay par 2 books ban sakti hain.
8. **Global lists aur levels:** levels: Book → Chapter → Page (site / party / item / head / card).
   - `site_ids` (Sites): global list `sites` — website par poori: **haan — saari sites ek saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Individual types): global list `party-types` — website par poori: **haan — saare types, ginti ke saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_ids` (Individuals): global list `parties` — website par poori: **haan — saare individuals ek saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `category_ids` (Item categories): global list `item-categories` — website par poori: **haan — saari categories**; pipeline me poori: **haan** (50-50, search ke saath).
   - `item_ids` (Items): global list `items` — website par poori: **haan — saare items**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sections` (Chapters): report ki apni list — website par: **haan — saare 14 chapters**; pipeline me: **wahi naam** (`applied.choices`).
   - `order` (Chapter order): report ki apni list — website par: **haan — saare 14 chapters**; pipeline me: **wahi naam** (`applied.choices`).
   - `card_site_ids` (Site cards (Current Status)): global list `sites` — website par poori: **haan — saari sites ek saath**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Book taiyaar nahi: 409 'The book is not ready yet'. Book hat chuki: 404 'This book is no longer kept. Prepare it again.' Do books pehle se ban rahi hain: 429. Galat filter: 400 website ke apne shabdon me. `job.status = failed` ho to `job.error` dikhao. Report check: books, chapters, saved views aur monthly books ki ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Books

### Dues & Advance Book

`dues-advance-book` · group: Books · Phase 2

1. **Naam:** Dues & Advance Book
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`, `/api/dues-advance-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har individual ka hisaab, site-wise: kis ko dena hai (DUES), kis ke paas hamara advance hai (ADVANCE), kis ka hisaab barabar (SETTLED).
5. **Iraada:** Ek click me dekhna ki kisko dena hai aur kisse lena hai; bill ya payment ki list nahi, sirf yeh ki hisaab kahan khada hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party_types` | Individual type | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Book ki apni list (sirf woh types jinme individuals hain); koi na chuno = sab types. |
   | `parties` | Individual | kai chun sakte hain | global list `parties` | owner chunta hai | Koi na chuno = sab individuals. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `show` | Dikhana | diye gaye me se ek | `all`, `dues`, `advance` | owner chunta hai |  |
   | `hide_settled` | Settled chhupao | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `sort` | Kram | diye gaye me se ek | `amount`, `name` | owner chunta hai |  |

7. **Kya samajhna hai:** Dues aur Advance do alag number hain, kabhi netted nahi. Tareekh chuno to 'Pehle ka baaki' ka column aata hai (us tareekh se pehle ka hisaab). Baaki = us individual ki ledger ka balance. Saar = types ka jod = individuals ka jod. Shuru se aaj tak ka Kul Dues = Total Party Dues card.
8. **Global lists aur levels:** levels: Company (Saar) → Individual type → Individual → Site.
   - `party_types` (Individual type): report ki apni list — website par: **haan — is company ke saare types, ginti ke saath**; pipeline me: **wahi naam** (`applied.choices`).
   - `parties` (Individual): global list `parties` — website par poori: **haan — saare individuals ek saath (search ke saath)**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 7/7 check OK; Test company B (Owner): 7/7 check OK; Test company C, badi (Owner): 7/7 check OK; Test company D, wallet + PC (Owner): 7/7 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Jis individual ki ledger na padhi ja sake uska naam upar ki line me aata hai aur woh book me nahi hota. Report check: Saar = types ka jod = individuals ka jod = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Dues & Advance Book · one Individual type

`dues-advance-book.type` · group: Books · Phase 2 · level of `dues-advance-book`

1. **Naam:** Dues & Advance Book · one Individual type
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book.type`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`, `/api/dues-advance-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek type ka chapter: us type ke har individual ki line (Bill bana, Payment hua, Baaki, Status) aur type ka jod.
5. **Iraada:** Ek type me kaun DUES me hai aur kaun ADVANCE me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `type` | Individual type | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | app khud bhejta hai (tap se) |  |
   | `parties` | Individual | kai chun sakte hain | global list `parties` | owner chunta hai | Koi na chuno = sab individuals. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `show` | Dikhana | diye gaye me se ek | `all`, `dues`, `advance` | owner chunta hai |  |
   | `hide_settled` | Settled chhupao | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `sort` | Kram | diye gaye me se ek | `amount`, `name` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Type ka Dues = sirf DUES walon ka jod; Advance = sirf ADVANCE walon ka jod.
8. **Global lists aur levels:** levels: Individual type → Individual.
   - `parties` (Individual): global list `parties` — website par poori: **haan — saare individuals ek saath (search ke saath)**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 7/7 check OK; Test company B (Owner): 7/7 check OK; Test company C, badi (Owner): 7/7 check OK; Test company D, wallet + PC (Owner): 7/7 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Type me koi na ho to 'In filters me koi individual nahi mila.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Dues & Advance Book · one Individual

`dues-advance-book.party` · group: Books · Phase 2 · level of `dues-advance-book.type`

1. **Naam:** Dues & Advance Book · one Individual
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book.party`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`, `/api/dues-advance-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek individual ki line aur uski har site ki line.
5. **Iraada:** Ek party ka hisaab site-wise; site par tap se us site ki ledger.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Individual | ek chunna hai | global list `parties` | app khud bhejta hai (tap se) |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |

7. **Kya samajhna hai:** Sites ka jod = individual ki line. Site ki line se ledger usi tareekh aur usi site par khulti hai (jis user ko Ledgers ka haq hai).
8. **Global lists aur levels:** levels: Individual → Site → Ledger.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Individual in filters me na mile to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Bank Book

`bank-book` · group: Books · Phase 2

1. **Naam:** Bank Book
2. **Pata:** website par: /reports/bank-book. Pipeline: `GET /api/owner-app/v1/reports/bank-book`. Website ka apna address (jahan se number aata hai): `/api/source-reports/bank-book`, `/api/source-reports/bank-book/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek bank account ki kitaab: opening, har aana (Money in), har jaana (Money out), chalta balance, closing; bank-wise aur entry-type-wise jod.
5. **Iraada:** Bank ka balance aur us tak pahunchne wali har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `bank` | Bank account | ek chunna hai | global list `bank-book-banks` | owner chunta hai | Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is saal ki 1 January (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Opening + Money in − Money out = Closing. Minus wali line = reversal / refund. Cash ki entries is book me nahi hain. Site-limited user ko sirf apni sites ki entries dikhti hain; tab 'Closing balance' ki jagah 'Net (your sites)' likha aata hai (bank ka balance nahi).
8. **Global lists aur levels:** levels: Bank account → Entry.
   - `bank` (Bank account): global list `bank-book-banks` — website par poori: **nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 7/7 check OK; Test company B (Owner): 7/7 check OK; Test company C, badi (Owner): 7/7 check OK; Test company D, wallet + PC (Owner): 7/7 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Bank na chuna ho to 'Select bank account'. Report check: opening + in − out = closing; tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Loan & Interest

`loan-interest` · group: Books · Phase 2

1. **Naam:** Loan & Interest
2. **Pata:** website par: /reports/loan-interest. Pipeline: `GET /api/owner-app/v1/reports/loan-interest`. Website ka apna address (jahan se number aata hai): `/api/source-reports/loan-interest`, `/api/source-reports/loan-interest/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har loan ka opening aur closing principal, is period me bana byaaj (cost), diya gaya byaaj (cash), prepaid, accrued unpaid aur abhi due.
5. **Iraada:** Loan ka byaaj kitna bana aur kitna diya gaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `loan` | Loan | ek chunna hai | global list `loan-interest-loans` | owner chunta hai | Khaali = saare loans, 25-25 karke. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is saal ki 1 January (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `after` | Next page | likha hua | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles sirf is panne (25 loans) ka jod hain — website par bhi aisa hi ('totals on this page only'). Agla panna: table ke `page.after` ko `after` me bhejo. 'Legacy loans not included' = purane loans jo is report me nahi ginte.
8. **Global lists aur levels:** levels: Loans (25 per page).
   - `loan` (Loan): global list `loan-interest-loans` — website par poori: **nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Purana (legacy) loan chunne par website saaf mana karti hai; wahi line dikhti hai. Report check: tiles = website; panne ke har loan ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Cost

`site-cost` · group: Books · Phase 2

1. **Naam:** Site Cost
2. **Pata:** website par: /reports/site-cost. Pipeline: `GET /api/owner-app/v1/reports/site-cost`. Website ka apna address (jahan se number aata hai): `/api/source-reports/site-cost`, `/api/source-reports/site-cost/options`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ki kharid ka kharcha (bahar ke bills), closing stock ki keemat, fuel allocation aur net fuel litre.
5. **Iraada:** Site par maal ka kharcha aur bacha stock.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `site-cost-sites` | owner chunta hai | Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is saal ki 1 January (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |

7. **Kya samajhna hai:** Fuel allocation pehle se purchase cost me shaamil hai; dobara nahi judta.
8. **Global lists aur levels:** levels: Site.
   - `site` (Site): global list `site-cost-sites` — website par poori: **nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Site na chuni ho to 'Select site'. Report check: chaaron tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash Day Book

`cash-day-book` · group: Books · Phase 2

1. **Naam:** Cash Day Book
2. **Pata:** website par: /reports/cash-day-book. Pipeline: `GET /api/owner-app/v1/reports/cash-day-book`. Website ka apna address (jahan se number aata hai): `/api/reports/cash-day-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise. Wallet se wallet transfer alag (kharch nahi). Wallet ka opening aur closing.
5. **Iraada:** Roz ke cash par nazar.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. 'All Time' ke liye 0001-01-01 bhejo (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |

7. **Kya samajhna hai:** Net cash = Cash aaya − Cash gaya. Transfers kisi total me kharch nahi. Opening / Closing (wallets) me disabled wallets nahi judte. Site filter sirf entries par lagta hai; wallet ka balance poore wallet ka hota hai.
8. **Global lists aur levels:** levels: Company → Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entries na hon to 'Is samay mein koi cash entry nahi hai.' Report check: sites ka jod = upar ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash Day Book · one site

`cash-day-book.site` · group: Books · Phase 2 · level of `cash-day-book`

1. **Naam:** Cash Day Book · one site
2. **Pata:** website par: /reports/cash-day-book. Pipeline: `GET /api/owner-app/v1/reports/cash-day-book.site`. Website ka apna address (jahan se number aata hai): `/api/reports/cash-day-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ki cash entries: Date, Wallet / Bank, Kya, Kisko / Kisse, Kis kaam ke liye, Aaya, Gaya, Ref.
5. **Iraada:** Us site ka har cash len-den.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `segment` | Site | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Aaya − Gaya = Net.
8. **Global lists aur levels:** levels: Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entries na hon to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit (CA)

`audit-book` · group: Books · Phase 2

1. **Naam:** Audit (CA)
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book`. Website ka apna address (jahan se number aata hai): `/api/audit-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Sirf wahi jo sarkar ko dikhaya jaata hai: GST wale bills, bank se diya paisa, aaya paisa — section-wise; aur Bank Book se milaan.
5. **Iraada:** CA ko dene se pehle khud dekhna ki Audit me kya hai aur kya chhoota (Left out — sirf Owner / Super Admin).
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |

7. **Kya samajhna hai:** 'Bank Book check' batata hai ki Audit ka bank ka jod Bank Book se milta hai ya nahi. 'Left out' ki list sirf Owner aur Super Admin ko dikhti hai. Tally export aur 'Share with CA' kaam ke button hain, report nahi — app me nahi hain.
8. **Global lists aur levels:** levels: Company → Section → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Haq na ho to 403. Report check: tiles = website; sections ke jod = section ke andar ka jod. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit (CA) · one section

`audit-book.section` · group: Books · Phase 2 · level of `audit-book`

1. **Naam:** Audit (CA) · one section
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book.section`. Website ka apna address (jahan se number aata hai): `/api/audit-book/sections/{key}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek section ki entries, website ke apne columns ke saath.
5. **Iraada:** Us section ki har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `section` | Section | likha hua | — | app khud bhejta hai (tap se) |  |
   | `part` | In Audit / Left out | diye gaye me se ek | `in`, `out` | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Total = entries ka jod.
8. **Global lists aur levels:** levels: Section → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** 'Left out' sirf Owner / Super Admin ko; baaki ko 403. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### CA Master Book

`audit-book.master` · group: Books · Phase 2 · level of `audit-book`

1. **Naam:** CA Master Book
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book.master`. Website ka apna address (jahan se number aata hai): `/api/ca-book/reports`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** CA ke liye poori kitaab, 10 chapters: Summary, GST Purchase Register, GST with Govt, TDS with Govt, Party-wise payments, Expenses, Salary, Govt receipts, Bank summary, Loans / BG / FD.
5. **Iraada:** CA ko jo kitaab jaati hai wahi phone par padhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `chapter` | Chapter | likha hua | — | app khud bhejta hai (tap se) |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Chapter website ke apne block words me aata hai; lambi table 100-100 (`table` + `offset`).
8. **Global lists aur levels:** levels: Book → Chapter.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Chapter na mile to 404. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Individual ledgers

### Individual ledger (har type)

`ledger` · group: Individual ledgers · Phase 2

1. **Naam:** Individual ledger (har type)
2. **Pata:** website par: /ledgers. Pipeline: `GET /api/owner-app/v1/reports/ledger`. Website ka apna address (jahan se number aata hai): `/api/ledgers/{party_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek Individual (Supplier, Subcontractor, Labour, Lender, Staff ya koi bhi type) ka poora khaata: opening, har Debit / Credit entry, chalta balance, closing.
5. **Iraada:** Kisi ek party ka poora len-den aur aaj ka baaki dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Party | ek chunna hai | global list `parties` | owner chunta hai | Zaroori. Kisi bhi type ka Individual: Supplier, Contractor, Labour, Lender, Staff ya koi bhi. List ko `type` se chhota kar sakte ho (website par 'Party type'). |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = All Sites. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `all_time` | All Time | haan / nahi (1 / 0) | — | owner chunta hai | 1 = shuru se; `date_from` nahi lagta. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Opening Balance + Debits − Credits = Closing Balance (proof ki line me likha aata hai). Plus (Dr) = hum par dena; minus (Cr) = unke paas hamara advance. Staff ke liye Salary payable / Advance outstanding ke card; Lender ke liye Principal outstanding / Interest unpaid / Prepaid interest ke card aur har loan ka milaan. Supplier ke liye Net cash paid / Held retention / Tax payable (Individual TDS; yeh Govt ko jaata hai).
8. **Global lists aur levels:** levels: Individual → Entry (100 per page).
   - `party` (Party): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Party na chuni ho to 'Select a party'. Adhoora itihaas ho to website ki chetavni ki line. Report check: opening + debit − credit = closing; cards = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Lender Statements (monthly)

`lender-statements` · group: Individual ledgers · Phase 2

1. **Naam:** Lender Statements (monthly)
2. **Pata:** website par: /loans/statements. Pipeline: `GET /api/owner-app/v1/reports/lender-statements`. Website ka apna address (jahan se number aata hai): `/api/lender-statements/months`, `/api/lender-statements/{month}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har mahine ka lender statement: har loan ka opening owed, mila paisa, lautaya principal, mahine ka byaaj, diya byaaj, closing owed.
5. **Iraada:** Lender ko dene wala mahine ka hisaab; aur yeh ki har loan paise-paise mil raha hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Month | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Statement ki apni list (jis mahine se pehla loan hai). Khaali = pichhla poora mahina. |

7. **Kya samajhna hai:** Owed = principal + unpaid interest − prepaid interest credit. Minus = chukaya gaya. 'Ties' = us loan ka hisaab paise tak milta hai. Chalta mahina 'still running' dikhata hai.
8. **Global lists aur levels:** levels: Month → Loan.
   - `month` (Month): report ki apni list — website par: **haan — pehle loan ke mahine se aaj tak, har mahina**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Loan na ho to 'No loans yet'. Jo loan certify nahi ho saka uski wajah line me aati hai. Report check: loans ka jod = totals. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Lender Statement · one loan

`lender-statements.loan` · group: Individual ledgers · Phase 2 · level of `lender-statements`

1. **Naam:** Lender Statement · one loan
2. **Pata:** website par: /loans/statements. Pipeline: `GET /api/owner-app/v1/reports/lender-statements.loan`. Website ka apna address (jahan se number aata hai): `/api/lender-statements/{month}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek loan ka mahine ka statement: opening → closing, tareekh-wise paisa, din-wise byaaj ka hisaab.
5. **Iraada:** Byaaj kaise bana, yeh din-din dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Month | likha hua | — | app khud bhejta hai (tap se) |  |
   | `loan` | Loan | likha hua | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Interest = Principal × Rate × Days ÷ 365 (ya 360). Opening owed + Received − Principal repaid + Interest − Interest paid = Closing owed.
8. **Global lists aur levels:** levels: Loan.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Loan us mahine me na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## P2 reports

### P2 Deal Summary

`p2.deal-summary` · group: P2 reports · Phase 2

1. **Naam:** P2 Deal Summary
2. **Pata:** website par: /reports/p2 → P2 Deal Summary. Pipeline: `GET /api/owner-app/v1/reports/p2.deal-summary`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/deal-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har P2 deal: bill, commission, net receivable, kitna mila, kitna baaki.
5. **Iraada:** P2 ke saare deals ek nazar me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 10/10 check OK; Test company B (Owner): 10/10 check OK; Test company C, badi (Owner): 10/10 check OK; Test company D, wallet + PC (Owner): 10/10 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Pending (Outstanding)

`p2.pending` · group: P2 reports · Phase 2

1. **Naam:** P2 Pending (Outstanding)
2. **Pata:** website par: /reports/p2 → P2 Pending (Outstanding). Pipeline: `GET /api/owner-app/v1/reports/p2.pending`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Jin deals ka paisa aana baaki hai: baaki rakam, kitne din purana; aur period ka bridge (opening → closing).
5. **Iraada:** Kis se kitna lena baaki hai, sabse purana kaun.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 6/6 check OK; Test company B (Owner): 6/6 check OK; Test company C, badi (Owner): 6/6 check OK; Test company D, wallet + PC (Owner): 6/6 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Receipts Register

`p2.receipts` · group: P2 reports · Phase 2

1. **Naam:** P2 Receipts Register
2. **Pata:** website par: /reports/p2 → P2 Receipts Register. Pipeline: `GET /api/owner-app/v1/reports/p2.receipts`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/receipts`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** P2 me aaya har paisa: tareekh, receipt no., party, deal, rakam, mode, bank / cash custody, reference.
5. **Iraada:** P2 ka paisa kab, kaise, kahan aaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 8/8 check OK; Test company B (Owner): 8/8 check OK; Test company C, badi (Owner): 8/8 check OK; Test company D, wallet + PC (Owner): 8/8 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Commission Cost

`p2.commission-cost` · group: P2 reports · Phase 2

1. **Naam:** P2 Commission Cost
2. **Pata:** website par: /reports/p2 → P2 Commission Cost. Pipeline: `GET /api/owner-app/v1/reports/p2.commission-cost`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/commission-cost`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Commission ka kharcha: period me, is financial year me, aur har deal ki commission entry.
5. **Iraada:** P2 par commission kitna laga.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 3/3 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### P2 Party Statement

`p2.party-statement` · group: P2 reports · Phase 2

1. **Naam:** P2 Party Statement
2. **Pata:** website par: /reports/p2 → P2 Party Statement. Pipeline: `GET /api/owner-app/v1/reports/p2.party-statement`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/party-statement`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek party ka P2 statement: opening aur tareekh-wise har movement.
5. **Iraada:** Ek P2 party ka poora hisaab.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Supplier / Party | ek chunna hai | global list `parties` | owner chunta hai | Website is filter me sirf Supplier type ke naam dikhati hai: list `parties` ko `type=supplier` ke saath maango. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles poori filter ki hui report ka jod hain (panne ka nahi). '—' / 'Unavailable' = us line ka source adhoora hai; website tab jod ko 'known subtotal' kehti hai. Party chunne par sirf us party ke deals.
8. **Global lists aur levels:** levels: Company → Deal / receipt (100 per page).
   - `party` (Supplier / Party): global list `parties` — website par poori: **nahi — sirf Supplier type ke naam, 80 tak, search ke saath (F8)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 1/1 check OK; Test company B (Owner): 1/1 check OK; Test company C, badi (Owner): 1/1 check OK; Test company D, wallet + PC (Owner): 1/1 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No matching activity or positions.' Adhoora source ho to chetavni ki line. Report check: tiles = website; lines ka jod = tile. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## PC reports

### PC Register

`pc.register` · group: PC reports · Phase 2

1. **Naam:** PC Register
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.register`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har PC entry poori detail ke saath: Date, PC No, Site, Officer, Amount, Cash, Given by, Remarks, Checking, Kisne bhari.
5. **Iraada:** PC ki har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site-wise PC

`pc.site-wise` · group: PC reports · Phase 2

1. **Naam:** Site-wise PC
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.site-wise`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/site-wise`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site ke hisaab se PC: har site ka total, cash, cash nahi; phir us site ke officers.
5. **Iraada:** Kis site par kitna PC gaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company → Site → Officer → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Officer-wise PC

`pc.officer-wise` · group: PC reports · Phase 2

1. **Naam:** Officer-wise PC
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.officer-wise`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/officer-wise`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Officer ke hisaab se PC: har officer ka total; phir site-wise bantwara.
5. **Iraada:** Kis officer ko kitna PC gaya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company → Officer → Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### PC Summary

`pc.summary` · group: PC reports · Phase 2

1. **Naam:** PC Summary
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.summary`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site × mahina ki table, sabse zyada rakam wale officers, Cash vs Cash nahi, Given by, Checked vs Unchecked.
5. **Iraada:** PC ka poora saar ek panne par.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |

7. **Kya samajhna hai:** PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin (Current Status me woh sirf PC ka total dekhta hai, taale ke saath).
8. **Global lists aur levels:** levels: Company.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### PC · one site / officer

`pc.group` · group: PC reports · Phase 2 · level of `pc.site-wise`

1. **Naam:** PC · one site / officer
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc.group`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/site-wise`, `/api/pc/reports/officer-wise`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site (ya ek officer) ka PC: andar ke officers (ya sites), phir entries.
5. **Iraada:** Neeche tak utarna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `kind` | Report | diye gaye me se ek | `site-wise`, `officer-wise` | app khud bhejta hai (tap se) |  |
   | `group` | Site / Officer | likha hua | — | app khud bhejta hai (tap se) |  |
   | `inner` | Officer / Site | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April ('Is saal'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `officer` | Govt officer | ek chunna hai | global list `pc-officers` | owner chunta hai | Khaali = sab officers. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Andar ke jod = upar ka total.
8. **Global lists aur levels:** levels: Site / Officer → Officer / Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): global list `pc-officers` — website par poori: **haan — saare officers (band kiye hue bhi)**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Na mile to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Subcontract

### Subcontract Report

`subcontract.report` · group: Subcontract · Phase 2

1. **Naam:** Subcontract Report
2. **Pata:** website par: /labour-register/subcontract-report. Pipeline: `GET /api/owner-app/v1/reports/subcontract.report`. Website ka apna address (jahan se number aata hai): `/api/labour-register/subcontracts/report`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har subcontractor: ledger (bills, paid, retention roka, payable now, advance, balance) aur uske subcontracts ki kimat, bill, katauti, baaki.
5. **Iraada:** Kis subcontractor ka kitna bana, kitna diya, kitna baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `parties` | Subcontractors | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `works` | Works | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `status` | Status | diye gaye me se ek | `all`, `active`, `closed` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'To' tareekh par. Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kimat = Fixed + plan matra × aaj ka rate.
8. **Global lists aur levels:** levels: Company → Subcontractor → Subcontract.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Subcontractors): report ki apni list — website par: **report ki apni list: jin ke subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `works` (Works): report ki apni list — website par: **report ki apni list: jin works par subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Subcontract na ho to 'In filters me koi subcontract nahi mila.' Report check: tiles = website; har subcontract ka Bill (net) jod = total; har subcontractor ka balance jod = total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Subcontract Report · one subcontractor

`subcontract.contractor` · group: Subcontract · Phase 2 · level of `subcontract.report`

1. **Naam:** Subcontract Report · one subcontractor
2. **Pata:** website par: /labour-register/subcontract-report. Pipeline: `GET /api/owner-app/v1/reports/subcontract.contractor`. Website ka apna address (jahan se number aata hai): `/api/labour-register/subcontracts/report`, `/api/labour-register/subcontracts/statement/{party_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek subcontractor: ledger, subcontracts ke total, Subcontractor Statement PDF (block `file`), phir har subcontract ka card (kaam, haazri, bills).
5. **Iraada:** Ek subcontractor ka poora hisaab aur statement.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Subcontractor | likha hua | — | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `parties` | Subcontractors | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `works` | Works | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Naam report khud deti hai (applied.choices). Khaali = sab. |
   | `status` | Status | diye gaye me se ek | `all`, `active`, `closed` | owner chunta hai |  |

7. **Kya samajhna hai:** Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'To' tareekh par. Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kimat = Fixed + plan matra × aaj ka rate.
8. **Global lists aur levels:** levels: Subcontractor → Subcontract.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Subcontractors): report ki apni list — website par: **report ki apni list: jin ke subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `works` (Works): report ki apni list — website par: **report ki apni list: jin works par subcontract hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Na mile to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Subcontract cards

`subcontract.cards` · group: Subcontract · Phase 2

1. **Naam:** Subcontract cards
2. **Pata:** website par: /labour-register?tab=subcontract. Pipeline: `GET /api/owner-app/v1/reports/subcontract.cards`. Website ka apna address (jahan se number aata hai): `/api/labour-register/subcontracts/site/{site_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ke Works aur har subcontract ka card: subcontractor, rates (aaj ka rate, kab se), ab tak kaam / haazri, plan %; rakam dekhne walon ko Fixed, kimat aur bills bhi.
5. **Iraada:** Kis Work par kaun kis rate par kaam kar raha hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Zaroori. Website par bhi pehle site chunte hain. |

7. **Kya samajhna hai:** Rakam ka haq website jaisa: Owner, Super Admin, bill banane wale.
8. **Global lists aur levels:** levels: Site → Subcontract.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Site na chuni ho to 'Select site'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Work Programme

### Real Stock Status

`real-stock-status` · group: Work Programme · Phase 2

1. **Naam:** Real Stock Status
2. **Pata:** website par: /work-programme/reports/real-stock-status. Pipeline: `GET /api/owner-app/v1/reports/real-stock-status`. Website ka apna address (jahan se number aata hai): `/api/wp-reports/real-stock-status`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Site par abhi kitna maal hai (quantity aur keemat), kitna kharida, kitna aaya-gaya, aur ek site chunne par site transfer.
5. **Iraada:** Site ke stock par nazar.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = aapki saari sites. |
   | `date_from` | Movement from | tareekh (YYYY-MM-DD) | — | owner chunta hai | Aaya-gaya maal is din se (stock aaj tak ka). |
   | `date_to` | Movement to | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Stock value = abhi pada maal × uska rate. Aaya / Gaya = chune samay ki movement. Site transfer sirf ek site chunne par.
8. **Global lists aur levels:** levels: Sites.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Report check: Stock value aur Items in stock = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Work Programme

`work-programme` · group: Work Programme · Phase 2

1. **Naam:** Work Programme
2. **Pata:** website par: /work-programme. Pipeline: `GET /api/owner-app/v1/reports/work-programme`. Website ka apna address (jahan se number aata hai): `/api/work-programme/site-config`, `/api/work-programme/sites/{site_id}/timeline-grid`, `/api/work-programme/sites/{site_id}/progress-snapshot`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site ke har kaam (stage) ki plan ki tarikhen, ab tak ka plan aur kaam, gap aur status.
5. **Iraada:** Kaam samay par chal raha hai ya nahi.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Zaroori: ek site. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Plan start / end = plan ke pehle aur aakhri mahine (WP start date se). Plan till now / Achieved = is mahine tak. Gap = Achieved − Plan.
8. **Global lists aur levels:** levels: Site → Stage.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Site na chuni ho to 'Site chuniye'. WP na bana ho to saaf likha aata hai. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Government money

### TDS Register

`tds-register` · group: Government money · Phase 2

1. **Naam:** TDS Register
2. **Pata:** website par: /reports/tds-register. Pipeline: `GET /api/owner-app/v1/reports/tds-register`. Website ka apna address (jahan se number aata hai): `/api/reports/tds-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Quarter-wise, individual-wise TDS: Individual TDS (jo hum party ke paise se kaatte hain — bill par, payment par, salary slip par), kitna jama hua, kitna Govt ko dena baaki; aur Govt TDS (jo Govt hamari receipts se kaatta hai, 26AS ke liye).
5. **Iraada:** 26Q / 24Q bharne se pehle aur roz dekhna ki kiska kitna TDS kata aur Govt ko kitna dena baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `fy` | Financial year | likha hua | — | owner chunta hai | Jaise 2026-27. Khaali = chalu financial year. Chunne ke liye `applied.choices.fy` (chalu saal + pichhle 5). |
   | `quarter` | Quarter | diye gaye me se ek | `Q1`, `Q2`, `Q3`, `Q4`, `FY` | owner chunta hai | Khaali = aaj ka quarter (website jaisa). FY = poora saal. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = sab sites. |
   | `tab` | Tab | diye gaye me se ek | `individuals`, `bills`, `payments`, `salary`, `govt` | owner chunta hai | Website ke paanch tab. |
   | `q` | Search in table | likha hua | — | owner chunta hai | Website ki table ka apna search box; footer sirf mili hui lines ka jod hota hai (website jaisa). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** To deposit = Before this period + cut − deposited. Individual TDS cut = From bills + From payments + From salary. Upar ke tiles 'All individuals' ki lines ka jod hain. Payment par kata Individual TDS usi din jama hota hai, isliye woh kabhi baaki nahi rehta. Govt TDS hamara lena hai (26AS), dena nahi. Site chunne par sirf us site ki lines.
8. **Global lists aur levels:** levels: Company (tiles) → Tab → Individual / bill / payment / slip / receipt.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 11/11 check OK; Test company B (Owner): 11/11 check OK; Test company C, badi (Owner): 11/11 check OK; Test company D, wallet + PC (Owner): 11/11 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kisi tab me kuch na ho to us tab ki apni saaf line. Galat saal par 'Financial year: likho jaise 2026-27'. Report check: tiles = website; All individuals ka jod = tiles; cut = bills + payments + salary; to deposit = before + cut − deposited. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Salary TDS — Govt ko dena baaki

`salary-tds-pending` · group: Government money · Phase 2

1. **Naam:** Salary TDS — Govt ko dena baaki
2. **Pata:** website par: /reports/tds-register → Salary TDS → Deposit Salary TDS (list). Pipeline: `GET /api/owner-app/v1/reports/salary-tds-pending`. Website ka apna address (jahan se number aata hai): `/api/salary-tds/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har salary slip jiska Salary TDS aaj tak Govt ko jama nahi hua: staff, mahina, site, rakam, aur jama kyun nahi ho sakta (agar ruka hai).
5. **Iraada:** Salary TDS jama karne se pehle dekhna ki kitna aur kis-kis ka baaki hai.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Salary month | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Khaali = sab mahine. Chunne ke liye `applied.choices.month` (sirf woh mahine jinka TDS baaki hai). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Total = lines ka jod. Yeh aaj tak ka haal hai (koi period nahi). Jama karna (challan, bank) website se hota hai; app se nahi.
8. **Global lists aur levels:** levels: Company → Slip.
   - `month` (Salary month): report ki apni list — website par: **sirf woh mahine jinka Salary TDS baaki hai**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 3/3 check OK; Test company B (Owner): 3/3 check OK; Test company C, badi (Owner): 3/3 check OK; Test company D, wallet + PC (Owner): 3/3 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch baaki na ho to 'Is mahine ka koi Salary TDS jama karna baaki nahi.' Report check: total = website; lines ka jod = total. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Tax Summary (GST + TDS)

`tax-summary` · group: Government money · Phase 2

1. **Naam:** Tax Summary (GST + TDS)
2. **Pata:** website par: /reports/advanced → Financial → Tax Summary. Pipeline: `GET /api/owner-app/v1/reports/tax-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/tax-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Kharid par GST (bill-wise), party ke bill par kata / jama / baaki Individual TDS, Salary TDS (kata / jama / baaki), aur Govt receipt par kate TDS / GST / other jo wapas lene hain.
5. **Iraada:** GST aur TDS ka poora haal ek panne par.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `period` | Period | diye gaye me se ek | `fy`, `year`, `quarter`, `month`, `week`, `today` | owner chunta hai | Tareekh likhne par period nahi lagta (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali + To bhara = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali + From bhara = aaj tak. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Teen cheezein alag hain aur kabhi netted nahi: (1) kharid ka GST — document ka tax, (2) Individual / Salary TDS — hamari Govt ko dendaari, (3) Govt receipt ki katauti — hamara lena. 'Needs review' = jin sources ki history adhoori hai; unka jod andaze se nahi lagta. Yeh GST return ya filing ka certificate nahi hai (website ki apni line).
8. **Global lists aur levels:** levels: Company (tiles) → Purchase bill / tax event / Govt receipt event.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 21/21 check OK; Test company B (Owner): 21/21 check OK; Test company C, badi (Owner): 21/21 check OK; Test company D, wallet + PC (Owner): 21/21 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: tiles = website; GST on purchases = bills ka jod; har table ki ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Employee tracking

### Employee Tracking · Roz ki report

`employee-tracking` · group: Employee tracking · Phase 2

1. **Naam:** Employee Tracking · Roz ki report
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/daily`, `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har employee ka din: kitna samay kaam kiya, kitni entries banayi, checking me kitni galtiyan pakdi gayi, kitni baar inactive raha aur kitne break liye. Sirf kaam ka samay ginta hai: 3 minute tak koi click, typing ya scroll nahi to ghadi ruk jaati hai aur woh gap 'inactive' me darj hota hai; 5 minute se zyada inactive = break. Din mein 7 ghante se kam = laal alert (Sunday chhutti).
5. **Iraada:** Roz subah dekhna ki kal team ne kitna aur kaisa kaam kiya; kaun 7 ghante se kam raha.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `mode` | Din / Hafta / Mahina | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa). |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai. |
   | `q` | Employee dhoondhiye | likha hua | — | owner chunta hai | Naam, designation ya phone se. |
   | `sort` | Kram | diye gaye me se ek | `default`, `time`, `break`, `idle`, `errors`, `entries`, `name` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Upar ke tiles sab employees ka jod hain (search se nahi badalte). Laal = 7 ghante se kam. Beete din ki report raat ko ban kar rakhi jaati hai; aaj ka din live hai. Sirf ginti dikhti hai, entry ki detail nahi.
8. **Global lists aur levels:** levels: Team → Employee.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Us din koi report na ho to 'Is din ke liye koi employee report nahi'. Aane wale din par 'Aane wale din ki report nahi hoti'. Report check: tiles = website ke rows ka jod; employees ki ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · one employee (Roz ki report)

`employee-tracking.person` · group: Employee tracking · Phase 2 · level of `employee-tracking`

1. **Naam:** Employee Tracking · one employee (Roz ki report)
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.person`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/daily`, `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ka card: Samay (pehli / aakhri baar, kul kaam, pehli / aakhri entry), kis section aur screen par kitna samay, entries ki ginti (type-wise, site-wise), checking me galtiyan, aur har inactive gap / break ka samay.
5. **Iraada:** Ek employee ka poora din ek jagah.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `mode` | Din / Hafta / Mahina | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa). |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai. |

7. **Kya samajhna hai:** Break = 5 minute se zyada inactive. '7 ghante me se' = kul kaam ÷ 7 ghante (100% se zyada nahi).
8. **Global lists aur levels:** levels: Employee.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Employee us din ki report me na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Sab employees

`employee-tracking.team` · group: Employee tracking · Phase 2

1. **Naam:** Employee Tracking · Sab employees
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.team`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Chune hue period me har employee: kul samay, average / din, aaj, laal din (kam + absent), checks, edits, photos.
5. **Iraada:** Poore hafte / mahine me team ka haal; kaun baar-baar kam raha.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `preset` | Period | diye gaye me se ek | `today`, `yesterday`, `week`, `last7`, `month`, `lastMonth`, `quarter`, `half`, `year` | owner chunta hai | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `group` | Din-wise / Hafta-wise / Mahina-wise | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
   | `q` | Employee dhoondhiye | likha hua | — | owner chunta hai | Naam, designation ya phone se. |
   | `only_alerts` | Sirf laal wale | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Laal din = 7 ghante se kam din + absent din (Sunday aur chalta hua din nahi ginte). Tiles server ka jod hain (search se nahi badalte).
8. **Global lists aur levels:** levels: Team → Employee → Day.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** From > To par saaf error. Tracking shuru na hui ho to uski line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · one employee's days

`employee-tracking.days` · group: Employee tracking · Phase 2 · level of `employee-tracking.team`

1. **Naam:** Employee Tracking · one employee's days
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.days`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ke din (ya hafte / mahine): haal, samay, pehli–aakhri baar, checks, edits, photos, break.
5. **Iraada:** Kis din kam kaam hua.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `preset` | Period | diye gaye me se ek | `today`, `yesterday`, `week`, `last7`, `month`, `lastMonth`, `quarter`, `half`, `year` | owner chunta hai | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `group` | Din-wise / Hafta-wise / Mahina-wise | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Hafta / mahina ka jod = us ke dinon ka jod; average sirf kaam ke dinon ka.
8. **Global lists aur levels:** levels: Employee → Week / Month → Day.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Koi din na ho to saaf line. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · one day

`employee-tracking.day` · group: Employee tracking · Phase 2 · level of `employee-tracking.days`

1. **Naam:** Employee Tracking · one day
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.day`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/summary`, `/api/employee-tracking/me`, `/api/employee-tracking/timeline`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek din: kis screen par kitna samay, kya check kiya (module-wise), har inactive gap aur break, kya edit kiya aur kaunsi photo lagayi.
5. **Iraada:** Ek din ki poori kahani.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) |  |
   | `own` | Apna din | haan / nahi (1 / 0) | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Team dekhne ka haq na ho to sirf apna din khulta hai (website jaisa).
8. **Global lists aur levels:** levels: Day → Checks / edits.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Doosre ka din bina haq ke: 'Sirf apna samay dekh sakte hain'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · checking decisions of a day

`employee-tracking.checks` · group: Employee tracking · Phase 2 · level of `employee-tracking.day`

1. **Naam:** Employee Tracking · checking decisions of a day
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.checks`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/checks`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ne ek din me jo-jo check kiya: samay, module, kya kiya, comment, kitni der dekha.
5. **Iraada:** Checker ne dhyan se dekha ya nahi.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** 'roka gaya' = 30 second se pehle ya tick ke bina check karne ki koshish.
8. **Global lists aur levels:** levels: Checking decision.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Kuch na ho to 'Is din koi checking nahi.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · edits and photos of a day

`employee-tracking.activity` · group: Employee tracking · Phase 2 · level of `employee-tracking.day`

1. **Naam:** Employee Tracking · edits and photos of a day
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.activity`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/activity`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek employee ne ek din me kya banaya / badla / hataya (purana → naya) aur kaunsi photo ya PDF lagayi / hatayi.
5. **Iraada:** Kisne kya badla.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `user` | Employee | ek chunna hai | global list `users` | app khud bhejta hai (tap se) |  |
   | `day` | Din | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Ek save = ek line; 'Saath mein' = us save se jo doosre record bhi badle.
8. **Global lists aur levels:** levels: Edit / photo.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** is level ka milaan uski upar wali report ke check me hota hai (`04-MILAAN.md`).
10. **Error check:** Doosre ka kaam bina haq ke: 'Sirf apna kaam dekh sakte hain'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Monday report

`employee-tracking.weekly` · group: Employee tracking · Phase 2

1. **Naam:** Employee Tracking · Monday report
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.weekly`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/weekly-report`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Wahi report jo har Monday mail me jaati hai: har employee ki haziri, kul samay, average, laal din, entries, galti (mili / sudhari), checked entry badli, score.
5. **Iraada:** Hafte bhar ka team ka kaam ek table me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `week` | Hafta (Monday se Sunday) | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Us hafte ka Monday (YYYY-MM-DD). Khaali = pichhla poora hafta. Chunne ke liye `applied.choices.week` (pichhle 12 hafte). |

7. **Kya samajhna hai:** Jinhe dhyan chahiye (kam score) woh sabse upar. Upar ki line batati hai ki us hafte ki mail gayi ya nahi.
8. **Global lists aur levels:** levels: Team.
   - `week` (Hafta (Monday se Sunday)): report ki apni list — website par: **chalta hafta + pichhle 12 hafte**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Galat hafta: 'Hafta Monday se shuru hota hai aur aane wala nahi ho sakta'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Mera samay

`employee-tracking.me` · group: Employee tracking · Phase 2

1. **Naam:** Employee Tracking · Mera samay
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.me`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/me`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Sign-in kiye hue vyakti ka apna samay, din-wise. Kisi aur ka nahi.
5. **Iraada:** Employee khud dekhe ki usne kitna kaam kiya.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `preset` | Period | diye gaye me se ek | `today`, `yesterday`, `week`, `last7`, `month`, `lastMonth`, `quarter`, `half`, `year` | owner chunta hai | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `group` | Din-wise / Hafta-wise / Mahina-wise | diye gaye me se ek | `day`, `week`, `month` | owner chunta hai | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Owner ka samay track nahi hota; owner ko yahan wahi line dikhti hai.
8. **Global lists aur levels:** levels: Me → Week / Month → Day.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 1/1 check OK; Test company B (Owner): 1/1 check OK; Test company C, badi (Owner): 1/1 check OK; Test company D, wallet + PC (Owner): 1/1 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Owner ke liye: 'Owner ka samay track nahi hota.' Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Employee Tracking · Mahine ka score

`employee-tracking.score` · group: Employee tracking · Phase 2

1. **Naam:** Employee Tracking · Mahine ka score
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking.score`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/score`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har employee ka ek number, 100 me se: Samay 40 + Haziri 20 + Sahi kaam 30 + Galti sudhaar 10 − checked entry badalne ki katauti.
5. **Iraada:** Mahine bhar ka kaam ek number me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Mahina | likha hua | — | owner chunta hai | YYYY-MM. Khaali = chalta mahina. |

7. **Kya samajhna hai:** Sabko sabka score dikhta hai (owner ka niyam). Har employee ke hisse us ke panne (`entities`) me hain; table ki line ka `entity` us panne ki key hai.
8. **Global lists aur levels:** levels: Team → Employee (score ke hisse).
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 2/2 check OK; Test company B (Owner): 2/2 check OK; Test company C, badi (Owner): 2/2 check OK; Test company D, wallet + PC (Owner): 2/2 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Aane wale mahine par 'Aane wale mahine ka score nahi hota'. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Global history

### Global history

`global-history` · group: Global history · Phase 2

1. **Naam:** Global history
2. **Pata:** website par: /admin/audit-logs. Pipeline: `GET /api/owner-app/v1/reports/global-history`. Website ka apna address (jahan se number aata hai): `/api/global-audit`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company me hua har badlaav, naya sabse upar: kisne, kab, kya kiya (created / updated / deleted), kis module ke kis record par, kis IP se, aur har badle field ka purana aur naya maan.
5. **Iraada:** Kisne kya badla, yeh pakadna; kisi ek record ki poori kahani dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `actor` | Employee | ek chunna hai | global list `users` | owner chunta hai | Khaali = sab employees. |
   | `module` | Module | likha hua | — | owner chunta hai | Website par yeh likhne wala box hai (list nahi): record ki kism ka andar ka naam, jaise bills, payments, users. Khaali = sab. |
   | `record_id` | Record ID | likha hua | — | owner chunta hai | Ek hi record ki history. Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `before_time` | Earlier changes (cursor) | likha hua | — | app khud bhejta hai (tap se) |  |
   | `before_id` | Earlier changes (cursor) | likha hua | — | app khud bhejta hai (tap se) |  |
   | `limit` | Changes per page (25, max 100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Sirf Owner aur Super Admin ke liye (website jaisa). 25-25 karke aata hai: agle panne ke liye table ke `page.after` ke dono maan (`before_time`, `before_id`) wapas bhejo. Har line ka `entity` us badlaav ke panne (`entities`) ki key hai, jisme badle hue fields hain. Password / PIN / token jaise fields ka maan kabhi nahi aata ('[hidden]' ya '[REDACTED]').
8. **Global lists aur levels:** levels: Company → Change (changed fields).
   - `actor` (Employee): global list `users` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 4/4 check OK; Test company B (Owner): 4/4 check OK; Test company C, badi (Owner): 4/4 check OK; Test company D, wallet + PC (Owner): 4/4 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na mile to 'No tracked changes match these filters.' Galat tareekh par 'Invalid date range'. Report check: pehle panne ke badlaav = website ke badlaav, usi kram me. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Checking dashboard

### Checking dashboard (sirf dekhna)

`checking` · group: Checking dashboard · Phase 2

1. **Naam:** Checking dashboard (sirf dekhna)
2. **Pata:** website par: /checking. Pipeline: `GET /api/owner-app/v1/reports/checking`. Website ka apna address (jahan se number aata hai): `/api/checking/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Kitni entries check hona baaki hain: kul ginti, 'All Pending' (unchecked) aur '2nd Opinion' (flagged) alag, type-wise ginti, aur list — sabse purani pehle.
5. **Iraada:** Checking ka bojh dekhna: kya atka hai, kab se, kis site aur kis type ka.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `view` | All Pending / 2nd Opinion | diye gaye me se ek | `all`, `flagged` | owner chunta hai |  |
   | `module` | Module | ek chunna hai | global list `modules` | owner chunta hai | Khaali = All Modules. Jawab ke `applied.choices.module` me har type ke saath uski ginti bhi hai. |
   | `sites` | Sites | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai | Khaali = All Sites. Chunne ke liye `applied.choices.sites`: aapki sites + waiting entries ki sites. |
   | `q` | Search ref no, party... | likha hua | — | owner chunta hai | Ref no, challan / vehicle no, party, site, remarks, 2nd Opinion reason. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `legacy` | Purani: check nahi hui | haan / nahi (1 / 0) | — | owner chunta hai | Purani entries jo checking ka niyam aane se pehle ki hain. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (50) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** 'All Pending' me sirf unchecked; pehla Reject ya Flag hui entries sirf '2nd Opinion' me (doosra checker faisla karta hai). Ek type ki 500 se zyada entries waiting hon to sabse purani 500 hi aati hain aur upar line batati hai kitni aur baaki hain. List 50-50 karke (website jaisa). App se koi entry kholi, pass ya flag nahi hoti — woh sirf website par.
8. **Global lists aur levels:** levels: Company (ginti) → Module → Entry (list).
   - `module` (Module): global list `modules` — website par poori: **haan — har entry type, ginti ke saath**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): report ki apni list — website par: **aapki sites + jin sites ki entry waiting hai**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 5/5 check OK; Test company B (Owner): 5/5 check OK; Test company C, badi (Owner): 5/5 check OK; Test company D, wallet + PC (Owner): 5/5 check OK (01 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'No unchecked entries pending verification.' / 'No entries need 2nd opinion right now.' Report check: Unchecked ki ginti, All Pending, 2nd Opinion aur type-wise ginti = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Registers

### Bills Register

`register.bills` · group: Registers · Phase 2

1. **Naam:** Bills Register
2. **Pata:** website par: /reports/detailed → Bills. Pipeline: `GET /api/owner-app/v1/reports/register.bills`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/bills`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.bills/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.
5. **Iraada:** Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `bill_types` | Bill types | kai chun sakte hain | `supplier_bill`, `subcontractor_bill`, `labour_bill`, `staff_claim`, `office_expense`, `site_transfer_bill` | owner chunta hai | Khaali = sab. |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100, sabse zyada 200) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Total Amount = Invoice value. Site Transfer Bill list me grey hai, total me nahi (website jaisa). Kram: nayi tareekh upar.
8. **Global lists aur levels:** levels: Company (tiles) → Bill.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 16/16 check OK; Test company W, wallet (Owner): 16/16 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Payments Register

`register.payments` · group: Registers · Phase 2

1. **Naam:** Payments Register
2. **Pata:** website par: /reports/detailed → Payments. Pipeline: `GET /api/owner-app/v1/reports/register.payments`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/payments`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.payments/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.
5. **Iraada:** Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `party_types` | Individual types | kai chun sakte hain | global list `party-types` | owner chunta hai | Khaali = sab. |
   | `modes` | Payment mode | kai chun sakte hain | `cash`, `bank`, `upi`, `cheque`, `neft`, `rtgs` | owner chunta hai | Khaali = sab. |
   | `banks` | Banks | kai chun sakte hain | global list `bank-accounts` | owner chunta hai | Khaali = sab bank. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100, sabse zyada 200) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Total Amount = Net paid = Paid − Reversed − Refund. Minus line = reversal / refund.
8. **Global lists aur levels:** levels: Company (tiles) → Payment → Bank-wise.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Individual types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `banks` (Banks): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 17/17 check OK; Test company W, wallet (Owner): 17/17 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Supplier Challan Register

`register.challans` · group: Registers · Phase 2

1. **Naam:** Supplier Challan Register
2. **Pata:** website par: /reports/detailed → Challans. Pipeline: `GET /api/owner-app/v1/reports/register.challans`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/challans`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.challans/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.
5. **Iraada:** Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai | Khaali = sab. |
   | `challan_status` | Challan status | kai chun sakte hain | `pending`, `approved`, `converted` | owner chunta hai | Khaali = sab. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100, sabse zyada 200) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Total Amount = Challan value. Internal transfer challan list me hai, total me nahi.
8. **Global lists aur levels:** levels: Company (tiles) → Challan.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 13/13 check OK; Test company W, wallet (Owner): 13/13 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Govt Receipts (RA) Register

`register.govt-receipts` · group: Registers · Phase 2

1. **Naam:** Govt Receipts (RA) Register
2. **Pata:** website par: /reports/detailed → Govt Receipts. Pipeline: `GET /api/owner-app/v1/reports/register.govt-receipts`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/receipts`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.govt-receipts/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).
5. **Iraada:** Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Positions = end date tak ka haal; movements = period ki har ghatna (minus = reversal).
8. **Global lists aur levels:** levels: Company (tiles) → Receipt position → Period movement.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 30/30 check OK; Test company W, wallet (Owner): 30/30 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Other Income Register

`register.other-income` · group: Registers · Phase 2

1. **Naam:** Other Income Register
2. **Pata:** website par: /reports/detailed → Other Income. Pipeline: `GET /api/owner-app/v1/reports/register.other-income`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/other-income`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.other-income/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.
5. **Iraada:** Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `income_sources` | Income source | kai chun sakte hain | global list `income-sources` | owner chunta hai | Khaali = sab. Website ke apne source naam. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Other income = Cash + Bank. Site wale ko sirf apni site ki entries (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Entry → Source / site / mode / month.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `income_sources` (Income source): global list `income-sources` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 28/28 check OK; Test company W, wallet (Owner): 17/17 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Daily Kharch Register

`register.daily-kharch` · group: Registers · Phase 2

1. **Naam:** Daily Kharch Register
2. **Pata:** website par: /reports/detailed → Other Expenses → Daily kharch. Pipeline: `GET /api/owner-app/v1/reports/register.daily-kharch`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/total-expense?expense_types=daily_kharch`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.daily-kharch/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.
5. **Iraada:** Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `checked` | Checking | diye gaye me se ek | `checked`, `unchecked` | owner chunta hai | Khaali = sab (website ka 'all'). |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Reject hui entry jod me nahi (website jaisa). Minus line = reverse hui entry.
8. **Global lists aur levels:** levels: Company (tiles) → Entry → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 10/10 check OK; Test company W, wallet (Owner): 12/12 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Transfer Register

`register.site-transfers` · group: Registers · Phase 2

1. **Naam:** Site Transfer Register
2. **Pata:** website par: /reports/detailed → Site Transfers. Pipeline: `GET /api/owner-app/v1/reports/register.site-transfers`. Website ka apna address (jahan se number aata hai): `/api/detailed-reports/site-transfers`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.site-transfers/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.
5. **Iraada:** Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Any site (from ya to) | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = sab. |
   | `from_sites` | From sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = sab. |
   | `to_sites` | To sites | kai chun sakte hain | global list `sites` | owner chunta hai | Khaali = sab. |
   | `statuses` | Status | kai chun sakte hain | `pending`, `in_transit`, `completed`, `cancelled` | owner chunta hai | Khaali = sab. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is financial year ki 1 April (website ka 'This FY'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `keyword` | Search | likha hua | — | owner chunta hai | Website ka apna search box (number, party, remarks). |
   | `amount_min` | Amount from | number | — | owner chunta hai |  |
   | `amount_max` | Amount up to | number | — | owner chunta hai |  |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Company profit par asar 0: maal company ke andar hi ghooma (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Transfer → Item.
   - `sites` (Any site (from ya to)): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `from_sites` (From sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `to_sites` (To sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 18/18 check OK; Test company W, wallet (Owner): 13/13 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa). Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Salary Register

`register.salary` · group: Registers · Phase 2

1. **Naam:** Salary Register
2. **Pata:** website par: /salary → Reports → S01 Salary Register (+ /reports/detailed → Salary Payments). Pipeline: `GET /api/owner-app/v1/reports/register.salary`. Website ka apna address (jahan se number aata hai): `/api/salary-v2/reports/salary-register`, `/api/detailed-reports/salary-payments`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.salary/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).
5. **Iraada:** Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Salary month | likha hua | — | owner chunta hai | YYYY-MM. Khaali = sab mahine. |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se (website jaisa). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai | Khaali = aapki sab sites. |
   | `designation` | Designation | likha hua | — | owner chunta hai |  |
   | `payment_status` | Payment status | diye gaye me se ek | `paid`, `partial`, `unpaid` | owner chunta hai |  |
   | `search` | Search | likha hua | — | owner chunta hai | Website ka search box (staff ka naam). |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Net payable − Paid = Due. Employer PF / ESI CTC me judte hain, staff ko milne wale me nahi. Payment list Detailed Reports ke haq se.
8. **Global lists aur levels:** levels: Company (tiles) → Payslip → Payout.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 22/22 check OK; Test company W, wallet (Owner): 22/22 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Report check: tiles = website; slips = website; footer = website ka jod; Net payable − Paid = Due; payouts ka jod = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Labour Register

`register.labour` · group: Registers · Phase 2

1. **Naam:** Labour Register
2. **Pata:** website par: /labour-register → Entries. Pipeline: `GET /api/owner-app/v1/reports/register.labour`. Website ka apna address (jahan se number aata hai): `/api/labour-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.labour/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.
5. **Iraada:** Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `billed` | Bill | diye gaye me se ek | `false`, `true` | owner chunta hai | Khaali = sab. Tiles hamesha poore period ke (website jaisa). |
   | `checked` | Checking | diye gaye me se ek | `unchecked`, `checked`, `flagged`, `rejected` | owner chunta hai |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Kharcha payment par hota hai, entry par nahi (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 9/9 check OK; Test company W, wallet (Owner): 8/8 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Fee Register

`register.fee` · group: Registers · Phase 2

1. **Naam:** Fee Register
2. **Pata:** website par: /fee-register → Entries. Pipeline: `GET /api/owner-app/v1/reports/register.fee`. Website ka apna address (jahan se number aata hai): `/api/fee-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.fee/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.
5. **Iraada:** Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Rejected bill jod me nahi (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Fee bill.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 9/9 check OK; Test company W, wallet (Owner): 8/8 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Report check: tiles = website; Kul aur Fees = bills ka jod; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Kiraya Register

`register.kiraya` · group: Registers · Phase 2

1. **Naam:** Kiraya Register
2. **Pata:** website par: /kiraya-register → Istemal. Pipeline: `GET /api/owner-app/v1/reports/register.kiraya`. Website ka apna address (jahan se number aata hai): `/api/kiraya-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.kiraya/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.
5. **Iraada:** Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `billed` | Bill | diye gaye me se ek | `false`, `true` | owner chunta hai | Khaali = sab. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Rakam = istemal − katauti.
8. **Global lists aur levels:** levels: Company (tiles) → Istemal.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 10/10 check OK; Test company W, wallet (Owner): 9/9 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Trip Register

`register.trip` · group: Registers · Phase 2

1. **Naam:** Trip Register
2. **Pata:** website par: /trip-register → Trips. Pipeline: `GET /api/owner-app/v1/reports/register.trip`. Website ka apna address (jahan se number aata hai): `/api/trip-register/entries`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/register.trip/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.
5. **Iraada:** Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai | Khaali = sab. |
   | `billed` | Bill | diye gaye me se ek | `false`, `true` | owner chunta hai | Khaali = sab. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Rakam = bhaada − katauti.
8. **Global lists aur levels:** levels: Company (tiles) → Trip.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 10/10 check OK; Test company W, wallet (Owner): 9/9 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Stock Ledger

`stock-ledger` · group: Registers · Phase 2

1. **Naam:** Stock Ledger
2. **Pata:** website par: /inventory/stock-ledger. Pipeline: `GET /api/owner-app/v1/reports/stock-ledger`. Website ka apna address (jahan se number aata hai): `/api/inventory/stock-ledger-multi`. Excel / PDF (website jaisa, screen ke filters ke saath, har row): `GET /api/owner-app/v1/reports/stock-ledger/files/excel` / `.../files/pdf`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **bani hai**.
4. **Matlab:** Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.
5. **Iraada:** Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `items` | Items | kai chun sakte hain | global list `items` | owner chunta hai | Khaali = sab items. |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai | Koi site na chuno = aapki sab sites (website jaisa). |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = shuru se. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai | Khaali = aaj. |
   | `type` | Type | diye gaye me se ek | `grn_receive`, `bill_receive`, `consumption`, `issue`, `transfer_in`, `transfer_out`, `adjustment_plus`, `adjustment_minus`, `opening_stock` | owner chunta hai | Khaali = sab. |
   | `table` | Table to page | likha hua | — | app khud bhejta hai (tap se) |  |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Opening + In − Out = Closing (har item). Balance = us item ka chalta bacha (website jaisa).
8. **Global lists aur levels:** levels: Company (tiles) → Item → Ledger line.
   - `items` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company S (Owner): 5/5 check OK; Test company W, wallet (Owner): 5/5 check OK (11 Dec 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Kuch na ho to 'Is filter me koi stock entry nahi.' Report check: entries = website; har item opening + in − out = closing. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

