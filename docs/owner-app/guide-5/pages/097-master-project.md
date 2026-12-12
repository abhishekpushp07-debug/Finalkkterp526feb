# Projects

_App Phase 1 · Masters · Masters · step —_

## 1. Kahan hai
Settings → Projects · `/settings/projects`

## 2. Mission
Kai sites ka work order.

## 3. Intention
Project-wise hisaab.

## 4. Screenshots
![website laptop](../shots/master-project-laptop.jpg)
![website phone](../shots/master-project-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-project.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Naam, code, client, work order no / value, din.
- **Field: name** — string · zaroori · Name
- **Field: code** — string · zaroori · Code
- **Field: description** — string · Description
- **Field: client_name** — string · Client Name
- **Field: work_order_no** — string · Work Order No
- **Field: work_order_value** — number · Work Order Value
- **Field: start_date** — string · Start Date
- **Field: expected_end_date** — string · Expected End Date
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Projects: 3 rows. Pehli row: name Head Office, code HO, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/project` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Projects: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/project/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: website par delete nahi; `POST …/masters/project/<id>/status` + header `Idempotency-Key`, body `{"stamp": "…"}` (band / chalu).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.project.view`, add = `masters.project.create`, change = `masters.project.edit`, status = `masters.project.edit`.
- Owner: see, add, change, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: —. Isko chunte hain: Sites, Reports.

### Pipeline
- `GET /api/owner-app/v1/masters/project?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/project  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/project/<id>  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/project/<id>/status  (header Idempotency-Key)`

## 8. Checklist
- [ ] Projects ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
