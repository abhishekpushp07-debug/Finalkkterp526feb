# Sites

_App Phase 1 · Masters · Masters · step —_

## 1. Kahan hai
Settings → Sites · `/settings/sites`

## 2. Mission
Kaam ki jagah; har entry ki ghar.

## 3. Intention
Sahi site par entry; site-limited user ki seema.

## 4. Screenshots
![website laptop](../shots/master-site-laptop.jpg)
![website phone](../shots/master-site-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-site.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Project, naam, code, pata, Office site.
- **Field: project_id** — string · zaroori · Project Id
- **Field: name** — string · zaroori · Name
- **Field: code** — string · zaroori · Code
- **Field: address** — string · Address
- **Field: is_office** — boolean · Is Office
- **Field: retention_due_date** — string · Retention Due Date
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Sites: 7 rows. Pehli row: name Lock Test Site, code LOCKT, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/site` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Sites: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/site/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: website par delete nahi; `POST …/masters/site/<id>/status` + header `Idempotency-Key`, body `{"stamp": "…"}` (band / chalu).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| project_id | `project_id` | filter | — | — | — | — | website list ka apna filter |
| status | `status` | filter | — | — | — | — | website list ka apna filter |
| include_inactive | `include_inactive` | filter | — | — | — | — | website list ka apna filter |
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `masters.site.view`, add = `masters.site.create`, change = `masters.site.edit`, status = `masters.site.edit`.
- Owner: see, add, change, status. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: Project. Isko chunte hain: Har entry, Har report.

### Pipeline
- `GET /api/owner-app/v1/masters/site?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/site  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/site/<id>  (header Idempotency-Key)`
- `POST /api/owner-app/v1/masters/site/<id>/status  (header Idempotency-Key)`

## 8. Checklist
- [ ] Sites ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
