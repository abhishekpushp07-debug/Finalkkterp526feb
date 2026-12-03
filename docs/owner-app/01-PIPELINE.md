# 01 — Pipeline: ek hi darwaza

Saare pate `/api/owner-app/v1` ke neeche hain. Har maang me `Authorization: Bearer <token>` jaata hai. Token `POST /phone/open` se milta hai (phone ki `device_key` + user ka PIN):
poora tareeka `05-APP-RULES.md` ke section 3, 4, 5 me hai.
Pipeline sirf padhta hai. Har number website ke apne address se, usi sign-in ke haq se, usi pal padha jaata hai — koi cache nahi.

## 1. Pate

| Pata | Kya deta hai |
|---|---|
| `GET /version` | Pipeline ka naam, guide ka version, server ka aaj ka din (IST), user ka naam |
| `GET /catalog` | Is user ko jo reports dikhti hain: group, naam, matlab, filters, levels; aur global lists ki suchi |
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

## 7. Error

| Status | Matlab | App kya kare |
|---|---|---|
| `400` | Galat filter / maang; `detail` me saaf line | `detail` dikhao |
| `401` | Sign-in khatm (8 ghante poore, Unlink, PIN badla, user band, ya company lock ke baad khuli) | `token` bhool jao, Darshan parde par lauto, PIN dobara |
| `403` | Is user ko yeh report / list nahi dikhti | `detail` dikhao; report ko suchi se hata do |
| `403` + `detail` = `Unlinked` | Phone ab juda nahi | `device_key` mita do, Darshan (`05-APP-RULES.md` section 4) |
| `404` | Aisi report / list nahi | `detail` dikhao |
| `423` | Company ka data abhi save ho raha hai | 2 second baad apne-aap dobara (3 baar tak), phir "Try again" |
| `429` | Bahut jaldi-jaldi maang | `Retry-After` second ruk kar dobara; kuch mat dikhao |
| `451` | Company lock hai (Emergency Lock). Body `{"detail": ""}` | Sirf Darshan; memory saaf; kuch mat dikhao (`05-APP-RULES.md` section 5) |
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

## 10. Sirf padhna

Pipeline me koi likhne wala pata nahi hai. `POST` sirf Universal Report ki book / file banane ke liye hai (website par bhi wahi button hai; koi entry nahi banti).
Checking dashboard se koi entry kholi, pass ya flag nahi hoti; Salary TDS jama nahi hota; Global history sirf dikhti hai.

Phone ka `token` sirf is darwaze (`/api/owner-app/v1/...`) par chalta hai. Website ke kisi bhi doosre pate par wahi token `403` "The app can only read reports" paata hai,
chahe us user ko website par woh kaam karne ka haq ho. Yaani app se koi entry ban hi nahi sakti.
