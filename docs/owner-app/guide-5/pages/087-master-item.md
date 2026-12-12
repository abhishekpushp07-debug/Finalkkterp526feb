# Items

_App Phase 1 · Masters · Masters · step 3_

## 1. Kahan hai
Settings → Items · `/settings/items`

## 2. Mission
Har kharida jaane wala maal ek item.

## 3. Intention
Challan / bill me item chunte hi unit aur rate sahi aaye.

## 4. Screenshots
![website laptop](../shots/master-item-laptop.jpg)
![website phone](../shots/master-item-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-item.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Item ek category me hota hai, unit aur HSN ke saath. Band item naye form me nahi dikhta.
- **Field: name** — string · zaroori · Name
- **Field: code** — string · Code
- **Field: unit** — string · Unit
- **Field: hsn_code** — string · Hsn Code
- **Field: category** — string · Category
- **Field: category_id** — string · Category Id
- **Field: description** — string · Description
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Items: 245 rows. Pehli row: name Beldar rb20224, code None, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/item` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Items: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/item/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: website par delete nahi; `POST …/masters/item/<id>/status` + header `Idempotency-Key`, body `{"stamp": "…"}` (band / chalu).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| category_id | `category_id` | filter | — | — | — | — | website list ka apna filter |
| sort_by | `sort_by` | filter | — | — | — | — | website list ka apna filter |
| sort_dir | `sort_dir` | filter | — | — | — | — | website list ka apna filter |
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.item.view`, add = `masters.item.create`, change = `masters.item.edit`, status = `masters.item.edit`.
- Owner: see, add, change, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: Item Category, Unit, HSN. Isko chunte hain: Challan, Bill, Stock, Market Rates.

### Pipeline
- `GET /api/owner-app/v1/masters/item?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/item  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/item/<id>  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/item/<id>/status  (header Idempotency-Key)`

## 8. Checklist
- [ ] Items ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
