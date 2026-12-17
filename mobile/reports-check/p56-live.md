# Phase 56 live journey results (2026-12-16, preview, guide 5.4.0 → 5.4.1)

## owner3
Note: the two PDF FAILs here were the test reaching the files row after a share (list recycled the footer); the re-run `owner4` passed all four files.
```
PASS  JRN-566  Owner: Home top shows the company name from /version  Step1 Owner · Step One Test Co
PASS  JRN-560  wallet ledger answers 200 with name above narration  [('date', None), ('entry_no', None), ('what', None), ('name', 'narration'), ('narration', None), ('credit', None), ('debit', None), ('balance', None), ('checking', None)]
PASS  JRN-560  the row shows 'Kisko / kisse: <name>' with the narration small below, no separate Narration line  RZ00001/2026-27 | — | Date: 28 Nov 2026 | Kya: P2 COLLECTION | Kisko / kisse: TEST P9 P2 Supplier | P2 collection P2R00003/2026-27 | Gaya (debit)
PASS  JRN-560  a Rejected row draws credit / debit empty as sent  RZ00001/2026-27 | — | Date: 28 Nov 2026 | Kya: P2 COLLECTION | Kisko / kisse: TEST P9 P2 Supplier | P2 collection P2R00003/2026-27 | Gaya (debit): — | Balance: ₹0.00 | Checking: Unchecked
PASS  JRN-563  register.bills excel: button present, file made and shareable  register_bills.xlsx 23505
FAIL  JRN-563  register.bills pdf: button present, file made and shareable  None Timeout 120000ms exceeded while waiting for event "download"
PASS  JRN-563  quick.company.gross-profit excel: button present, file made and shareable  quick_company_gross-profit.xlsx 6877
FAIL  JRN-563  quick.company.gross-profit pdf: button present, file made and shareable  None Timeout 120000ms exceeded while waiting for event "download"
PASS  JRN-563  big file → POST /jobs/files/… → progress → GET /jobs/{id}/file → shared  register_bills.xlsx 23504 [('POST', '/jobs/files/register.bills/excel'), ('GET', '/jobs/6e9ed085-db2a-40f8-8355-45a0922126a9'), ('GET', '/jobs/6e9ed085-db2a-40f8-
PASS  -  no page errors  []
PASS  -  writes reaching the website: only jobs (others blocked by the guard)  []
```

## owner4
```
PASS  JRN-566  Owner: Home top shows the company name from /version  Step1 Owner · Step One Test Co
PASS  JRN-562  POST /jobs/check then GET /jobs/{id} polls  start=1 polls=6 counts=['0 / 109', '102 / 109', '29 / 109', '87 / 109', '98 / 109']
PASS  JRN-562  no poll while in the background (10 s); asks again on return  during=0 after=1
PASS  JRN-562  ends with the result drawn like before (or the website line)  reports drawn=109 failed=''
PASS  JRN-563  register.bills excel: button present, file made and shareable  register_bills.xlsx 23504
PASS  JRN-563  register.bills pdf: button present, file made and shareable  register_bills.pdf 68930
PASS  JRN-563  quick.company.gross-profit excel: button present, file made and shareable  quick_company_gross-profit.xlsx 6876
PASS  JRN-563  quick.company.gross-profit pdf: button present, file made and shareable  quick_company_gross-profit.pdf 25339
PASS  JRN-563  big file → POST /jobs/files/… → progress → GET /jobs/{id}/file → shared  register_bills.xlsx 23504 [('POST', '/jobs/files/register.bills/excel'), ('GET', '/jobs/d7ae5c98-0336-438c-995a-66d1f729fdaf'), ('GET', '/jobs/d7ae5c98-0336-438c-
PASS  -  no page errors  []
PASS  -  writes reaching the website: only jobs (others blocked by the guard)  []
```

## checker
```
PASS  JRN-566  Checker: Home top shows the company name from /version  Step Checker · Step One Test Co
PASS  JRN-566  Checker: Profile shows the company name  Step One Test Co
PASS  -  no page errors  []
```

## super
```
PASS  JRN-565  Home shows the website's empty text + fix  'Aapke role (S1 Challan Entry) me website par koi report dekhne ka haq nahi hai, isliye app me bhi koi report nahi dikhti.' / 'Owner website par Roles me is role ko report dekhne ka haq de sakte hain. H
PASS  JRN-565  All Reports shows the same two lines  'Aapke role (S1 Challan Entry) me website par koi report dekhne ka haq nahi hai, isliye app me bhi koi report nahi dikhti.' / 'Owner website par Roles me is role ko report dekhne ka haq de sakte hain. Haq mi
PASS  -  no page errors  []
```

## api
Note: JRN-564 FAIL = website finding W-34 (no phone report carries `either`; Party Transactions not in the phone catalog) → live pending.
```
PASS  JRN-564  Party Transactions without party type / party → 400 with a clear line  {'detail': 'Party Type ya Parties: choose first (the website also asks for it before opening the report).'}
PASS  JRN-564  with a party type → the report opens  Party Transactions
FAIL  JRN-564  the phone catalog lists a report carrying `either`  listed=False either=[]
PASS  Q-560  POST /jobs/check answers at once with a queued job  (200, 'queued')
PASS  Q-560  another person asking the job id → 404  (404, {'detail': 'Yeh kaam nahi mila (naya kaam shuru hone par purana hat jaata hai). Dobara shuru kijiye.'})
PASS  Q-560  the check job ends done (or failed with a line)  [(0, 200, 'running', 0, 109), (3, 200, 'running', 28, 109), (7, 200, 'running', 34, 109)] … [(18, 200, 'running', 94, 109), (23, 200, 'running', 101, 109), (27, 200, 'done', 109, 109)] error=None
PASS  JRN-563  POST /jobs/files/register.bills/excel starts a job  (200, "{'pipeline': 'owner-app/v1', 'guide_version': '5.4.1', 'job': {'company_id': 'c3e85d16-fede-4ce2-ab36-468fde877400', 'user_id': '45fbf981-8219-4500-9e50-68038372c987', 'kind': 'excel', '
PASS  JRN-563  GET /jobs/{id}/file: 409 before done (if asked early), the file after done  early=409 after=200 bytes=23504 [(0, 200, 'done', 0, 0)] type=['content-type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']
PASS  JRN-563  a new start of the same kind replaces the old (old id → 404)  ('37907dfa-e4ee-4d13-aa43-3b71bd593a44', 404)
```

## staff
```
PASS  JRN-568  join request sent for the TEST staff user  (200, {'message': 'Registration successful. Please wait for admin approval.', 'user_id': 'f565d7b5-7855-4e9f-80f9-e11da6040a86', 'status': 'pending'})
PASS  JRN-568  Owner approves the join (designation, no roles)  (200, "{'message': 'User approved successfully'}", 'Accounts Manager')
PASS  JRN-568  ask with PIN + reason → 'Maang bheji gayi · Owner manzoor karenge' with Cancel  Maang bheji gayi · Owner manzoor karenge
PASS  JRN-568  the Owner sees it in Staff ki maang  ['TEST APP Staff 0249']
PASS  JRN-568  Cancel removes it (the form is back; Owner list without it)  0
PASS  JRN-568  Owner app: Staff ki maang lists the TEST user's request  0
PASS  JRN-568  Owner approves (PIN) → request gone  [('POST', '/account/close/requests/3ca86a13-fa43-401d-8751-2be0d4e6ad4f/approve')]
PASS  -  owner app writes: only the one approve  []
PASS  D-54  closed account: the open app is at Darshan within a minute  32 s
PASS  pocket 14  quick PIN on a closed account: silent (no line, no Home)  0
```

## te3200
Note: the FAIL "Cancel stops it" came from the test's `/home` probe (not a pipeline address, 404). Checked again right after: fresh TE3200 Owner sign-in, `/catalog` 200, `/account/close` ask = null, `/version` closes_at = null (see the account test log).
```
PASS  JRN-567  a second session (the 'other tab') for TE3200 Owner  200
PASS  JRN-569  Owner sees the warning with 30 days  30 din baad poori company band hogi | Owner ka account = poori company. Maang ke 30 din baad company band: koi sign in nahi kar payega, har session ruk jayega. Tab tak sab pehle jaisa chalega aur aap maang wa
PASS  JRN-569  open request line with the date + Cancel  Company 15 Jan 2027 ko band hogi
FAIL  JRN-569  Cancel stops it: no open request, no closes_at, the company still opens  None
PASS  JRN-569  Home: no 'ko band hogi' line after Cancel  
PASS  JRN-567  POST /sign-out sent; app at Darshan; remembered sign-in gone  ([('POST', '/sign-out')], None)
PASS  JRN-567  the other session gets 401 within a minute  401 after 0 s
PASS  D-54  the second open app reaches Darshan within a minute (/alive 401)  48 s
PASS  -  no page errors  []
PASS  -  writes from the app: only the close request, its cancel and sign-out  []
```

## regress
```
PASS  REQ-568  Home: report grid drawn  7
PASS  REQ-568  Checking opens with cards; website total  cards=12 total=4455
PASS  REQ-568  current-status: opens 200, first tile label drawn  200 'Recognised Income' in 'Recognised Income\n₹2,82,839.50\nTotal Expense\n₹98,98,407.27\nBills + payments + other + transfer kharc'
PASS  REQ-568  register.bills: opens 200, first tile label drawn  200 'Count' in 'Count\n568\nTotal Amount\n₹1,10,97,445.93\nUnchecked\n547 | Count\n568 | 568 | Total Amount\n₹1,10,97,445.9'
PASS  REQ-568  quick.company.gross-profit: opens 200, first tile label drawn  200 'Gross profit' in 'Gross profit\n-₹96,49,489.27\nRecognised revenue\n₹2,47,990.00\nCost (excl. interest)\n₹98,97,479.27\nGros'
PASS  REQ-568  full.financial.profitability: opens 200, first tile label drawn  200 'Net profit' in 'Net profit\n-₹96,14,560.32\nTotal income\n₹2,83,846.95\nRecognised revenue\n₹2,47,990.00\nOther income + F'
PASS  REQ-568  loan-interest: opens 200, first tile label drawn  200 'Interest earned (cost)' in 'Interest earned (cost)\n₹0.00\nInterest cash paid\n₹878.00\nClosing principal\n₹8,000.00\nPrepaid\n₹918.00\n'
PASS  -  no page errors  []
PASS  phones  ST7301: phones []  (200, phones: [])
PASS  phones  WA2606: phones []  (200, phones: [])
```

## closedsheet
```
PASS  pocket 14  the visible sign-in sheet shows the website's closed-account line (403)  Aapka account band ho chuka hai (Owner ne manzoori di). Aapka purana hisaab company ke paas surakshit hai.
```
