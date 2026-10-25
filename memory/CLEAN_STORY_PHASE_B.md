# Clean story Phase B — fixed business journal before execution

Continue ONLY existing Journey Construction **JO2026** using `test_reports/clean_story/manifest.json`. No new company, no resets, no negative/concurrency probes. Keep Phase A evidence as a saved checkpoint: adding later-entered January events legitimately changes the full January bank book; do not pretend its old ₹440,000 prefix-of-journal balance remains the final month close.

## Scope and actors
Finish genuine events for remaining external people: Harish, Omar, Rakesh, Vikram, Asha, Salim, Pooja, Deepak, Lata, Neel, Ananya, Priya, Bhavesh. Existing true staff actors: Meera bills/payroll/FD/loan/deal setup, Kavita payments/receipts, supervisors/Mohan receipt/consumption, Iqbal checking, Dev reports. Owner only creates missing masters and grants specific needed existing permissions, never SuperAdmin. Site-restricted actors cannot silently fall back to owner tokens.

External parties must reflect native type: material suppliers, subcontractor, labour_contractor, staff, lender and P2 counterparty as supported. If party/bill/payment type codes differ, select the semantically correct registered code and document it; do not label every party supplier just to bypass validation. Neel's bank account/FD-BG and Ananya's project/client/receipt are genuine native representations, not unused placeholder identities.

## Frozen events
All dates in2026. Reuse the SAME operating bank opened500000 and PhaseA sites/items.

| Key | Date | Event | Amount / expected |
|---|---|---|---|
| B01 | Jan01 | Lata loan contract + explicit drawdown to operating bank | Principal100000, annual12%,ACTUAL/365,MONTHLY,tenure3months |
| B02 | Jan16 | Lata principal repayment | 25000 bank, interestallocation0 |
| B03 | Jan31 | Lata interest payment | 400 bank, principalallocation0 |
| B04 | Jan20 | Ananya RA receipt | Gross200000−TDS4000−GSTwithholding4000−retention10000−other2000 = bank180000 |
| B05 | Jan13 | Harish material diesel bill at siteB | 50litres×100=5000,zeroGST |
| B06 | Jan14 | Harish settlement and Nisha diesel consumption | Pay5000bank; consume50litres; finaldieselquantity0 |
| B07 | Jan14 | Omar road-site transport service bill | 3000; explicitly non-material/free-text service, NO physicalstock |
| B08 | Jan15 | Omar settlement | 3000bank; dues0 |
| B09 | Jan16 | Rakesh equipment hire service bill | 12000; NO physicalstock |
| B10 | Jan20 / Feb20 | Rakesh partial then final | 4000+8000bank; dues0 |
| B11 | Jan17 | Vikram civil subcontract bill | 30000; retention3000 included within payable, not extraexpense |
| B12 | Jan25 | Vikram partial settlement | 17000bank; totaldues13000, including3000retention |
| B13 | Jan18 / Jan19 | Asha electrical service bill corrected in place | 9000→8000, no duplicateddocument orphysicalstock |
| B14 | Feb02 | Asha settlement | 8000bank; dues0 |
| B15 | Jan19 | Salim labour contractor bill | 10000; no physicalstock |
| B16 | Jan22 | Salim partial settlement | 6000bank; dues4000 |
| B17 | Jan10 | Deepak salary advance via generalstaff payment before payroll | 3000bank, no linkedslip; one advance only |
| B18 | Jan31 | January payroll for Pooja and Deepak | Detailed expectations below |
| B19 | Jan31 / Feb10 | Pooja January partial/final payments | 20000+29000bank; Januarydues0 |
| B20 | Jan31 | Deepak January salary payment | 20000bank; Januaryremaining6400 after correct advance recovery |
| B21 | Feb28 / Mar31 | February and March payroll | Both unpaid; do not invent fake settlements |
| B22 | Jan20 | Neel FD/security deposit | Principal50000bank, startJan20,maturityDec31,annual6%, fundedfromsamebank |
| B23 | Jan20 | BG linked to this FD | Guarantee20000,FDlien20000,fee1000bank; NO second20000 cashwithdrawal |
| B24 | Feb01 | Priya P2 deal/receivable and actual bankreceipt | Grossreceivable20000,zeroGST/TDS,commission/counterpartyexpense15000,receive20000bank |
| B25 | Feb03 | Explicit Priya commission settlement | 15000bank; link/narrative toB24. AccruedP2expense is NOT a second cashoutflow |
| B26 | Feb10 | Bhavesh scrap sale other-income receipt | 2500bank atsiteA |

## Payroll conventions frozen BEFORE writes
Use app's current explicit sample payroll convention, not a claim about statutory compliance: base +10%HRA −12%PF, ESIoff. Pooja base50000: gross55000,PF6000,net49000 eachmonth. Deepak base30000: gross33000,PF3600,ordinarynet29400. January alone has3000 advance recovery (real B17 advance), so January payslipnet26400. February/Marchnet29400 each. Do NOT invent penalty amounts or change base to fit expected results.

Advances must be recovered ONCE: Deepak paid3000advance +20000salary against earned29400 means Januarybalance6400, NOT3400. Across3months Deepak balance65200; Pooja98000; totalstaffdues163200. Six salaryslips; repeatedpayrollrun shouldskip, notduplicate. Correct salaryledger/paymentssummary/pending-slips/homeKPI/export comparisons must respect eachfield's documented accrued-vs-net-payable meaning. If unsupported, flag defect rather than droppingadvanceflow.

## Independent finance checkpoints
- Lata: Janinterest887.67,Feb690.41,Mar764.38; interestpaid400; totalunpaid1942.46; principal75000. Principal is not operatingprofit.
- Ananya: cash180000, taxdeductions8000,retention10000,otherdeductions2000. Gross/net distinct; no duplicate200000+180000 income.
- FD: asset50000, BGexposure20000, lien20000, fee1000. Deposit/lien is not ordinaryexpense. Future accruedFDinterest is not a received bankcredit. Existing auto-FD-interest code may misclassify receipts—capturegap explicitly, do not silently use it to change bankexpected.
- Priya: receivable20000,receipt20000,remaining0; attributableexpense15000; P2margin5000. Do not countcommissionaccrual and itssettlementtwice as expense/cash.
- Services add NO inventory units. Diesel ends0. PhaseA cement65/value26000,steel1450/value106000,sand200/value20000 unchanged.
- Supplierdues Suresh18380,Farida76000,Harish0,Omar0,Rakesh0,Vikram13000,Asha0,Salim4000. Karan unbilledaccrual20000 separately.

## Full bank proof to March31
Opening500000 + cashinflows(100000loan +180000RA +20000Priya +2500scrap) − cashoutflows274400 = **528100**.
Outflows: PhaseA60000 +Harish5000 +Omar3000 +Rakesh12000 +Vikram17000 +Asha8000 +Salim6000 +Lata25400 +Pooja49000 +Deepak23000 +FD50000 +BGfee1000 +Priya15000 =274400.

Source-bridge each row to its actual module ID and any mirror payment ID. No doublecount of salary/loan payments mirrored into mainpayments. No imaginedopeningcash, no unreceivedinterest treatedascash. **Existing bank-book only reads mainpayments+governmentreceipts; expect a real cross-module reconciliation failure unless fixed.** Do not "fix" thetestbyexcludingmissingbankmovements.

## Evidence and limits
New artifacts under `test_reports/clean_story/phase_b/`, appendentity/events toexistingmanifest atomically. ExplicitsetupCLI andstrictverify-onlypytest; actualDev tokenforreading, hardassertallFAILs. RecordGETreportfields and actualcreated_by, notPOSTecho/countonly. Preservefailures, neverchangeexpectedjournal toreceivedvalues. TestrealreportsandCSV/Excelcontents. Whole24 coverage staysPARTIAL until allrequiredactor/source/reportchecks complete. Cash/pettycash, budget/workprogramme, fullprofitmatrix and million/2000-usercapacity remain subsequent gates, not implied done by this phase.