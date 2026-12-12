# Services

_App Phase 1 · Masters · Masters · step 2_

## 1. Kahan hai
Settings → Data Masters → Services · `/settings/masters`

## 2. Mission
Kaam aur bhaade ki categories (Trip, Kiraya, Fee).

## 3. Intention
Service bill sahi category me jaye.

## 4. Screenshots
![website laptop](../shots/master-service-laptop.jpg)
![website phone](../shots/master-service-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-service.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Item Category hi hai, `kind = service`. Isme service items (rate list) bante hain.
- **Field: name** — string · zaroori · Name
- **Field: code** — string · Code
- **Field: parent_id** — string · Parent Id
- **Field: description** — string · Description
- **Field: unit_ids** — array · Unit Ids
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Services: 119 rows. Pehli row: name Bhaada p2389479, code None, kind service, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/service` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Services: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/service/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: `DELETE …/masters/service/<id>?stamp=…` + header `Idempotency-Key` — kahin laga ho to website ki apni line (jaise Item Category: "Category is still in use — Items / Services: …").

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.item_category.view`, add = `masters.item_category.create`, change = `masters.item_category.edit`, delete = `masters.item_category.delete`, status = `masters.item_category.edit`.
- Owner: see, add, change, delete, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: Units. Isko chunte hain: Trip / Kiraya / Fee, Bills.

### Pipeline
- `GET /api/owner-app/v1/masters/service?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/service  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/service/<id>  (header Idempotency-Key)`
- `DELETE /api/owner-app/v1/masters/service/<id>?stamp=  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/service/<id>/status  (header Idempotency-Key)`

## 8. Checklist
- [ ] Services ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
