# Units

_App Phase 1 · Masters · Masters · step 1_

## 1. Kahan hai
Settings → Data Masters → Units · `/settings/masters`

## 2. Mission
Naap ke bina maal ka hisaab nahi: Bag, Ton, Nos, Cum.

## 3. Intention
Sahi unit chun kar qty aur rate galat na ho.

## 4. Screenshots
![website laptop](../shots/master-unit-laptop.jpg)
![website phone](../shots/master-unit-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-unit.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Unit ek naam + symbol + type hai; Item Category me judti hai. Kisi entry / item me lagi unit delete nahi hoti.
- **Field: name** — string · zaroori · Name
- **Field: symbol** — string · zaroori · Symbol
- **Field: unit_type** — string · zaroori · Unit Type
- **Field: conversion_factor** — number · Conversion Factor
- **Field: base_unit_id** — string · Base Unit Id
- **Field: item_category_ids** — array · Item Category Ids
- **Field: status** — string · Status
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Units: 7 rows. Pehli row: name Bag, symbol bag, unit_type count, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/unit` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Units: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/unit/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: `DELETE …/masters/unit/<id>?stamp=…` + header `Idempotency-Key` — kahin laga ho to website ki apni line (jaise Item Category: "Category is still in use — Items / Services: …").

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| unit_type | `unit_type` | filter | — | — | — | — | website list ka apna filter |
| category_id | `category_id` | filter | — | — | — | — | website list ka apna filter |
| include_inactive | `include_inactive` | filter | — | — | — | — | website list ka apna filter |
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.unit.view`, add = `masters.unit.create`, change = `masters.unit.edit`, delete = `masters.unit.delete`.
- Owner: see, add, change, delete. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: —. Isko chunte hain: Item Category, Challan, Bill, Stock, Site Works.

### Pipeline
- `GET /api/owner-app/v1/masters/unit?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/unit  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/unit/<id>  (header Idempotency-Key)`
- `DELETE /api/owner-app/v1/masters/unit/<id>?stamp=  (header Idempotency-Key)`

## 8. Checklist
- [ ] Units ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
