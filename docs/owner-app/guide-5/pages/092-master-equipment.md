# Equipment

_App Phase 1 · Masters · Masters · step —_

## 1. Kahan hai
Settings → Data Masters → Equipment · `/settings/masters`

## 2. Mission
Machine aur uska bhaada.

## 3. Intention
Kiraya sahi machine aur site par.

## 4. Screenshots
![website laptop](../shots/master-equipment-laptop.jpg)
![website phone](../shots/master-equipment-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-equipment.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Naam, type, maalik, hourly / daily rate, abhi ki site.
- **Field: name** — string · zaroori · Name
- **Field: code** — string · Code
- **Field: equipment_type** — string · zaroori · Equipment Type
- **Field: owner_type** — string · zaroori · Owner Type
- **Field: owner_party_id** — string · Owner Party Id
- **Field: hourly_rate** — number · Hourly Rate
- **Field: daily_rate** — number · Daily Rate
- **Field: current_site_id** — string · Current Site Id
- **Field: assignment_date** — string · Assignment Date
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Equipment: 0 rows. Pehli row: list khaali.
> Naya jodna: `POST /api/owner-app/v1/masters/equipment` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Equipment: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/equipment/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: `DELETE …/masters/equipment/<id>?stamp=…` + header `Idempotency-Key` — kahin laga ho to website ki apni line (jaise Item Category: "Category is still in use — Items / Services: …").

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| equipment_type | `equipment_type` | filter | — | — | — | — | website list ka apna filter |
| site_id | `site_id` | filter | — | — | — | — | website list ka apna filter |
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.equipment.view`, add = `masters.equipment.create`, change = `masters.equipment.edit`, delete = `masters.equipment.delete`, status = `masters.equipment.edit`.
- Owner: see, add, change, delete, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: Party, Site. Isko chunte hain: Kiraya.

### Pipeline
- `GET /api/owner-app/v1/masters/equipment?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/equipment  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/equipment/<id>  (header Idempotency-Key)`
- `DELETE /api/owner-app/v1/masters/equipment/<id>?stamp=  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/equipment/<id>/status  (header Idempotency-Key)`

## 8. Checklist
- [ ] Equipment ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
