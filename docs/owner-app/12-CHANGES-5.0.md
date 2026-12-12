# 5.0.0 — Guide Book 5.0 + Phase 1 Masters (pipeline `owner-app/v1`, sirf juda)

Pipeline ka koi purana pata, field ya jawab nahi badla. 4.2.1 wala app bina badle chalta rahega.

## Kya juda

1. **Book**: `guide-5/DHARM-GUIDE-5.0.pdf` (tasveer wali) + `guide-5/GUIDE-5.0.md` + `guide-5/pages/*.md` + `guide-5/data/*.json`.
   Har page ke 8 hisse: Kahan hai · Mission · Intention · Screenshots (laptop + phone, ST7301) · Definitions · Example (₹) · Rules · Checklist.
2. **Masters (App Phase 1)** — website ke apne save se, wahi rights, wahi refusal line:

| Kaam | Pata | Body / query |
|---|---|---|
| Saare masters, kram, fields, rights | `GET /api/owner-app/v1/masters` | — (`order`, `masters[].can`, `fields`, `website_place`) |
| List | `GET /api/owner-app/v1/masters/{key}` | `q`, `cursor` / `offset`, `limit`, master ke apne filters; har row me `stamp` |
| Naya | `POST /api/owner-app/v1/masters/{key}` | header `Idempotency-Key`; `{"values": {...}}` |
| Badlo | `PUT /api/owner-app/v1/masters/{key}/{id}` | header `Idempotency-Key`; `{"values": {...poora form}, "stamp": "..."}` |
| Delete (jahan website deti hai) | `DELETE /api/owner-app/v1/masters/{key}/{id}?stamp=...` | header `Idempotency-Key` |
| Band / chalu (jahan website deti hai) | `POST /api/owner-app/v1/masters/{key}/{id}/status` | header `Idempotency-Key`; `{"stamp": "..."}` |
| Party ke bank | `GET/POST /api/owner-app/v1/masters/party/{id}/bank-accounts` | POST: header `Idempotency-Key`; `{"values": {...}}` |

   - Kram: Unit → Item Category → (Service) → Item → Party (`order`).
   - Purana stamp: `409 Kisi ne badal diya — dobara kholiye`. Master hat gaya: `404 Yeh master ab list me nahi hai — list dobara kholiye`.
   - Website par na hone wala kaam: `405` saaf line ke saath. Right nahi: `403` (website ki line); `can` false = button nahi.
   - **Har badlav** (POST / PUT / DELETE / status) ke saath `Idempotency-Key` zaroori (8-100 akshar / ank): naye badlav ka naya key,
     retry par wahi key. Bina key = `400`.
   - Emergency Lock: company band ho to har call `451` (khaali jawab) → app sirf Darshan; Unlink: `401 Unlinked`.
   - Site ↔ Party links: site-limited person ko sirf apni sites ke link dikhte / badalte hain (doosri site = `403`).
   - Client Companies sirf Owner. Har save Global History me "App se". Offline save nahi.
3. **Phone ka naam**: `POST /api/owner-app/v1/phone/link` ab `{"code": "...", "device_name": "Redmi Note 12"}` bhi le sakta hai (40 akshar tak,
   na bhejo to "Phone"). Phone se hua har save Global History me "App se · <phone ka naam>" (`via: "app"`, `via_phone`).
4. **Filter parity (website ↔ app)**: Real Stock Status me `items` (website ki Items chhanni); Individual Ledger me `newest` (website ka "Newest first").

## Phase gate

Sirf App Phase 0 (reports / books) aur App Phase 1 (masters) abhi banao. Phase 2–8 ke sirf mission page hain; unke poore page tab aayenge
jab Owner pichhla phase Accept kare. Book ke "pipeline pending" page (pocket 0b) App Agent abhi na banaye.
