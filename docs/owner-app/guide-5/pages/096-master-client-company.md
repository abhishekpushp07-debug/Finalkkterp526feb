# Client Companies

_App Phase 1 · Masters · Masters · step —_

## 1. Kahan hai
Settings → Data Masters → Client Companies (Owner) · `/settings/masters`

## 2. Mission
billpe.com client portal ki client company (sirf Owner).

## 3. Intention
Client ko sirf uski sites / individuals dikhein.

## 4. Screenshots
![website laptop](../shots/master-client-company-laptop.jpg)
![website phone](../shots/master-client-company-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/master-client-company.jpg)

## 5. Definitions
- **Kaise kaam karta hai** — Client ka naam, portal naam, contact, sites, individuals.
- **Field: name** — string · zaroori · Name
- **Field: portal_name** — string · Portal Name
- **Field: contact_name** — string · Contact Name
- **Field: contact_phone** — string · Contact Phone
- **Field: status** — string · choices: active, inactive · Status
- **stamp** — List ki har row ke saath. Badalte / band karte / delete karte waqt wahi stamp wapas bhejo.

## 6. Example
> Test company ST7301 me Client Companies: 1 rows. Pehli row: name TEST billpe Preview Client, status active.
> Naya jodna: `POST /api/owner-app/v1/masters/client-company` + header `Idempotency-Key` (naya key har form) + body `{"values": {…}}` → "Client Companies: naya jud gaya". Wahi key dobara = wahi ek master (dohra nahi).
> Badalna: `PUT …/masters/client-company/<id>` + header `Idempotency-Key` + body `{"values": {poora form}, "stamp": "<list ka stamp>"}`. Beech me kisi ne badla → 409 "Kisi ne badal diya — dobara kholiye".
> Delete: website par nahi.

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Search | `q` | text | — | — | — | — | naam / code |

Report check: **Tested (check_g5_masters.py)**

## 7. Rules
- Rights (website ke): see = `sign-in`, add = `sign-in`, change = `sign-in`.
- Owner: see, add, change. Bina master right wala (Step Checker): kuch nahi (sirf jahan right) — app sirf `can` true wale button dikhata hai.
- Mana ki line website ki: `403 Permission denied: <right>`; sirf Owner: `403 Yeh master sirf Owner ke liye hai`.
- Beech me badla: `409 Kisi ne badal diya — dobara kholiye`; master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
- Website par na hone wala kaam: `405` saaf line ke saath (jaise 'Units me band / chalu website par bhi nahi hota').
- History: har save Global History me 'App se' (via app) phone ke naam ke saath. Masters Checking me nahi jaate (website jaisa).
- Offline save nahi. Emergency Lock: har call `451` (khaali jawab) → sirf Darshan; Unlink: `401 Unlinked`.
- Har badlav (POST / PUT / DELETE / status) ke saath header `Idempotency-Key` zaroori: har naye badlav ka naya key, retry par wahi key; bina key = `400`.
- Pehle chahiye: Sites, Parties. Isko chunte hain: billpe.com client portal.

### Pipeline
- `GET /api/owner-app/v1/masters/client-company?q=&cursor=&limit=`
- `POST /api/owner-app/v1/masters/client-company  (header Idempotency-Key)`
- `PUT /api/owner-app/v1/masters/client-company/<id>  (header Idempotency-Key)`

## 8. Checklist
- [ ] Client Companies ki list website jitni rows ke saath khulti hai; search naam / code se.
- [ ] Add: website ke same fields, same zaroori; website ki refusal line dikhti hai.
- [ ] Wahi save key dobara = ek hi master.
- [ ] Change: purane stamp par 409 'Kisi ne badal diya — dobara kholiye'.
- [ ] Delete / band sirf jahan website deti hai; 'In use' par website ki line.
- [ ] Bina right: button nahi; seedha call 403.
- [ ] Global History me 'App se'.
- [ ] Emergency Lock par har call 451 (sirf Darshan); Unlink par 401.
