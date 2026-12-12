# Parties

_App Phase 1 · Masters · Masters · step 4_

## 1. Kahan hai
Settings → Parties · `/settings/parties`

## 2. Mission
Har len-den wala: supplier, thekedar, lender, staff, govt.

## 3. Intention
Sahi party, sahi type, sahi bank — payment galat jagah na jaye.

## 4. Screenshots
![website laptop](../shots/master-party-laptop.jpg)
![website phone](../shots/master-party-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-party.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Party ka type uska model tay karta hai; PAN / GST, bank accounts, sites aur categories judte hain.
- **Field: party_type** — string · zaroori · Party Type
- **Field: name** — string · zaroori · Name
- **Field: code** — string · Code
- **Field: phone** — string · Phone
- **Field: email** — string · Email
- **Field: address** — string · Address
- **Field: gstin** — string · Gstin
- **Field: pan** — string · Pan
- **Field: bank_name** — string · Bank Name
- **Field: bank_account_no** — string · Bank Account No
- **Field: bank_ifsc** — string · Bank Ifsc
- **Field: opening_balance** — number · Opening Balance
- **Field: opening_balance_type** — string · Opening Balance Type
- **Field: assigned_site_id** — string · Assigned Site Id
- **Field: security_deposit_amount** — number · Security Deposit Amount
- **Field: item_category_ids** — array · Item Category Ids
- **Field: bank_accounts** — array · Bank Accounts
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Parties: 899 rows. Pehli row: party_type tax_office, name GST, code , status active.
> Naya jodna: `POST /api/owner-app/v1/masters/party` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Parties: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/party/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: website par delete nahi; `POST …/masters/party/<id>/status` + header `Idempotency-Key`, body `{"stamp": "…"}` (band / chalu).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| party_type | `party_type` | filter | — | — | — | — | website list ka apna filter |
| status | `status` | filter | — | — | — | — | website list ka apna filter |
| sort_by | `sort_by` | filter | — | — | — | — | website list ka apna filter |
| sort_dir | `sort_dir` | filter | — | — | — | — | website list ka apna filter |
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.party.view`, add = `masters.party.create`, change = `masters.party.edit`, status = `masters.party.edit`.
- Owner: see, add, change, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: Item Category (supplier), Sites, Bank accounts. Isko chunte hain: Challan, Bill, Payment, Ledger, Dues & Advance.

### Pipeline
- `GET /api/owner-app/v1/masters/party?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/party  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/party/<id>  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/party/<id>/status  (header Idempotency-Key)`
- `GET/POST /api/owner-app/v1/masters/party/<id>/bank-accounts`

## 8. Checklist
- [ ] Parties ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
