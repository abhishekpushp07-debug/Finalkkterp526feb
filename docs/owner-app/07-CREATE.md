# 07 — Create: 13 entry ke form (apne-aap banti hai)

> Yeh file `backend/tools/owner_app_guide.py` se banti hai, pipeline ke apne forms se. Haath se mat badlo. Pipeline `owner-app/v1` · guide 4.2.1 · 12 Dec 2026.

Har form ka dhaancha `GET /api/owner-app/v1/create/{type}` se bhi milta hai (yahi boxes). Kaam ka tareeka, Jaanch, save key, photo aur Checking: `01-PIPELINE.md` §11-13 aur `05-APP-RULES.md` §8.

| type | naam | website ka form | website ka save address | haq (website wala) | photo module |
|---|---|---|---|---|---|
| `challan` | Supplier Challan | /challans/new | `POST /api/challans` | `operations.challan.create` | `challans` |
| `bill` | Individual Bill | /bills/new | `POST /api/bills` | `finance.bill.create` | `bills` |
| `payment` | Payment | /payments/new | `POST /api/payments` | `finance.payment.create` | `payments` |
| `daily-kharch` | Daily Kharch | /expenses/new | `POST /api/expenses` | `finance.expense.create` | `expenses` |
| `govt-receipt` | Govt Receipt / RA bill | /receipts/new | `POST /api/govt-receipts` | `finance.receipt.create` | `govt_receipts` |
| `p2-deal` | P2 New Deal | /p2/new | `POST /api/p2/deals` | `finance.p2.create` | `p2_deals` |
| `p2-receipt` | P2 Receipt | /p2/{deal} → Add receipt | `POST /api/p2/receipts` | `finance.p2.create` | `p2_receipts` |
| `site-transfer` | Site Transfer | /site-transfers/new | `POST /api/site-transfers` | `operations.site_transfer.create` | `site_transfers_v2` |
| `labour` | Labour entry (haazri) | /labour-register | `POST /api/labour-register/entries` | `operations.labour_register.create` | `labour_register` |
| `trip` | Trip | /trip-register | `POST /api/trip-register/entries` | `operations.trip_register.create` | `trip_register` |
| `kiraya` | Kiraya (istemal) | /kiraya-register | `POST /api/kiraya-register/entries` | `operations.kiraya_register.create` | `kiraya_register` |
| `fee` | Fee entry | /fee-register | `POST /api/fee-register/entries` | `operations.fee_register.create` + `finance.bill.create` | `bills` |
| `other-income` | Other Income | /other-income | `POST /api/other-income/entries` | `operations.other_income.create` | `other_income` |

## Supplier Challan (`challan`)

Supplier se aaya maal (stock me aata hai).

- Form: `GET /api/owner-app/v1/create/challan` · lists: `GET /api/owner-app/v1/create/challan/options/items`, `GET /api/owner-app/v1/create/challan/options/stages`
- Jaanch: `POST /api/owner-app/v1/create/challan/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/challan` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `challan_date` | Challan date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_id` | Supplier | global list se id | haan | global list `parties` | hamesha |  | parties list, filter type = supplier |
| `company_challan_no` | Company Challan No (supplier ke kaagaz par) | likha hua | haan | — | hamesha |  |  |
| `vehicle_no` | Vehicle no | likha hua | — | — | hamesha |  |  |
| `line_items` | Maal ki lines | lines (har line ek {box: value}) (zyada se zyada 50) | haan | — | hamesha |  |  |
| `line_items[].item_id` | Item | is form ki apni list se id | haan | `options/items` | hamesha |  | options/items?party_id=&site_id= ; unit = item ka `unit` (ya `units` me se) |
| `line_items[].unit` | Unit | likha hua | haan | — | hamesha |  |  |
| `line_items[].quantity` | Quantity | number | haan | — | hamesha |  |  |
| `line_items[].rate` | Rate | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `line_items[].wp_stage_id` | Kaam ka stage (optional) | is form ki apni list se id | — | `options/stages` | hamesha |  |  |
| `discount_type` | Discount | diye gaye me se ek | — | `flat` (Flat ₹), `percent` (Percent %) | hamesha | `"flat"` |  |
| `discount_value` | Discount value | number | — | — | hamesha | `0` |  |
| `transport_charge` | Transport | rupees (2 decimal tak) | — | — | hamesha | `0` |  |
| `transport_gst_percent` | Transport GST % | number | — | — | hamesha | `0` |  |
| `labour_charge` | Labour Charge | rupees (2 decimal tak) | — | — | hamesha | `0` |  |
| `labour_gst_percent` | Labour Charge GST % | number | — | — | hamesha | `0` |  |
| `other_charge` | Other Charge | rupees (2 decimal tak) | — | — | hamesha | `0` |  |
| `other_gst_percent` | Other Charge GST % | number | — | — | hamesha | `0` |  |
| `gst_percent` | GST % (maal par, discount ke baad) | number | — | — | hamesha | `0` |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |
| `confirm_duplicate` | Phir bhi save (same challan no ki chetavni ke baad) | haan / na (true / false) | — | — | hamesha | `false` | Sirf jab Jaanch ne same number ki chetavni di aur aadmi ne 'phir bhi' chuna |

## Individual Bill (`bill`)

Subcontractor, labour contractor, staff claim jaise bill. Supplier ka maal sirf Challan se.

- Form: `GET /api/owner-app/v1/create/bill` · lists: `GET /api/owner-app/v1/create/bill/options/bill_types`, `GET /api/owner-app/v1/create/bill/options/items`, `GET /api/owner-app/v1/create/bill/options/stages`
- Jaanch: `POST /api/owner-app/v1/create/bill/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/bill` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `bill_type` | Bill type | is form ki apni list se id | haan | `options/bill_types` | hamesha |  | Chunte hi party type usi ka (option ka party_type). |
| `bill_date` | Bill date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_type` | Party type | global list se id | haan | global list `party-types` | hamesha |  | Supplier / Tax Office / Lender nahi (Supplier sirf Office Expense me) |
| `party_id` | Party | global list se id | haan | global list `parties` | hamesha |  | parties list, filter type = party_type |
| `due_date` | Due date | tareekh YYYY-MM-DD | — | — | hamesha |  |  |
| `supplier_invoice_no` | Party ka bill / invoice no | likha hua | — | — | hamesha |  |  |
| `line_items` | Bill ki lines | lines (har line ek {box: value}) (zyada se zyada 50) | haan | — | hamesha |  |  |
| `line_items[].item_id` | Item | is form ki apni list se id | haan | `options/items` | hamesha |  | options/items?party_id=&site_id= ; unit = item ka `unit` (ya `units` me se) |
| `line_items[].unit` | Unit | likha hua | haan | — | hamesha |  |  |
| `line_items[].quantity` | Quantity | number | haan | — | hamesha |  |  |
| `line_items[].rate` | Rate | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `line_items[].tax_percent` | Line tax % | number | — | — | hamesha | `0` |  |
| `line_items[].description` | Description | likha hua | — | — | hamesha |  |  |
| `line_items[].wp_stage_id` | Kaam ka stage (optional) | is form ki apni list se id | — | `options/stages` | hamesha |  |  |
| `discount_type` | Discount | diye gaye me se ek | — | `flat` (Flat ₹), `percent` (Percent %) | hamesha | `"flat"` |  |
| `discount_value` | Discount value | number | — | — | hamesha | `0` |  |
| `transport_charge` | Transport | rupees (2 decimal tak) | — | — | hamesha | `0` |  |
| `transport_gst_percent` | Transport GST % | number | — | — | hamesha | `0` |  |
| `labour_charge` | Labour Charge | rupees (2 decimal tak) | — | — | hamesha | `0` |  |
| `labour_gst_percent` | Labour Charge GST % | number | — | — | hamesha | `0` |  |
| `other_charge` | Other Charge | rupees (2 decimal tak) | — | — | hamesha | `0` |  |
| `other_gst_percent` | Other Charge GST % | number | — | — | hamesha | `0` |  |
| `gst_percent` | GST % (maal par, discount ke baad) | number | — | — | hamesha | `0` |  |
| `retention_amount` | Retention held | rupees (2 decimal tak) | — | — | `party_type` me: labour, labour_contractor, subcontractor | `0` |  |
| `withholding_amount` | Individual TDS withheld | rupees (2 decimal tak) | — | — | `party_type` me: labour, labour_contractor, subcontractor | `0` |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |
| `confirm_duplicate` | Phir bhi save (chetavni ke baad) | haan / na (true / false) | — | — | hamesha | `false` |  |

## Payment (`payment`)

Party, staff, lender ya supplier advance ko bank se payment.

- Form: `GET /api/owner-app/v1/create/payment` · lists: `GET /api/owner-app/v1/create/payment/options/bills`, `GET /api/owner-app/v1/create/payment/options/loans`, `GET /api/owner-app/v1/create/payment/options/payment_types`, `GET /api/owner-app/v1/create/payment/options/slips`
- Jaanch: `POST /api/owner-app/v1/create/payment/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/payment` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `payment_type` | Payment type | is form ki apni list se id | haan | `options/payment_types` | hamesha |  | Chunte hi party type usi ka (option ka party_type) bhar dijiye. |
| `payment_date` | Payment date | tareekh YYYY-MM-DD | — | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_type` | Party type | global list se id | haan | global list `party-types` | hamesha |  |  |
| `party_id` | Party | global list se id | haan | global list `parties` | hamesha |  | parties list me sirf is party type wali (filter type = party_type). |
| `tax_period` | Tax ka FY / mahina | likha hua | haan | — | `party_type` me: tax_office |  | FY 2026-27 ya mahina 2026-12 |
| `source_loan_id` | Loan (lender ka) | is form ki apni list se id | haan | `options/loans` | `party_type` me: lender |  |  |
| `loan_allocation_principal` | Principal | rupees (2 decimal tak) | haan | — | `party_type` me: lender |  |  |
| `loan_allocation_interest` | Interest | rupees (2 decimal tak) | — | — | `party_type` me: lender | `0` |  |
| `source_salary_slip_id` | Salary slip (staff ki baaki) | is form ki apni list se id | — | `options/slips` | `party_type` me: staff |  | Slip chunne par website ki tarah type Staff Salary aur slip ki baaki rakam bhar dijiye. |
| `payment_kind` | Payment kind | diye gaye me se ek | haan | `payment` (Payment), `payment_tds` (Payment + Individual TDS), `tds_only` (Only Individual TDS) | hamesha |  |  |
| `amount` | Amount | rupees (2 decimal tak) | haan | — | `payment_kind` me: payment |  |  |
| `party_part` | Paid to party | rupees (2 decimal tak) | haan | — | `payment_kind` me: payment_tds |  |  |
| `tds_amount` | Individual TDS to Govt | rupees (2 decimal tak) | haan | — | `payment_kind` me: payment_tds, tds_only |  |  |
| `tds_challan_no` | Individual TDS challan no. | likha hua | haan | — | `payment_kind` me: payment_tds, tds_only |  |  |
| `payment_purpose` | Payment ka prakar | diye gaye me se ek | — | `payment` (Payment (kaam / bill ke liye)), `advance` (Advance (bill se pehle diya)), `deposit` (Jama (wapas milega)) | `party_type` me nahi: supplier, lender, staff, tax_office | `"payment"` |  |
| `deposit_kind` | Jama kis cheez ka | diye gaye me se ek | — | `security` (Security), `emd` (EMD), `rent_deposit` (Kiraye ka jama), `other` (Doosra jama) | `payment_purpose` me: deposit |  |  |
| `expected_return_date` | Wapsi ki ummeed ki tareekh | tareekh YYYY-MM-DD | — | — | `payment_purpose` me: deposit |  | EMD / Security par zaroori |
| `bill_references` | Kin bills ki payment (optional) | is form ki apni list se id (zyada se zyada 100) | — | `options/bills` | `party_type` me nahi: staff, lender; `payment_kind` me nahi: tds_only |  |  |
| `bank_account_id` | Company ka bank account (paisa kahan se gaya) | global list se id | haan | global list `bank-accounts` | hamesha |  |  |
| `reference_no` | Reference no / Challan-UTR | likha hua | — | — | hamesha |  | Tax Office ko payment me Challan / UTR zaroori |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Daily Kharch (`daily-kharch`)

Wallet se roz ka kharcha.

- Form: `GET /api/owner-app/v1/create/daily-kharch` · lists: `GET /api/owner-app/v1/create/daily-kharch/options/categories`, `GET /api/owner-app/v1/create/daily-kharch/options/wallets`
- Jaanch: `POST /api/owner-app/v1/create/daily-kharch/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/daily-kharch` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `wallet_id` | Kiske wallet se | is form ki apni list se id | haan | `options/wallets` | hamesha |  | Sirf staff / site wallet; bank ya Factory Cash se nahi. |
| `paid_to` | Naam (kisko diya / kis cheez par) | likha hua | haan | — | hamesha |  |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `kharch_category_id` | Kharch category | is form ki apni list se id | haan | `options/categories` | hamesha |  |  |
| `amount` | Rakam | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `expense_date` | Tareekh | tareekh YYYY-MM-DD | — | — | hamesha | `"today"` |  |
| `remarks` | Remarks (kya aur kyun) | likha hua | haan | — | hamesha |  |  |

## Govt Receipt / RA bill (`govt-receipt`)

Department se aaya RA bill ka paisa aur uske cuts.

- Form: `GET /api/owner-app/v1/create/govt-receipt` · lists: `GET /api/owner-app/v1/create/govt-receipt/options/site_gst`
- Jaanch: `POST /api/owner-app/v1/create/govt-receipt/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/govt-receipt` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `receipt_date` | Receipt date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `ra_bill_no` | RA bill no | likha hua | — | — | hamesha |  |  |
| `expected_amount` | Expected amount (khaali = gross) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `ra_gst_mode` | GST kaise | diye gaye me se ek | — | `inside` (GST gross ke andar hai), `added` (GST alag se jodo) | hamesha | `"inside"` | Site chunte hi options/site_gst ka mode aur rate bhariye (pichhli SAVED receipt). |
| `ra_gst_rate` | GST % | number | — | — | hamesha |  | 18 / 12 / 5 ya apna %; khaali = GST rakam khud likhiye |
| `ra_base` | GST se pehle ki rakam | rupees (2 decimal tak) | haan | — | `ra_gst_mode` me: added |  |  |
| `gross_amount` | Gross amount (GST ke saath) | rupees (2 decimal tak) | haan | — | `ra_gst_mode` me: inside |  |  |
| `ra_bill_gst` | RA bill GST rakam (sirf jab % khaali) | rupees (2 decimal tak) | — | — | `ra_gst_mode` me: inside |  |  |
| `tds_deduction` | Income Tax (TDS) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `gst_deduction` | GST (TDS on GST) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `retention_deduction` | Security Deposit / Retention | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `retention_due_date` | Retention return date (khaali = site ki) | tareekh YYYY-MM-DD | — | — | hamesha |  |  |
| `seigniorage_fee` | Royalty / Seigniorage | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `time_extension_charge` | Penalty / Time Extension | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `labour_cess` | Labour Cess | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `time_extension_basis` | Time Extension: kaisa kata | diye gaye me se ek | — | `penalty` (Penalty (wapas nahi aayega)), `held` (Rok liya (wapas aayega)) | hamesha | `"penalty"` | Sirf jab Time Extension > 0 |
| `time_extension_due_date` | Time Extension wapsi ki tareekh | tareekh YYYY-MM-DD | — | — | `time_extension_basis` me: held |  |  |
| `other_deduction` | Any Other Deduction | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `payment_mode` | Payment mode | diye gaye me se ek | — | `cheque` (Cheque), `neft` (NEFT/RTGS) | hamesha | `"cheque"` |  |
| `bank_account_id` | Bank account (paisa kahan aaya) | global list se id | — | global list `bank-accounts` | hamesha |  | Net > 0 ho to zaroori |
| `cheque_no` | Cheque / transfer reference no. | likha hua | — | — | hamesha |  | Net > 0 ho to zaroori |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## P2 New Deal (`p2-deal`)

Naya P2 deal: gross, commission aur net receivable.

- Form: `GET /api/owner-app/v1/create/p2-deal` · lists: —
- Jaanch: `POST /api/owner-app/v1/create/p2-deal/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/p2-deal` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `deal_date` | Deal date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `counterparty_party_id` | Counterparty (supplier) | global list se id | haan | global list `parties` | hamesha |  | parties list, filter type = supplier |
| `bill_amount` | Gross deal amount | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `commission_type` | Commission type | diye gaye me se ek | haan | `PERCENT` (Percent (%)), `FLAT` (Flat amount) | hamesha | `"PERCENT"` |  |
| `commission_rate_or_amount` | Rate (%) / Amount | number | haan | — | hamesha | `3` |  |
| `notes` | Notes | likha hua | — | — | hamesha |  |  |

## P2 Receipt (`p2-receipt`)

Chalu P2 deal par aaya paisa.

- Form: `GET /api/owner-app/v1/create/p2-receipt` · lists: `GET /api/owner-app/v1/create/p2-receipt/options/deals`, `GET /api/owner-app/v1/create/p2-receipt/options/wallets`
- Jaanch: `POST /api/owner-app/v1/create/p2-receipt/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/p2-receipt` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `p2_deal_id` | P2 deal | is form ki apni list se id | haan | `options/deals` | hamesha |  |  |
| `receipt_date` | Receipt date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `amount_received` | Amount received | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `mode` | Mode | diye gaye me se ek | haan | `bank` (Bank), `upi` (UPI), `cash` (Cash) | hamesha | `"bank"` |  |
| `bank_account_id` | Receiving bank account | global list se id | haan | global list `bank-accounts` | `mode` me: bank, upi |  |  |
| `cash_wallet_id` | Cash kiske paas aaya | is form ki apni list se id | haan | `options/wallets` | `mode` me: cash |  |  |
| `reference_no` | Reference no | likha hua | — | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Site Transfer (`site-transfer`)

Ek site se doosri site maal bhejne ki request (stock dispatch par hilta hai).

- Form: `GET /api/owner-app/v1/create/site-transfer` · lists: `GET /api/owner-app/v1/create/site-transfer/options/destinations`, `GET /api/owner-app/v1/create/site-transfer/options/stages`, `GET /api/owner-app/v1/create/site-transfer/options/stock`
- Jaanch: `POST /api/owner-app/v1/create/site-transfer/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/site-transfer` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `transfer_date` | Transfer date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `source_site_id` | Source site (kahan se) | global list se id | haan | global list `sites` | hamesha |  |  |
| `destination_site_id` | Destination site (kahan) | is form ki apni list se id | haan | `options/destinations` | hamesha |  |  |
| `line_items` | Maal ki lines (source site ke stock se) | lines (har line ek {box: value}) (zyada se zyada 100) | haan | — | hamesha |  |  |
| `line_items[].stock_id` | Maal (stock se) | is form ki apni list se id | haan | `options/stock` | hamesha |  |  |
| `line_items[].quantity` | Quantity | number | haan | — | hamesha |  |  |
| `line_items[].rate` | Final rate (khaali = latest purchase bill rate, adjust ke baad) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `line_items[].adjustment_type` | Rate adjust | diye gaye me se ek | — | `none` (Koi nahi), `depreciation` (Depreciation (kam)), `appreciation` (Appreciation (zyada)) | hamesha | `"none"` |  |
| `line_items[].adjustment_pct` | Adjust % | number | — | — | hamesha | `0` |  |
| `line_items[].wp_stage_id` | Destination ka stage (khaali = Unstaged) | is form ki apni list se id | — | `options/stages` | hamesha |  |  |
| `vehicle_no` | Vehicle no | likha hua | — | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Labour entry (haazri) (`labour`)

Thekedar ki haazri aur kaam: rate list ya deal ke hisaab se.

- Form: `GET /api/owner-app/v1/create/labour` · lists: `GET /api/owner-app/v1/create/labour/options/contractors`, `GET /api/owner-app/v1/create/labour/options/parts`, `GET /api/owner-app/v1/create/labour/options/services`, `GET /api/owner-app/v1/create/labour/options/stages`
- Jaanch: `POST /api/owner-app/v1/create/labour/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/labour` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `entry_date` | Date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_id` | Contractor | is form ki apni list se id | haan | `options/contractors` | hamesha |  |  |
| `stage` | Deal · Stage (agar is site par is contractor ke deal stage hain) | is form ki apni list se id | — | `options/stages` | hamesha |  | options/stages khaali = yeh box nahi; warna stage ya 'Subcontract ke bahar' zaroori |
| `deal_part_id` | Hissa (is site aur contractor ka deal) | is form ki apni list se id | — | `options/parts` | hamesha |  | options/parts khaali = yeh box nahi; warna hissa ya 'Bina deal' zaroori (stage chuna ho to nahi) |
| `attendance` | Haazri (service × ginti × rate) | lines (har line ek {box: value}) (zyada se zyada 50) | — | — | hamesha |  |  |
| `attendance[].item_id` | Service | is form ki apni list se id | haan | `options/services` | hamesha |  |  |
| `attendance[].day_type` | Din | diye gaye me se ek | haan | `full` (Poora din), `half` (Aadha din), `overtime` (Overtime) | hamesha | `"full"` |  |
| `attendance[].count` | Ginti | number | haan | — | hamesha |  |  |
| `attendance[].rate` | Rate (khaali = rate list / hisse ka) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `work` | Kaam hua (service × matra × unit × rate) | lines (har line ek {box: value}) (zyada se zyada 50) | — | — | hamesha |  |  |
| `work[].item_id` | Service | is form ki apni list se id | haan | `options/services` | hamesha |  |  |
| `work[].unit` | Unit (khaali = rate list ki) | likha hua | — | — | hamesha |  |  |
| `work[].quantity` | Matra | number | haan | — | hamesha |  |  |
| `work[].rate` | Rate (khaali = rate list / hisse ka) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `charge_on` | Rakam kis par (deal / stage na ho to) | diye gaye me se ek | — | `attendance` (Haazri par), `work` (Kaam par) | hamesha |  | Doosra sirf record rahega, taaki bill dugna na bane. Khaali = jisme line ho |
| `workers` | Mazdooron ke naam (optional, comma se) | likha hua | — | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Trip (`trip`)

Transporter ki gaadi ka bhaada: har trip, rate list se, katauti ke saath.

- Form: `GET /api/owner-app/v1/create/trip` · lists: `GET /api/owner-app/v1/create/trip/options/parties`, `GET /api/owner-app/v1/create/trip/options/services`
- Jaanch: `POST /api/owner-app/v1/create/trip/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/trip` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `entry_date` | Tareekh | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_id` | Transporter | is form ki apni list se id | haan | `options/parties` | hamesha |  |  |
| `vehicle_no` | Gaadi no | likha hua | haan | — | hamesha |  |  |
| `from_place` | Kahan se | likha hua | — | — | hamesha |  |  |
| `to_place` | Kahan tak | likha hua | — | — | hamesha |  |  |
| `material` | Kya maal | likha hua | — | — | hamesha |  |  |
| `supplier_challan_no` | Supplier challan no (agar supplier ka maal hai) | likha hua | — | — | hamesha |  |  |
| `confirm_duplicate` | Phir bhi save (Dohra bhaada ki chetavni ke baad) | haan / na (true / false) | — | — | hamesha | `false` | Sirf jab Jaanch ne Dohra bhaada ki chetavni di aur aadmi ne 'phir bhi' chuna |
| `lines` | Lines (rate list ki service × matra) | lines (har line ek {box: value}) (zyada se zyada 50) | haan | — | hamesha |  |  |
| `lines[].item_id` | Service (rate list se) | is form ki apni list se id | haan | `options/services` | hamesha |  |  |
| `lines[].unit` | Unit (khaali = rate list ki unit) | likha hua | — | — | hamesha |  |  |
| `lines[].quantity` | Matra | number | haan | — | hamesha |  |  |
| `lines[].rate` | Rate (khaali = rate list ka) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `cuts` | Katauti (diesel / maal humne diya, nuksaan) | lines (har line ek {box: value}) (zyada se zyada 20) | — | — | hamesha |  |  |
| `cuts[].label` | Katauti kis cheez ki | likha hua | haan | — | hamesha |  |  |
| `cuts[].amount` | Rakam | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Kiraya (istemal) (`kiraya`)

Machine, gaadi, shuttering ka kiraya: istemal ke hisaab se, meter ke saath.

- Form: `GET /api/owner-app/v1/create/kiraya` · lists: `GET /api/owner-app/v1/create/kiraya/options/parties`, `GET /api/owner-app/v1/create/kiraya/options/services`
- Jaanch: `POST /api/owner-app/v1/create/kiraya/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/kiraya` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `entry_date` | Tareekh | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_id` | Kiraya party | is form ki apni list se id | haan | `options/parties` | hamesha |  |  |
| `thing_no` | Machine / gaadi no | likha hua | — | — | hamesha |  |  |
| `meter_start` | Meter shuru (optional) | number | — | — | hamesha |  |  |
| `meter_end` | Meter band | number | — | — | hamesha |  |  |
| `meter_in_line` | Meter ki ginti pehli line ki matra me (website ka 'Matra me bharo') | haan / na (true / false) | — | — | hamesha | `false` |  |
| `lines` | Lines (rate list ki service × matra) | lines (har line ek {box: value}) (zyada se zyada 50) | haan | — | hamesha |  |  |
| `lines[].item_id` | Service (rate list se) | is form ki apni list se id | haan | `options/services` | hamesha |  |  |
| `lines[].unit` | Unit (khaali = rate list ki unit) | likha hua | — | — | hamesha |  |  |
| `lines[].quantity` | Matra | number | haan | — | hamesha |  |  |
| `lines[].rate` | Rate (khaali = rate list ka) | rupees (2 decimal tak) | — | — | hamesha |  |  |
| `cuts` | Katauti (diesel / maal humne diya, nuksaan) | lines (har line ek {box: value}) (zyada se zyada 20) | — | — | hamesha |  |  |
| `cuts[].label` | Katauti kis cheez ki | likha hua | haan | — | hamesha |  |  |
| `cuts[].amount` | Rakam | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Fee entry (`fee`)

Consultant / architect ki fees: yahi entry uska bill hai.

- Form: `GET /api/owner-app/v1/create/fee` · lists: `GET /api/owner-app/v1/create/fee/options/consultants`
- Jaanch: `POST /api/owner-app/v1/create/fee/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/fee` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `entry_date` | Tareekh | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `site_id` | Site | global list se id | haan | global list `sites` | hamesha |  |  |
| `party_id` | Consultant | is form ki apni list se id | haan | `options/consultants` | hamesha |  |  |
| `work` | Kaam / stage / visit | likha hua | haan | — | hamesha |  |  |
| `amount` | Fees ki rakam | rupees (2 decimal tak) | haan | — | hamesha |  |  |
| `gst_percent` | GST % | number | — | — | hamesha | `0` |  |
| `tds_percent` | TDS % (payment par katega) | number | — | — | hamesha | `0` |  |
| `party_bill_no` | Consultant ka bill no | likha hua | — | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |

## Other Income (`other-income`)

Doosre source se aaya paisa: kiraya, byaaj, scrap, refund.

- Form: `GET /api/owner-app/v1/create/other-income` · lists: `GET /api/owner-app/v1/create/other-income/options/banks`, `GET /api/owner-app/v1/create/other-income/options/refund_years`
- Jaanch: `POST /api/owner-app/v1/create/other-income/jaanch` `{"values": {...}}` · Save: `POST /api/owner-app/v1/create/other-income` (header `Idempotency-Key`)

| box | naam | kaisa | zaroori | kahan se | kab dikhe | pehle se | note |
|---|---|---|---|---|---|---|---|
| `company_level` | Company ki income (kisi site ki nahi) | haan / na (true / false) | — | — | hamesha | `false` | Sirf poori company dekhne wale; tab site nahi chunte |
| `site_id` | Site | global list se id | — | global list `sites` | `company_level` me nahi: true |  | Site chuniye, ya upar Company |
| `income_source` | Source | diye gaye me se ek | haan | `Service Income` (Service Income), `Rental Income` (Rental Income), `Interest Income` (Interest Income), `Consultation` (Consultation), `Commission Received` (Commission Received), `Dividend` (Dividend), `Scrap Sale` (Scrap Sale), `Staff ne salary lautayi` (Staff ne salary lautayi), `Income Tax Refund` (Income Tax Refund), `GST Refund` (GST Refund), `Other` (Other) | hamesha | `"Service Income"` |  |
| `refund_fy` | Refund kis FY ka | is form ki apni list se id | — | `options/refund_years` | `income_source` me: Income Tax Refund, GST Refund |  |  |
| `received_from` | Received from (kisse mila) | likha hua | — | — | hamesha |  |  |
| `income_date` | Date | tareekh YYYY-MM-DD | haan | — | hamesha | `"today"` |  |
| `payment_mode` | Payment mode | diye gaye me se ek | haan | `cash` (Cash), `bank` (Bank), `both` (Cash + Bank) | hamesha | `"cash"` |  |
| `cash_amount` | Cash amount | rupees (2 decimal tak) | — | — | `payment_mode` me: cash, both |  |  |
| `bank_amount` | Bank amount | rupees (2 decimal tak) | — | — | `payment_mode` me: bank, both |  |  |
| `bank_account_id` | Kis company bank me aaya | is form ki apni list se id | — | `options/banks` | `payment_mode` me: bank, both |  |  |
| `reference_no` | Reference no | likha hua | — | — | hamesha |  |  |
| `remarks` | Remarks | likha hua | — | — | hamesha |  |  |
