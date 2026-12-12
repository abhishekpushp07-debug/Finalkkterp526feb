# Bank Master (company accounts)

_App Phase 1 · Masters · Masters · step —_

## 1. Kahan hai
Settings → Bank Accounts · `/settings/banks`

## 2. Mission
Company ke apne bank account (Bank Master).

## 3. Intention
Payment sahi account se; Bank Book sahi.

## 4. Screenshots
![website laptop](../shots/master-bank-account-laptop.jpg)
![website phone](../shots/master-bank-account-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-bank-account.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Bank, account naam / no, IFSC, branch, opening balance. Screen par account no ke sirf aakhri 4 ank.
- **Field: bank_name** — string · zaroori · Bank Name
- **Field: account_name** — string · zaroori · Account Name
- **Field: account_no** — string · zaroori · Account No
- **Field: ifsc_code** — string · zaroori · Ifsc Code
- **Field: branch** — string · Branch
- **Field: opening_balance** — number · Opening Balance
- **Field: opening_balance_date** — string · Opening Balance Date
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Bank Master (company accounts): 33 rows. Pehli row: bank_name S4T19358 Bank, account_no ••••9368, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/bank-account` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Bank Master (company accounts): naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/bank-account/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: website par delete nahi; `POST …/masters/bank-account/<id>/status` + header `Idempotency-Key`, body `{"stamp": "…"}` (band / chalu).

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.bank.view`, add = `masters.bank.create`, change = `masters.bank.edit`, status = `masters.bank.edit`.
- Owner: see, add, change, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: —. Isko chunte hain: Payments, Bank Book, Salary bank file.

### Pipeline
- `GET /api/owner-app/v1/masters/bank-account?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/bank-account  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/bank-account/<id>  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/bank-account/<id>/status  (header Idempotency-Key)`

## 8. Checklist
- [ ] Bank Master (company accounts) ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
