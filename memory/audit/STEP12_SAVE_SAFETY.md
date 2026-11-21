# Step 12 — Save ki suraksha aur paise ki sachchai (2026-11-21)

## Kaise kaam karta hai (code padh kar)
- Har business save = ek "command": `Idempotency-Key` + company ka Mongo taala (`business_locks`) + journal (pehle ki copy) → fail hone par poora rollback; DB ka jawab na aaye to "recovery_required" (dobara save nahi hone deta).
- Padhte waqt koi save beech mein aaye to 423 → screen chupchaap 2 baar dobara padhti hai.

## Mili kamiyan aur theek kiya
| Kami | Asar | Theek |
|---|---|---|
| Browser sirf kuch raaston (challan/bill/payment/…) par save-key lagata tha. **Expense, other income/expense, masters, budget, WP, opening** bina key | double click / network retry = **do entry** | `services/saveIntent.js`: ab har POST/PUT/PATCH/DELETE par key (sirf auth/client-errors chhod kar) |
| Do log ek saath save karein to doosre ko 423 "Another company save is in progress" aur use khud dobara click karna padta | bheed mein baar-baar error | `services/requestManager.js`: usi key ke saath 6 baar tak (≈6.5 s) chupchaap dobara bhejna. Key wahi hai, isliye entry ek hi banti hai |

## Saboot — `tests/phase2/step12_save_safety.py` (NI0901, 12/12 PASS)
A double click ek key = 1 entry · B success ke baad retry = wahi entry · C wahi key alag value = 409 · D 5 parallel save = busy 423 (500 kabhi nahi), retry ke baad theek 5, amount 60 exact · E galat input (−5, anjaan site) = kuch save nahi · F beech mein fail bill = koi bill/stock nahi bacha · G site total 171 = entries ka jod; koi taala/adhoora save nahi bacha.

## Paise ki sachchai (regression, read-only)
`test_batch12_finance_reports`, `test_batch15_control_reports`, `test_step9_phase1_journey`, `test_step9_access_tracking`: **78 pass, 12 skip, 0 fail** (`test_reports/phase2/step12_money_regression.txt`). Purani 175-report reconciliation (iterations 151–229) ka saboot PRD mein; yeh audit use dobara nahi likhta.
