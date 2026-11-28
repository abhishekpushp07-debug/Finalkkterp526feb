# Govt Receipt — shuru se aakhir tak jaanch (Pocket 8, 2026-11-28)

Sirf throwaway company **ST7301** me, app ke apne raaste se. Script: `backend/tests/tools/p8_govt_receipt_journey.py` (journal `/app/test_reports/pocket8/journey_*.json`).
Do baar chali: doosri baar **51 kadam pass, 0 fail**.

## TEST receipt
- **R1** (S1 Site): gross 10,000 · TDS 200 · GST 180 · retention 500 · other 20 · **net 9,100** (cheque + bank + reference). Poora safar: check → retention 300 aaya → TDS refund 50 → other 20 adjust → sab ulta → original reverse. Aakhir me har rakam wapas shuru jaisi.
- **R2** (S1 Site 230741, REC00009): gross 5,000 · TDS 100 · retention 250 · net 4,650. Checked, **zinda chhodi** (screen dekhne ke liye).

## Har jagah milaan (R1 save hote hi)
| Jagah | Kya badla | Nateeja |
|---|---|---|
| Govt Receipts list + upar ka jod | gross +10,000 · cheque +9,100 · income +9,500 · kharcha +400 · retention held +500 | sahi |
| Bank Book | ek line, cheque rakam 9,100 (gross nahi) | sahi |
| Cash Day Book | sirf cheque line 9,100 | sahi |
| Current Status | Gross Received +10,000 · Cheque Received +9,100 · Retention Money +500 · Retention Outstanding +500 · Total Expense +400 | sahi |
| Company Insights | Govt Expense +400 (TDS 200, GST 180, other 20) | sahi |
| Audit (CA) | gross 10,000 · TDS 200 · GST 180 · retention 500 · other 20 · net 9,100 | sahi |
| Checking | R1 pending me; maker khud check nahi kar sakta; 30 second se pehle nahi; checker ne pass kiya | sahi |

Retention 300 aaya: bank +300, us din ki income +300, Retention Outstanding −300; kharcha nahi badla. TDS refund 50: bank +50, income +50. Adjust 20: paisa / income / kharcha kuch nahi badla. Har reversal ne theek ulta kiya.

**"Badalne par wapas unchecked":** govt receipt me purani line kabhi nahi badalti. Har badlav (retention aaya, refund, adjust, reversal) ek **nayi tareekh-wali line** banta hai jo **unchecked** hokar Checking me aati hai, aur checker use pass karta hai (jaancha).

## Jo galat nikla aur theek hua
1. **Detailed Company Analysis ka "Retention Money" column galat tha.** Woh gross − cheque dikhata tha, yaani TDS + GST + other bhi usme jud jaate the. ST7301: 350 dikhta tha, asal retention 250. FU1750: 30 dikhta tha, asal 100. Ab wahi rakam jo Current Status card aur uski apni drill-down me hai. (`routers/reports_simple.py`, ek line; test `test_retention_money_iter298.py`.)
2. **Ek sandesh saaf kiya:** purani tareekh par pehle aata tha "Use a date on or after the latest source event; settled history cannot be rewritten". Ab: "Date cannot be before 2026-11-28: the last entry of this receipt is dated 2026-11-28. Earlier history is never rewritten."

## Mana karne wale sandesh (sab jaanche)
| Kab | Sandesh |
|---|---|
| Bank ya cheque/transfer reference nahi | A receiving bank and transfer/cheque reference are required |
| Net ≠ gross − katautiyan | Net must exactly equal gross minus all deductions |
| Katauti gross se zyada | screen: "Cuts are more than the gross amount" |
| Bank band / galat | Select an active company bank account |
| Wahi bank reference dobara | This bank reference already has a receipt |
| Check se pehle retention / reverse | Verify the original receipt before settling or correcting it |
| Apni entry khud check | Yeh entry aapne banayi ya badli hai. Apni entry khud check nahi hoti — koi doosra check karega. |
| 30 second se pehle check | Minimum 30 seconds review required. N seconds remaining. |
| Pending se zyada rakam | Amount exceeds what is still pending for this deduction (screen: "More than what is pending", Save band) |
| Wahi settlement reference dobara | This settlement reference is already recorded |
| Settlement zinda rehte original reverse | Reverse active settlements before reversing the original receipt |
| Dobara reverse | Original receipt already reversed / Select an original settlement that has not already been reversed |
| Bina haq / doosri site | 403 |

## Site tak seemit user
S1 Site Supervisor ko test ke liye receipt ka haq diya, jaancha, wapas liya (`test_govt_receipt_site_limit_iter298.py`, 4 pass): list aur jod me sirf apni site; doosri site ki receipt kholna / position / settlement / reverse / nayi receipt = 403; apni site ki R2 khulti hai.

## Phone (390 chaudai)
List, nayi receipt ka form, receipt detail aur "Retention Received" khidki: kahin side-scroll nahi.

## Owner ke dekhne layak (badla nahi)
- Sandesh angrezi me hain (form wale). Chahein to Hinglish kiye ja sakte hain.
- ST7301 me ab 17 test receipt lines hain (2 R1 ulte ho chuke, 1 R2 zinda).
