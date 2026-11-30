# 01 — Pipeline: ek hi darwaza

Saare pate `/api/owner-app/v1` ke neeche hain. Har maang me `Authorization: Bearer <token>` jaata hai (token kaise milta hai: `05-APP-RULES.md`, "Phone jodna aur PIN").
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

Namoone: `samples/version.json`, `samples/catalog.json`, `samples/list-sites.json`, `samples/current-status.json`, `samples/total-party-dues.json`, `samples/check-total-party-dues.json`.

## 2. Report ka jawab (har report ka ek hi dhaancha)

```
{
  "pipeline": "owner-app/v1", "guide_version": "1.0.0",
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

Tile ke khaas nishaan: `role: "info"` = sirf jaankari (kisi jod me nahi); `role: "sum"` = upar ke tiles ka jod; `lock: true` = "Sirf total": number dikhta hai par us ke peeche ki entries is user ko nahi khultin (website par bhi chhota taala hai); `open` khaali aata hai.

### Number likhne ka dhang (`kind`)

App number ko **sirf format** karta hai; badalta nahi.

| `kind` | Kaise dikhana hai | Namoona |
|---|---|---|
| `money2` | Rupaye, paise ke saath, Indian dhang | `163415` → `₹1,63,415.00`; minus: `-₹1,200.50` |
| `money` | Rupaye, bina paise (half-up), Indian dhang | `163415.6` → `₹1,63,416` |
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

## 5. Global lists

`GET /lists/{key}?search=&limit=50&after=` → `{ "list", "name", "items": [ { "id", "name", ... } ], "total", "next", "limit", "search" }`.
`next` `null` nahi hai to "Show more" par `after=<next>` bhejo. Suchi aur har report ka milaan: `03-GLOBAL-LISTS.md`.

## 6. Report check

`GET /check/{id}` → `{ "report", "opens": true, "ok": true, "error": null, "checks": [ { "name", "ok", "left", "right" } ], "checked_at" }`.
`left` aur `right` do number hain jo barabar hone chahiye (pipeline = website; ya ek level ka jod = upar wala number). App me owner kisi bhi report ka check maang sakta hai:
"OK" ya har line ka naam aur dono number dikhao.

## 7. Error

| Status | Matlab | App kya kare |
|---|---|---|
| `400` | Galat filter / maang; `detail` me saaf line | `detail` dikhao |
| `401` | Sign-in khatm ya galat | Darshan parde par lauto, PIN dobara |
| `403` | Is user ko yeh report / list nahi dikhti | `detail` dikhao; report ko suchi se hata do |
| `404` | Aisi report / list nahi | `detail` dikhao |
| `423` | Company ka data abhi save ho raha hai | 2 second baad apne-aap dobara (3 baar tak), phir "Try again" |
| `502` / `5xx` | Website ka address jawab nahi de paaya | "This report could not be read" + "Try again" |

Har error me `{"detail": "..."}` hota hai. App wahi line dikhata hai aur "Try again" ka button; **aadha ya andaze ka number kabhi nahi**.

## 8. Haq

- Haq wahi jo website par. `GET /catalog` sirf wahi reports deta hai jo is user ko dikhti hain.
- Site-limited user ko har report me sirf apni sites milti hain (website khud kaatti hai).
- Kisi block ka haq alag ho to woh block us user ko nahi aata (jaise FD / BG), ya tile `lock: true` ke saath aata hai (jaise PC: sirf total).
