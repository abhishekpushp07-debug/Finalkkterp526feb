# 02 — Poori report list (har report ke 10 point)

> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ki apni report list se. Haath se mat badlo. Pipeline `owner-app/v1` · guide 1.0.0 · 30 Nov 2026.

Kul 32 report / level: 15 ki pipeline bani hai, 17 abhi baaki.

## Suchi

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
| Universal Report | Universal Report (paanchon books) | `universal-report` | 2 | abhi baaki |
| Books | Dues & Advance Book | `dues-advance-book` | 2 | abhi baaki |
| Books | Bank Book | `bank-book` | 2 | abhi baaki |
| Books | Cash Day Book | `cash-day-book` | 2 | abhi baaki |
| Books | Loan & Interest | `loan-interest-book` | 2 | abhi baaki |
| Books | Site Cost | `site-cost-book` | 2 | abhi baaki |
| Books | Audit (CA) book | `audit-book` | 2 | abhi baaki |
| Individual ledgers | Individual ledger (har type) | `ledger` | 2 | abhi baaki |
| Individual ledgers | Lender Statements (monthly) | `lender-statements` | 2 | abhi baaki |
| P2 reports | P2 reports (5) | `p2` | 2 | abhi baaki |
| PC reports | PC reports (4) | `pc` | 2 | abhi baaki |
| Government money | TDS Register | `tds-register` | 2 | abhi baaki |
| Government money | Salary TDS — Govt ko dena baaki | `salary-tds-pending` | 2 | abhi baaki |
| Government money | Tax Summary (GST + TDS) | `tax-summary` | 2 | abhi baaki |
| Employee tracking | Employee tracking | `employee-tracking` | 2 | abhi baaki |
| Global history | Global history | `global-history` | 2 | abhi baaki |
| Checking dashboard | Checking dashboard (sirf dekhna) | `checking` | 2 | abhi baaki |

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

7. **Kya samajhna hai:** Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense. Total Expense = Bill Value + Advance to Supplier + Total expense excl suppl + Site transfer kharcha. 'Supplier payment' aur 'FD / BG' sirf jaankari hain, kisi jod me nahi. Har site card ka jod Company card se milta hai, sirf site transfer ko chhod kar (dikhayi gayi sites ke beech ka transfer company card par cancel hota hai). 'Recognised Income' = Recognised Govt Revenue + Income from Source (yeh jod website ki screen khud lagati hai; pipeline wahi jod deta hai).
8. **Global lists aur levels:** levels: Company → Site → Tab (entries) → Entry.
   - `sites` (Site Filter): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
   | `field` | Tab | diye gaye me se ek | `bill_value`, `advance_to_supplier`, `non_supplier_cost`, `other_cost`, `pc_cost`, `total_cost`, `transfer_kharcha`, `total_expense`, `transfer_income`, `gross_received`, `income_from_source`, `cheque_received`, `retention_money`, `retention_outstanding`, `p2_receivables`, `bg_amount`, `interest_accrued`, `supplier_payment`, `transfer_net` | app khud bhejta hai (tap se) |  |
   | `site` | Site | ek chunna hai | global list `sites` | app khud bhejta hai (tap se) |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = is financial year ka 1 April. |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | app khud bhejta hai (tap se) | Khaali = aaj. |
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |
   | `q` | Search in rows | likha hua | — | owner chunta hai | The website's own search box for this table. |

7. **Kya samajhna hai:** Upar likha Total hi us tab ka number hai. Table ke rows us Total ko banate hain. 'Sirf jaankari' wale tab kisi jod me nahi jaate.
8. **Global lists aur levels:** levels: Entry.
   - Is report me chunne wali koi list nahi.
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 8/8 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 8/8 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Company-wide access na ho to: 'Company Insights needs company-wide access'. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Lender: loan principal + interest vs repayments. Staff: salary earned vs salary paid + advance. Type ka total us ke Individuals ka jod; Grand Total types ka jod (website ki screen khud jodti hai).
8. **Global lists aur levels:** levels: Company (grand total) → Individual type → Individual → Site.
   - `party_types` (Party Types): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `individuals` (Individuals): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sites` (Sites): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
   | `offset` | Rows to skip | number | — | app khud bhejta hai (tap se) |  |
   | `limit` | Rows per page (100) | number | — | app khud bhejta hai (tap se) |  |

7. **Kya samajhna hai:** Grand Total server ka apna number hai; search karne par dikhayi gayi parties ka jod (website jaisa).
8. **Global lists aur levels:** levels: Company (grand total) → Individual → Site.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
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
9. **Number ka milaan:** Test company A (Owner): 9/9 check OK; Test company B (Owner): 9/9 check OK; Test company C, badi (Owner): 9/9 check OK (30 Nov 2026). Poora saboot: `04-MILAAN.md`.
10. **Error check:** Period ka data na aaye to saaf line. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Universal Report

### Universal Report (paanchon books)

`universal-report` · group: Universal Report · Phase 2

1. **Naam:** Universal Report (paanchon books)
2. **Pata:** website par: /universal-report. Pipeline: `GET /api/owner-app/v1/reports/universal-report`. Website ka apna address (jahan se number aata hai): `/api/universal-report/*`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Ek hi book me poori company: 14 chapters, 5 tarah ki book (Whole-company, Finance, Site, Stock, Party).
5. **Iraada:** Mahine ya kisi bhi period ki poori report ek jagah padhna aur PDF bhejna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |
   | `party_types` | Individual types | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `category_ids` | Item categories | kai chun sakte hain | global list `item-categories` | owner chunta hai |  |
   | `item_ids` | Items | kai chun sakte hain | global list `items` | owner chunta hai |  |
   | `positions` | Due / Advance / Settled | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |
   | `due_above` | Due above | number | — | owner chunta hai |  |
   | `unpaid_days` | Not paid for N days | number | — | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `compare` | Comparison | diye gaye me se ek | — | owner chunta hai |  |
   | `unit` | Amount unit | diye gaye me se ek | — | owner chunta hai |  |
   | `sections` | Chapters | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |
   | `order` | Chapter order | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |
   | `card_site_ids` | Site cards | kai chun sakte hain | global list `sites` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Book → Chapter → Page (site / party / item / head / card).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `party_types` (Individual types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `category_ids` (Item categories): global list `item-categories` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `item_ids` (Items): global list `items` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `positions` (Due / Advance / Settled): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `sections` (Chapters): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `order` (Chapter order): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
   - `card_site_ids` (Site cards): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Books

### Dues & Advance Book

`dues-advance-book` · group: Books · Phase 2

1. **Naam:** Dues & Advance Book
2. **Pata:** website par: /dues-advance-book. Pipeline: `GET /api/owner-app/v1/reports/dues-advance-book`. Website ka apna address (jahan se number aata hai): `/api/dues-advance-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Har party ka ledger balance: kis ko dena hai, kis ke paas advance hai.
5. **Iraada:** Dues aur advance ki poori kitaab.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party_types` | Individual types | kai chun sakte hain | global list `party-types` | owner chunta hai |  |
   | `parties` | Individuals | kai chun sakte hain | global list `parties` | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `show` | Show | diye gaye me se ek | — | owner chunta hai |  |
   | `hide_settled` | Hide settled | haan / nahi (1 / 0) | — | owner chunta hai |  |
   | `sort` | Sort | diye gaye me se ek | — | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Individual type → Individual → Site.
   - `party_types` (Individual types): global list `party-types` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `parties` (Individuals): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Bank Book

`bank-book` · group: Books · Phase 2

1. **Naam:** Bank Book
2. **Pata:** website par: /reports/bank-book. Pipeline: `GET /api/owner-app/v1/reports/bank-book`. Website ka apna address (jahan se number aata hai): `/api/source-reports/bank-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Ek bank account ki poori kitaab: opening, har aana-jaana, closing.
5. **Iraada:** Bank ka balance aur har entry dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `bank` | Bank account | ek chunna hai | global list `bank-accounts` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Bank account → Entry.
   - `bank` (Bank account): global list `bank-accounts` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Cash Day Book

`cash-day-book` · group: Books · Phase 2

1. **Naam:** Cash Day Book
2. **Pata:** website par: /reports/cash-day-book. Pipeline: `GET /api/owner-app/v1/reports/cash-day-book`. Website ka apna address (jahan se number aata hai): `/api/reports/cash-day-book`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Roz ka cash: kitna aaya, kitna gaya, wallet ka opening aur closing.
5. **Iraada:** Cash par roz nazar.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Site → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Loan & Interest

`loan-interest-book` · group: Books · Phase 2

1. **Naam:** Loan & Interest
2. **Pata:** website par: /reports/loan-interest. Pipeline: `GET /api/owner-app/v1/reports/loan-interest-book`. Website ka apna address (jahan se number aata hai): `/api/source-reports/loan-interest`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Har loan ka principal, period ka interest (bana aur diya), baaki.
5. **Iraada:** Loan aur byaaj ka hisaab.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `loan` | Loan | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Loan.
   - `loan` (Loan): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Site Cost

`site-cost-book` · group: Books · Phase 2

1. **Naam:** Site Cost
2. **Pata:** website par: /reports/site-cost. Pipeline: `GET /api/owner-app/v1/reports/site-cost-book`. Website ka apna address (jahan se number aata hai): `/api/source-reports/site-cost`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Ek site ki kharid ka kharcha aur closing stock.
5. **Iraada:** Site ka maal ka kharcha.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `site` | Site | ek chunna hai | global list `sites` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Site.
   - `site` (Site): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Audit (CA) book

`audit-book` · group: Books · Phase 2

1. **Naam:** Audit (CA) book
2. **Pata:** website par: /audit-book. Pipeline: `GET /api/owner-app/v1/reports/audit-book`. Website ka apna address (jahan se number aata hai): `/api/audit-book`, `/api/audit-book/sections/{key}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** CA ke liye kitaab: GST wale bill, bank se gaya aur aaya paisa, section-wise.
5. **Iraada:** CA ko dene se pehle khud dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Section → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Individual ledgers

### Individual ledger (har type)

`ledger` · group: Individual ledgers · Phase 2

1. **Naam:** Individual ledger (har type)
2. **Pata:** website par: /ledgers. Pipeline: `GET /api/owner-app/v1/reports/ledger`. Website ka apna address (jahan se number aata hai): `/api/ledgers/{party_id}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Ek Individual (Supplier, Contractor, Lender, Staff ya koi bhi type) ka poora khaata.
5. **Iraada:** Kisi ek party ka poora len-den.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `party` | Individual | ek chunna hai | global list `parties` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Individual → Entry.
   - `party` (Individual): global list `parties` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Lender Statements (monthly)

`lender-statements` · group: Individual ledgers · Phase 2

1. **Naam:** Lender Statements (monthly)
2. **Pata:** website par: /loans/statements. Pipeline: `GET /api/owner-app/v1/reports/lender-statements`. Website ka apna address (jahan se number aata hai): `/api/lender-statements/months`, `/api/lender-statements/{month}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Har mahine ka lender statement.
5. **Iraada:** Lender ko dene wala mahine ka hisaab.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Month | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Month → Loan.
   - `month` (Month): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## P2 reports

### P2 reports (5)

`p2` · group: P2 reports · Phase 2

1. **Naam:** P2 reports (5)
2. **Pata:** website par: /reports/p2. Pipeline: `GET /api/owner-app/v1/reports/p2`. Website ka apna address (jahan se number aata hai): `/api/p2-reports/catalog`, `/api/p2-reports/*`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** P2 ki 5 reports: Deal Summary, Pending, Receipts Register, Commission Cost, Party Statement.
5. **Iraada:** P2 ka lena-dena.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `parties` | P2 parties | kai chun sakte hain | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `status` | Status | diye gaye me se ek | — | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Deal / receipt.
   - `parties` (P2 parties): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## PC reports

### PC reports (4)

`pc` · group: PC reports · Phase 2

1. **Naam:** PC reports (4)
2. **Pata:** website par: /pc/reports. Pipeline: `GET /api/owner-app/v1/reports/pc`. Website ka apna address (jahan se number aata hai): `/api/pc/reports/{kind}`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** PC ki 4 reports: Register, Site-wise, Officer-wise, Summary.
5. **Iraada:** PC ka poora hisaab.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |
   | `officer` | Govt officer | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Site / officer → Entry.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `officer` (Govt officer): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Government money

### TDS Register

`tds-register` · group: Government money · Phase 2

1. **Naam:** TDS Register
2. **Pata:** website par: /reports/tds-register. Pipeline: `GET /api/owner-app/v1/reports/tds-register`. Website ka apna address (jahan se number aata hai): `/api/reports/tds-register`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Individual TDS: bill se, payment se, salary se; kitna jama hua, kitna Govt ko dena baaki.
5. **Iraada:** TDS ka poora register.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `fy` | Financial year | diye gaye me se ek | — | owner chunta hai |  |
   | `quarter` | Quarter | diye gaye me se ek | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Individual / bill / payment / salary / deposit.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Salary TDS — Govt ko dena baaki

`salary-tds-pending` · group: Government money · Phase 2

1. **Naam:** Salary TDS — Govt ko dena baaki
2. **Pata:** website par: /reports/tds-register (Salary TDS). Pipeline: `GET /api/owner-app/v1/reports/salary-tds-pending`. Website ka apna address (jahan se number aata hai): `/api/salary-tds/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Salary se kata TDS jo abhi Govt ko jama nahi hua.
5. **Iraada:** Salary TDS jama karne se pehle dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `month` | Month | ek chunna hai | report ki apni list (jawab ke `applied.choices` me) | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Slip.
   - `month` (Month): report ki apni list — website par: **sirf woh naam jo is report me aaye hain**; pipeline me: **wahi naam** (`applied.choices`).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

### Tax Summary (GST + TDS)

`tax-summary` · group: Government money · Phase 2

1. **Naam:** Tax Summary (GST + TDS)
2. **Pata:** website par: /reports/advanced → Tax Summary. Pipeline: `GET /api/owner-app/v1/reports/tax-summary`. Website ka apna address (jahan se number aata hai): `/api/reports/financial/tax-summary`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Kharid par GST, TDS kata / jama / baaki, Govt receipt par kata tax.
5. **Iraada:** Tax ka poora haal.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `sites` | Sites | kai chun sakte hain | global list `sites` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Document / event.
   - `sites` (Sites): global list `sites` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Employee tracking

### Employee tracking

`employee-tracking` · group: Employee tracking · Phase 2

1. **Naam:** Employee tracking
2. **Pata:** website par: /employee-tracking. Pipeline: `GET /api/owner-app/v1/reports/employee-tracking`. Website ka apna address (jahan se number aata hai): `/api/employee-tracking/*`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Har employee ka samay, haazri, entries, checking aur score.
5. **Iraada:** Team ka kaam dekhna.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `user` | Staff / user | ek chunna hai | global list `users` | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Team → Employee → Day.
   - `user` (Staff / user): global list `users` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Global history

### Global history

`global-history` · group: Global history · Phase 2

1. **Naam:** Global history
2. **Pata:** website par: /admin/audit-logs. Pipeline: `GET /api/owner-app/v1/reports/global-history`. Website ka apna address (jahan se number aata hai): `/api/global-audit`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Kisne, kab, kya badla.
5. **Iraada:** Har badlaav ka record.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `module` | Module | ek chunna hai | global list `modules` | owner chunta hai |  |
   | `actor` | User | ek chunna hai | global list `users` | owner chunta hai |  |
   | `date_from` | From | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |
   | `date_to` | To | tareekh (YYYY-MM-DD) | — | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company → Event.
   - `module` (Module): global list `modules` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
   - `actor` (User): global list `users` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

## Checking dashboard

### Checking dashboard (sirf dekhna)

`checking` · group: Checking dashboard · Phase 2

1. **Naam:** Checking dashboard (sirf dekhna)
2. **Pata:** website par: /checking. Pipeline: `GET /api/owner-app/v1/reports/checking`. Website ka apna address (jahan se number aata hai): `/api/checking/pending`.
3. **Pipeline kaun banata hai:** yeh project (website wala agent), App Agent se pehle. Sthiti: **abhi baaki (Phase 2)**.
4. **Matlab:** Kitni entries check hona baaki hain, kis type ki.
5. **Iraada:** Checking ka bojh dekhna. App se Pass / Flag nahi hota.
6. **Filters:**

   | key | website par naam | kaisa | kahan se bharta hai | kaun bhejta hai | note |
   |---|---|---|---|---|---|
   | `module` | Module | ek chunna hai | global list `modules` | owner chunta hai |  |
   | `q` | Search | likha hua | — | owner chunta hai |  |

7. **Kya samajhna hai:** Pipeline banne par likha jayega.
8. **Global lists aur levels:** levels: Company (ginti) → Module → Entry.
   - `module` (Module): global list `modules` — website par poori: **haan**; pipeline me poori: **haan** (50-50, search ke saath).
9. **Number ka milaan:** pipeline banne par.
10. **Error check:** Pipeline banne par likha jayega. Report na khule to pipeline `detail` me ek saaf line deta hai; app wahi line aur "Try again" dikhata hai, koi number nahi.

