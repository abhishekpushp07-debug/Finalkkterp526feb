# 01 — Pipeline: ek hi darwaza

Saare pate `/api/owner-app/v1` ke neeche hain. Har maang me `Authorization: Bearer <token>` jaata hai. Token `POST /phone/open` se milta hai (phone ki `device_key` + user ka PIN):
poora tareeka `05-APP-RULES.md` ke section 3, 4, 5 me hai.
Har number website ke apne address se, usi sign-in ke haq se, usi pal padha jaata hai — koi cache nahi. v4 se pipeline 13 entry (4.2) bana sakta hai, unki photos laga sakta hai aur Checking kar sakta hai — sirf website ke apne save address se (§10-13).

## 1. Pate

| Pata | Kya deta hai |
|---|---|
| `GET /version` | Pipeline ka naam, guide ka version, server ka aaj ka din (IST), user ka naam |
| `GET /catalog` | Is user ko jo reports dikhti hain: group, naam, matlab, filters, levels; global lists ki suchi; `home` (Home ki 35 line, 4 group), `more` ("Aur reports") aur `naye` (5.2: "Naye reports" khaana, `15-CHANGES-5.2.md`) |
| `GET /lists` | Global lists ki suchi |
| `GET /lists/{key}?search=&limit=50&after=` | Ek global list, 50-50 karke, search ke saath |
| `GET /reports/{id}?<filters>` | Ek report (ya uska neeche ka level) |
| `GET /check` | Is user ki har report ka Report check |
| `GET /check/{id}` | Ek report ka Report check |
| `GET /universal/options` | Universal Report: books, chapters, comparison, units, default period, saved views, rakhi hui monthly books |
| `POST /universal/estimate` | Is state se book kitne pages ki banegi (body = state) |
| `POST /universal/books` | Book banana shuru (body = state) → job |
| `GET /universal/books/{id}` | Job ka haal: `status` = `queued` / `running` / `done` / `failed`, `step`, `error`, `meta`, `sections`, `files` |
| `GET /universal/books/{id}/outline` | Chapters ki suchi, har chapter ke pages ke naam |
| `GET /universal/books/{id}/chapters/{key}` | Ek chapter (blocks) |
| `GET /universal/books/{id}/chapters/{key}/page?index=0` | Chapter ka ek page (site / party / item / head / card) |
| `POST /universal/books/{id}/files/{pdf\|xlsx}` | PDF / Excel banana shuru; dobara bulane par haal (`running` / `done` / `failed`) |
| `GET /universal/books/{id}/files/{pdf\|xlsx}` | Bani hui file (bytes) — phone ke share box se bhejo, phone par save mat rakho |
| `GET /files/subcontract-statement/{party_id}?sites=&date_from=&date_to=` | Subcontractor Statement PDF (bytes): block `file` ka `path` + `params` — app khud nahi banata |
| `POST /phone/link` | (bina token) 8-digit Link code → `device_key`. Ek baar. |
| `POST /phone/open` | (bina token) `device_key` + 4-digit PIN → `token` (8 ghante tak) |
| `POST /phone/unlink` | (bina token) `device_key` → phone Unlink |
| `GET /alive` | Yeh sign-in abhi chal raha hai? Har minute ek baar. |
| `GET /create` ... `POST /create/{type}` | Create: 13 entry ke form, Jaanch, Save, Draft (§11) |
| `/photos/...` | Entry ki photos (§12) |
| `/checking/...` | Checking: list, entry, 30 second ghadi, Check / Flag / Reject (§13) |

Namoone: `samples/version.json`, `samples/catalog.json`, `samples/list-sites.json`, `samples/check-total-party-dues.json`, har group ki ek report (`samples/<report-id>.json`),
aur Universal Report ke `samples/universal-options.json`, `universal-estimate.json`, `universal-book.json`, `universal-outline.json`, `universal-chapter-summary.json`.

`GET /catalog` me har report ke saath `door` aata hai: `"reports"` (aam: `/reports/{id}`) ya `"universal"` (Universal Report: neeche section 9).

## 2. Report ka jawab (har report ka ek hi dhaancha)

```
{
  "pipeline": "owner-app/v1", "guide_version": "3.0.0",
  "report":  { "id": "current-status", "name": "Current Status", "group": "current-status", "level_of": null },
  "applied": { "filters": [ { "key": "sites", "label": "Site Filter", "value": [], "text": "All Sites" } ],
               "period":  { "kind": "range", "from": "2026-04-01", "to": "2026-11-30", "text": "01 Apr 2026 to 30 Nov 2026" },
               "choices": { } },
  "levels":  ["Company", "Site", "Tab (entries)", "Entry"],
  "key": "...", "title": "...", "tagline": "...",
  "blocks":   [ ... ],
  "entities": [ { "key": "...", "title": "...", "subtitle": "...", "tag": "...", "blocks": [ ... ] } ],
  "entity_label": "Site"
}
```

- `applied.filters`: lage hue filters **shabdon me**. App inhe report ke upar ek line me dikhata hai (`label: text`).
- `applied.period`: tareekh. `kind` = `range` ("from–to") ya `as_of` ("is din tak"). App `text` dikhata hai.
- `applied.choices`: jin filters ki list report khud deti hai (website par bhi us popup ki apni list hoti hai), unke naam: `{ "suppliers": [ {"id","name"} ] }`. Global list wale filter yahan nahi aate.
- `blocks`: report ka panna, upar se neeche. `entities`: us ke neeche ke panne (jaise har site ka card). `entity_label` batata hai woh kya hain ("Site").

### Blocks

| `type` | Kya hai | Zaroori fields |
|---|---|---|
| `heading` | Chhota sheershak | `text` |
| `headline` | Ek bada number | `label`, `value`, `kind`, `sub` |
| `tiles` | Number ke card | `title`, `items[]`: `label`, `value`, `kind`, `tone`, `sub`, kabhi `open`, `key`, `role`, `lock` |
| `table` | Table | `title`, `columns[]` (`key`, `label`, `kind`), `rows[]`, `total` (ya `null`), `note`, kabhi `page` |
| `facts` | Naam : baat ki jodi | `title`, `items[]` = `[label, text]` |
| `bullets` | Points | `items[]` |
| `note` | Ek line ki tippani | `text` |
| `bars`, `donut`, `columns` | Chart (Universal Report me) | `title`, `kind`, `rows` / `slices` / `categories` + `series` |
| `file` | Ek file ka button (3.2.0 se; abhi sirf Subcontract Report ke ek subcontractor par) | `title`, `about`, `format` (`pdf`), `path`, `params` |

`file` block: button par `title`, neeche chhota `about`. Tap → `GET /api/owner-app/v1{path}?{params}` (params jaise hain waise) → file ke bytes (`Content-Disposition` me naam).
File phone ke share box se bhejo (WhatsApp waghaira) — section `05-APP-RULES.md` 6. Block tabhi aata hai jab is user ko website par bhi yeh file banane ka haq ho; purana app anjaan block chhod de.

Tile ke khaas nishaan: `role: "info"` = sirf jaankari (kisi jod me nahi); `role: "sum"` = upar ke tiles ka jod; `lock: true` = "Sirf total": number dikhta hai par us ke peeche ki entries is user ko nahi khultin (website par bhi chhota taala hai); `open` khaali aata hai.

### Number likhne ka dhang (`kind`)

App number ko **sirf format** karta hai; badalta nahi.

| `kind` | Kaise dikhana hai | Namoona |
|---|---|---|
| `money2` | Rupaye, paise ke saath, Indian dhang | `163415` → `₹1,63,415.00`; minus: `-₹1,200.50` |
| `money` | Rupaye, bina paise (half-up), Indian dhang. **3.1.0 se koi report `money` nahi bhejti** (har rakam `money2`); purane app ke liye dhang yahi rahe | `163415.6` → `₹1,63,416` |
| `count` | Poora number, Indian dhang | `12345` → `12,345` |
| `qty` | Maatra, 3 dashamlav tak | `12.5` → `12.5` |
| `pct` | Pratishat, 1 dashamlav | `42.37` → `42.4 %` |
| `date` | `YYYY-MM-DD` → `28 Nov 2026` | |
| `month` | `YYYY-MM` → `Nov 2026` | |
| `text` | Jaisa hai waisa | |

`value` `null` ho to `—` dikhao. Kahin-kahin poori line pipeline khud likh kar deta hai (`text` kind, jaise `"1 · ₹60.00"`): use jaisa hai waisa dikhao.

## 3. Neeche ke level (drill-down)

Tile me `open`, aur table ki row me `_open`, agla level batata hai:

```
"open": { "report": "current-status.entries", "params": { "field": "bill_value", "date_from": "2026-04-01", "date_to": "2026-11-30" }, "title": "Bill Value" }
```

App tap par `GET /reports/{report}?{params}` maangta hai aur usi drawing code se dikhata hai. `params` ko app **jaisa hai waisa** bhejta hai; khud nahi banata.
`_` se shuru hone wali row ki koi bhi key (jaise `_open`) table me column nahi hai.

## 4. Filters

Har report ke filters `GET /catalog` me aur `02-REPORTS.md` ke point 6 me hain. Bhejne ka dhang (query string):

| `kind` | Kaise bhejna hai |
|---|---|
| `multi` | ids comma se: `sites=id1,id2`. Khaali = sab. |
| `one` | ek id |
| `date` | `YYYY-MM-DD` |
| `choice` | catalog ke `choices` me se ek `id` |
| `text` / `number` | likha hua / number |
| `flag` | `1` ya `0` |

- `hidden: true` wale filter owner nahi chunta; woh `open` ke `params` me aate hain.
- `list` wale filter global list se bharte hain (`/lists/{list}`), 50-50 aur search ke saath, "Show more" = `after`.
- Jis filter ki `list` khaali hai aur `kind` `multi` / `one` hai, uske naam report ke jawab ke `applied.choices` me aate hain (pehle report kholo, phir filter panel bharo) — website par bhi aisa hi hai.
- Galat ya anjaan filter bhejne par `400` aur saaf line aati hai. App koi filter apni taraf se nahi jodta.

### Lambi table (100-100)

Jis table me `page` hai: `{ "offset": 0, "limit": 100, "total": 1176, "more": true, "search": "" }`. Agla panna: wahi maang `offset=100` ke saath. Search: `q=...`.
Report ke upar ke total kabhi panne se nahi katte: total poori report ka hota hai.

### Jin tables me agla panna "cursor" se aata hai

Do reports me website khud panna-panna deti hai, isliye `page` me `offset` ki jagah `after` aata hai:

- **Global history:** `page: { "limit": 25, "more": true, "after": { "before_time": "...", "before_id": "..." } }` → agla panna: wahi maang + `before_time` aur `before_id`.
- **Loan & Interest:** `page: { "limit": 25, "more": true, "after": "..." }` → agla panna: wahi maang + `after=<value>`.

Jis report me kai tables hain (TDS Register, Tax Summary, Bank Book, Audit Book): `page.table` us table ka naam hai; agla panna maangte waqt `table=<naam>&offset=100` bhejo. Tab jawab me sirf wahi table aati hai.

### Tabs

Kuch reports me tiles hi tab hain (TDS Register ke "Tabs", Checking ke "All Pending / 2nd Opinion"): tile me `on: true` = abhi khula tab; tap par us tile ka `open` maango.

## 5. Global lists

`GET /lists/{key}?search=&limit=50&after=` → `{ "list", "name", "items": [ { "id", "name", ... } ], "total", "next", "limit", "search" }`.
`next` `null` nahi hai to "Show more" par `after=<next>` bhejo. Suchi aur har report ka milaan: `03-GLOBAL-LISTS.md`.
`limit` zyada se zyada 200 (list `users` me 100); us se bada maangne par utna hi milta hai, aur jawab ka `limit` batata hai ki kitna laga.

## 6. Report check

`GET /check/{id}` → `{ "report", "opens": true, "ok": true, "error": null, "checks": [ { "name", "ok", "left", "right" } ], "checked_at" }`.
`left` aur `right` do number hain jo barabar hone chahiye (pipeline = website; ya ek level ka jod = upar wala number). App me owner kisi bhi report ka check maang sakta hai:
"OK" ya har line ka naam aur dono number dikhao.

4.2.1 (juda): jawab me `"nothing_to_compare": true|false`. `true` = is period / filter me milane ko kuch tha hi nahi (sab 0 = 0, koi line nahi):
tab `ok` hamesha `false` hai, par yeh galti nahi. App "OK" na likhe, "Milane ko kuch nahi" (grey) likhe. `GET /check` (sab reports) ke
jawab me bhi `nothing_to_compare: [report id...]`; uska `ok` = baaki sab reports OK (in khaali reports ko chhod kar).
5.0.1 (juda): `GET /check` me jo report pehle ek naam chunwati hai (Party / Site / Wallet / Staff, ya Party Type) aur bina chune mana karti hai, woh
person ki apni list ke pehle chalu naam se check hoti hai; us report ki line me `"picked": {filter: id}`. List khaali (ya band) ho to line me
`"nothing_to_pick": true` aur jawab me `nothing_to_pick: [report id...]` — yeh bhi galti nahi, `ok` me nahi ginti. App: "Chunne ko naam nahi" (grey).
Lambi list (ek panne se zyada) ka aakhri panna bhi milaya jaata hai (`"Entries, last page: ..."` line); neeche ke level list ke shuru, beech
aur aakhir ki line se khule jaate hain (3 alag report tak, kul 6). Row ki milaan me ab type, Checking, bank (payments) aur salary slip ka mahina bhi.

## 7. Error

| Status | Matlab | App kya kare |
|---|---|---|
| `400` | Galat filter / maang; `detail` me saaf line | `detail` dikhao |
| `401` | Sign-in khatm (8 ghante poore, Unlink, PIN badla, user band, ya company lock ke baad khuli) | `token` bhool jao, Darshan parde par lauto, PIN dobara |
| `403` | Is user ko yeh report / list nahi dikhti | `detail` dikhao; report ko suchi se hata do |
| `403` + `detail` = `Unlinked` | Phone ab juda nahi | `device_key` mita do, Darshan (`05-APP-RULES.md` section 4) |
| `404` | Aisi report / list nahi | `detail` dikhao |
| `409` | Kaam ab nahi ho sakta (10 photo poori, export bahut bada, phone ki ginti poori) | `detail` dikhao; form / draft waisa hi rakho |
| `423` | Company ka data abhi save ho raha hai | 2 second baad apne-aap dobara (3 baar tak), phir "Try again" |
| `429` | Bahut jaldi-jaldi maang | `Retry-After` second ruk kar dobara; kuch mat dikhao |
| `451` | Company lock hai (Emergency Lock). Body `{"detail": ""}` | Sirf Darshan; memory saaf; kuch mat dikhao (`05-APP-RULES.md` section 5) |
| `503` | Abhi yeh kaam band hai (jaise Link code nahi bana) | `detail` + "Try again"; form / draft waisa hi |
| `502` / `5xx` | Website ka address jawab nahi de paaya | "This report could not be read" + "Try again" |

Har error me `{"detail": "..."}` hota hai. App wahi line dikhata hai aur "Try again" ka button; **aadha ya andaze ka number kabhi nahi**.
`401` aur `451` par app koi line nahi dikhata: seedha Darshan.

## 8. Haq

- Haq wahi jo website par. `GET /catalog` sirf wahi reports deta hai jo is user ko dikhti hain.
- Site-limited user ko har report me sirf apni sites milti hain (website khud kaatti hai).
- Kisi block ka haq alag ho to woh block us user ko nahi aata (jaise FD / BG), ya tile `lock: true` ke saath aata hai (jaise PC: sirf total).

## 9. Universal Report (`door: "universal"`)

Universal Report website ka apna book-maker hai. Book pehle banti hai, phir chapter-chapter padhi jaati hai — bilkul website jaisa. Sirf Owner aur Super Admin.

1. `GET /universal/options` → `books` (5: `whole`, `finance`, `site`, `stock`, `party`; har ek ke `sections`), `chapters` (14: `key`, `title`, `about`, `pages_of`), `compare`, `units`,
   `positions`, `period` (default from–to), `views` (website par bane saved views, `state` ke saath), `monthly.books` (rakhi hui monthly books: `id` = job id), `pickers`, `empty_state`.
2. **State** (book ke filters) = `empty_state` + owner ke chunaav. Fields:

   | field | kya | kahan se |
   |---|---|---|
   | `sections` | Book ke chapters (kisi book ke `sections`, ya owner ka apna chunaav). Khaali = saare 14 | `options.books` / `options.chapters` |
   | `order` | Chapters ka apna kram. Khaali = company ka usual order | `options.chapters` |
   | `site_ids`, `card_site_ids` | Sites; Current Status chapter ke site cards | global list `sites` |
   | `party_types`, `party_ids` | Individual types; Individuals | global lists `party-types`, `parties` |
   | `category_ids`, `item_ids` | Item categories; Items | global lists `item-categories`, `items` |
   | `positions` | `DUE` / `ADVANCE` / `SETTLED` | `options.positions` |
   | `due_above`, `unpaid_days` | "Due above ₹", "Not paid for N days" | number |
   | `date_from`, `date_to` | Period (khaali = 1 April se aaj) | date |
   | `include_idle` | Bina activity wali sites bhi | true / false |
   | `compare`, `compare_from`, `compare_to` | `none` / `month` / `quarter` / `year` / `custom` (custom me dono tareekh zaroori) | `options.compare` |
   | `unit` | `exact` (purane `auto` / `cr` / `lakh` bhi maane jaate hain, par rakam hamesha poori, paise tak) | `options.units` |

   `pickers` batata hai kaun sa field kis global list se bharta hai. Anjaan field ya galat maan par `400` aur website ki apni line.
3. `POST /universal/estimate` (body = state) → `{ pages, sites, parties, items, period }`: book banane se pehle owner ko dikhao.
4. `POST /universal/books` (body = state) → job `{ id, status: "queued", ... }`. Har 1.5 second par `GET /universal/books/{id}` jab tak `status` `done` ya `failed` na ho; beech me `step` dikhao.
   `failed` par `error` dikhao. `429` = do books pehle se ban rahi hain: thodi der baad.
5. `done` ke baad: `outline` → chapters; `chapters/{key}` → chapter ke blocks (wahi block shabd, wahi drawing code); jis chapter ke `pages` hain uska har page `chapters/{key}/page?index=N`.
6. PDF / Excel: `POST .../files/pdf` → `{status: "running"}`; har 2 second par dobara `POST` jab tak `done`; phir `GET .../files/pdf` se file. Share box se bhejo; phone par mat rakho.
7. Saved view: `options.views[].state` ko jaisa hai waisa `POST /universal/books` me bhejo. App se view save / delete nahi hota (aisa koi pata nahi hai).
8. Rakhi hui monthly book: `options.monthly.books[].id` hi job id hai → seedha `GET /universal/books/{id}`, `outline`, chapters.
9. Ek user ki 3 books rakhi jaati hain: chauthi banane par sabse purani hat jaati hai (chahe website par bani ho). Hati hui book par `404` "This book is no longer kept. Prepare it again."

`GET /reports/universal-report` Universal Report ka pehla panna hai (books, chapters, saved views, monthly books ki suchi) — group ke card ke liye.

## 10. Padhna aur likhna (v4)

Pipeline ke likhne wale pate sirf yeh hain: **Create** (13 entry, §11), unki **photos** (§12), **Checking** (§13) aur Universal Report ki book / file (§9).
Har save website ke apne save address se, usi aadmi ke haq aur usi ki sites ke saath hota hai; pipeline na koi hisaab lagata hai, na apna record rakhta hai.
App se **edit, delete, cancel aur Settings nahi**: aisa koi pata hai hi nahi.

Phone ka `token` sirf is darwaze (`/api/owner-app/v1/...`) par chalta hai. Website ke kisi bhi doosre pate par wahi token `403` paata hai
("The app can only read reports"), chahe us user ko website par woh kaam karne ka haq ho. Darwaza bhi andar se sirf upar wale save address bula sakta hai;
koi aur website save phone ke sign-in se ho hi nahi sakta ("The app cannot make this change; use the website").

## 11. Create: 13 entry, website ke apne save se

Kram (owner ka): Supplier Challan · Individual Bill (supplier nahi) · Payment · Daily Kharch · Govt Receipt / RA bill · P2 New Deal · P2 Receipt ·
Site Transfer · Labour entry (haazri) · Trip · Kiraya (istemal) · Fee entry · Other Income (aakhri chhe 4.2 me).
Suchi me sirf woh jinke saare haq website par hain (Fee = Fee entry + Bill banana, website ka niyam).
Har form ke box, list aur niyam: `07-CREATE.md` (apne-aap banti hai).

| Pata | Kaam |
|---|---|
| `GET /create` | Create button ki suchi: sirf woh types jinka is aadmi ko website par haq hai (`types[]`: `key`, `name`, `about`). Khaali suchi = Create button mat dikhao. |
| `GET /create/{type}` | Form: `fields[]` (`key`, `label`, `kind`, `required`, `list` / `option` / `choices`, `when`, `default`, `about`, `columns`, `most`) aur `photos.most` = 10. |
| `GET /create/{type}/options/{name}?box=value` | Form ki apni list (wallet, payment type, party ke bill, items, P2 deal ...). Jis box par list tiki hai (`party_id`, `site_id`) woh query me bhejo. Har item: `id`, `name` (+ kuch extra jaise `party_type`, `units`, `balance`). |
| `POST /create/{type}/jaanch` `{"values": {...}}` | **Jaanch**: website ka apna save chalta hai aur usi pal poora wapas ho jaata hai (kuch save nahi hota, koi number nahi khata). Jawab `ok`, `errors[]`, `preview[]`, `warnings[]` (halki baatein, save nahi rukta; aksar khaali), `warning` (sirf tab, jab ruk kar "phir bhi save" poochna ho — neeche 4), `mode`. |
| `POST /create/{type}` `{"values": {...}}` + header `Idempotency-Key` | **Save**: `ok: true` + `entry` (`type`, `id`, `number`, `module`, `checking: "unchecked"`) + `message`; ya `ok: false` + `errors[]` / `warning`. |

Box (`values`) ke niyam:

1. Sirf form ke `key`. Anjaan box = `400`. Jo box `when` ki wajah se chhupa hai use mat bhejo (bheja to pipeline khud hata deta hai).
2. `kind`: `money` = number, 2 decimal tak · `number` = number · `date` = `"YYYY-MM-DD"` · `list` = global list (`/lists/{list}`) ki `id` · `option` = `options/{option}` ki `id`
   (`most` > 1 ho to id ki list) · `choice` = `choices[].id` · `lines` = list, har line `{column key: value}` (`columns` me) · `flag` = `true` / `false` · `text` = 500 akshar tak.
3. `default: "today"` = aaj (server ki tareekh); khaali chhodo to server aaj lagata hai. Doosre `default` khaali box ki jagah lagte hain.
4. `when: {"field": k, "in": [...]}` = box tabhi dikhao jab `k` in me se ho; `not_in` = jab na ho; list = sab sach hon.

Jaanch aur Save:

1. Pehle **Jaanch**, phir **Save**. Save button tabhi jab Jaanch `ok: true`. Jaanch ke baad koi box badla → dobara Jaanch.
2. `errors[]` website ke apne shabd hain (form wale aur save wale). Jaisa aaya waisa dikhao, upar se neeche.
3. `preview[]` = website ke apne number (`label`, `value`, `kind`, §2 ka dhang). App kuch nahi jodta. "Entry number (save par yahi ya agla)": beech me kisi ne entry banayi to save par agla number.
4. `warning` (jaise "Company Challan No ... is already on another challan"): `warning.message` aur `warning.matches[]` dikhao. Aadmi "phir bhi save" chune to
   `warning.confirm_box` (`confirm_duplicate`) = `true` karke dobara Jaanch, phir Save.
5. **Save key:** form khulte hi ek naya key (UUID; 8-100 akshar `A-Z a-z 0-9 . _ : -`), header `Idempotency-Key`. Jawab nahi aaya / internet gaya / timeout →
   **wahi values aur wahi key** se dobara Save: wahi ek entry milti hai, doosri kabhi nahi. Do baar tap = ek entry. Wahi key + badli values = `ok: false`
   "This save key was already used for different values". Save ho gaya to naya form = naya key.
6. `423` ("Company data is being saved right now" / "This save is still pending") = 2 second ruk kar wahi key se dobara. `403` = website par bhi haq nahi. `401` / `451` = Darshan.
7. Nayi entry website ki Checking me **Unchecked** jaati hai; uski history me "App se" likha aata hai.
8. Jaanch ka `mode` (4.2): `"trial"` = upar jaisa (website ka save chala kar wapas, `preview` me figure). `"checks_only"` = Owner ne website par
   Settings → Android app → "Jaanch: sirf checks" chalu kiya hai: sirf form ki jaanch, `preview` khaali, `note` line dikhao; figure aur warning Save ke jawab me aate hain.
9. Trip me isi gaadi ka isi din ka doosra bhaada: `warning` (`code: "double_fare"`), wahi `confirm_box` (`confirm_duplicate`), jaise challan number.

### Draft (4.2) — form beech me chhodna

`GET /version` ka `drafts`: `{ "most": 20, "days": 7, "save_key_days": 30, "jaanch_again": true }`.

1. Draft = sirf bhare hue box (`values`), chune hue naamon ke `name` (dikhane ke liye) aur us form ki save key. Koi list, rakam, balance ya photo nahi.
2. Phone ke band store (Keystore se band) me, zyada se zyada `most` (20). `days` (7) din se purana draft apne-aap mitao.
3. Save `ok` par wahi draft turant mitao. Unlink (`403 Unlinked`), Emergency Lock (`451`) par saare draft mitao. Darshan par aur PIN ke bina draft kabhi na dikhe.
4. Draft kholne par **Jaanch dobara** (`jaanch_again`), phir Save — **wahi save key**. Server key `save_key_days` (30) din se kam nahi rakhta, to pehle ka bheja hua
   (jiska jawab nahi aaya tha) Save bhi wahi ek entry deta hai, doosri kabhi nahi.

## 12. Photos (entry ki, website ki apni photo jagah me)

| Pata | Kaam |
|---|---|
| `GET /photos/{type}/{entry_id}` | `count`, `pdfs` (website par lage PDF, 10 me nahi gine jaate), `most` (10), `can_add`, `note`, `photos[]` (`id`, `name`, `size`, `type`, `added_at`, `by`, `thumb`, `original`) |
| `POST /photos/{type}/{entry_id}` `{"file_name", "size", "content_type", "sha256"}` | Shuru: `upload_id`, `chunk_size`, `total_chunks`; ya `duplicate: true` (yahi photo pehle se hai) |
| `PUT /photos/uploads/{upload_id}/{index}` (body = photo ke bytes, `Content-Type: application/octet-stream`) | Ek hissa: `index` 0 se; har hissa `chunk_size` tak (aakhri chhota) |
| `POST /photos/uploads/{upload_id}/complete` | `photo` (`id`, `name`, `size`), `duplicate` |
| `GET /photos/{type}/{entry_id}/{photo_id}/thumb` · `/original` | Photo (chhoti / poori); `thumb` / `original` jawab me pehle se bane pate hain |

1. Photo **Save ke baad** (entry ki `id` chahiye). Ek entry par app se **10 tak**; 11vi par `409` "Ek entry par app se 10 photo tak".
2. Phone par pehle chhoti karo: lambi taraf 1600 px tak, JPEG quality ~80 (ek photo ~1 MB se kam). Sirf JPG / PNG / WebP.
3. `sha256` = chhoti ki hui file ka (hex). Hissa fail ho to wahi hissa dobara; `complete` fail ho to `complete` dobara.
4. Website par wahi photos usi entry me dikhti hain (wahi jagah, wahi haq).
5. Jo file server ne mana ki (galat type, 10 poori, sha256 alag), uska koi tukda nahi bachta; app use dobara chhota karke ya chhod kar aage badhe.
6. Checking ka haq (bina View ke): entry jab tak Unchecked / Flagged hai, uski saari photos sirf Checking ke pate se (§13), aur tabhi jab usi aadmi ne pehle `POST /checking/{module}/{id}/open` se entry kholi ho (uski apni review ghadi). Khole bina ya faisle ke baad woh photos `403`. 4.2.1: aur kholne ke **30 minute** baad bhi `403` (dobara `open` karne par phir 30 minute); Owner ko hamesha.

## 13. Checking (website ki apni Checking)

| Pata | Kaam |
|---|---|
| `GET /checking?type=&search=&page=1&limit=25` | Website ki waiting list, nayi pehle: `total`, `types[]` (`key`, `name`, `count`), `entries[]` (`module`, `id`, `type`, `number`, `date`, `site`, `party`, `amount`, `remarks`, `by`, `at`, `status`, `flag_reason`, `flagged_by`, `own`, `can_decide`), `next` |
| `GET /checking/{module}/{id}` | `facts[]` (label, value, kind), `lines[]`, `edits[]` (save ke baad ke badlav), `own`, `status`, `can_decide`, `read_only`, `photos` (pata) |
| `POST /checking/{module}/{id}/open` `{"session_id": "..."}` | Review ki 30 second ghadi: `remaining_seconds`, `min_review_seconds` |
| `POST /checking/{module}/{id}` `{"status": "checked" / "flagged" / "rejected", "reason": "...", "confirmed": true}` + `Idempotency-Key` | `ok`, `status`, `message`; ya `ok: false` + `errors[]` (website ke shabd), `wait: true` = ghadi baaki |
| `GET /checking/{module}/{id}/photos` · `.../photos/{photo_id}/thumb` | Entry ki photos |

1. Entry kholte hi `open` (har khule parde ka ek `session_id`). Check button par `remaining_seconds` ki ulti ginti; 0 par hi chalu.
2. **Check** se pehle confirm box (`confirmed: true`). **Flag / Reject** me `reason` zaroori ("Please add a reason").
3. Button sirf jab `can_decide: true` (4.2: list ke har card par bhi). Website ka niyam: apni entry (`own`), apni hi pehli Flag / Reject ki 2nd Opinion, ya final Rejected = `false`.
   Register ki row se khuli entry (`GET /entries/{module}/{id}`) me `read_only: true` = is aadmi ko Checking ka haq nahi: sirf dekhna, koi button nahi.
4. Flag hui entry list me rehti hai (2nd Opinion): faisla doosra checker karta hai; website ke shabd jaise aaye waise dikhao.
5. Home par Checking ki ginti = `GET /checking?limit=1` ka `total`.
6. Faisla bhi save hai: naya `Idempotency-Key` har faisle ka; jawab na aaye to wahi key se dobara.
