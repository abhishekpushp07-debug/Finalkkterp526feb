# Universal Report

_App Phase 0 · Gold (reports & books) · Books aur hisaab_

## 1. Kahan hai
Menu → Universal Report · `/universal-report`

## 2. Mission
Ek hi book me poori company: 14 chapters, 5 tarah ki book (Whole-company, Finance, Site, Stock, Party). Website ka apna book-maker; pipeline use bina chhue paas karta hai.

## 3. Intention
Mahine ya kisi bhi period ki poori report ek jagah padhna aur PDF / Excel bhejna.

## 4. Screenshots
![website laptop](../shots/universal-report-laptop.jpg)
![website phone](../shots/universal-report-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/universal-report.jpg)

## 5. Definitions
- **Kaise padhein** — Yeh report `/reports/...` se nahi, `/universal/...` darwaze se chalti hai (`door: universal`): pehle book banti hai (POST), phir `status: done` hone par outline, chapter aur page padhe jaate hain. Filters query me nahi, book ke `state` (JSON body) me jaate hain; `empty_state` se shuru karo. Har chapter / page pehle se pipeline ke block shabdon me hai. Website par bane saved views `views[].state` ke saath aate hain: wahi state bhej kar book banao. App se view save / delete nahi hota. Ek user ki 3 books rakhi jaati hain; chauthi banane par sabse purani hat jaati hai (website par bani book bhi). Ek company me ek samay par 2 books ban sakti hain.
- **Books** — Screen ka figure · ST7301: 5
- **Chapters** — Screen ka figure · ST7301: 14
- **Saved views** — Screen ka figure · ST7301: 0
- **Monthly books kept** — Screen ka figure · ST7301: 1
- **Table: Books** — Columns: Book, Chapters, Chapters in it
- **Table: Chapters** — Columns: Chapter, What it has, One page per
- **Table: Monthly books (kept)** — Columns: Month, Period, Prepared
- **Filter: Chapters** — Book ke chapters (`/universal/options` ke `books[].sections` / `chapters[].key`). Khaali = saare 14.
- **Filter: Chapter order** — Chapters ka apna kram. Khaali = company ka usual order.
- **Filter: Site cards (Current Status)** — Current Status chapter me kin sites ke card chhapen. Khaali = har site.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 12 Dec 2026
> Owner Home → 'Universal Report' kholta hai (pipeline `GET /api/owner-app/v1/reports/universal-report`).
> Screen par: Books = 5 · Chapters = 14 · Saved views = 0 · Monthly books kept = 1
> Table 'Books' ki pehli line: Book Whole-company book, Chapters 14, Chapters in it Current Status, Company Insights, Executive summary, Site pages, Budget against spend, Stock status, Stock item pages, Work Programme, Party-wise purchases, Dues and advances, Individuals register, Party pages, Definitions, Data checks
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Books** (ST7301, pehli 5 of 5 rows)

| Book | Chapters | Chapters in it |
|---|---|---|
| Whole-company book | 14 | Current Status, Company Insights, Executive summary, Site pages, Budget against spend, Stock status, Stock item pages, Work Programme, Party-wise purchases, Dues and advances, Individuals register, Party pages, Definitions, Data checks |
| Finance book | 8 | Current Status, Company Insights, Executive summary, Budget against spend, Dues and advances, Individuals register, Definitions, Data checks |
| Site book | 6 | Current Status, Executive summary, Site pages, Work Programme, Definitions, Data checks |
| Stock book | 6 | Stock status, Stock item pages, Work Programme, Party-wise purchases, Definitions, Data checks |
| Party book | 6 | Dues and advances, Individuals register, Party pages, Party-wise purchases, Definitions, Data checks |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `site_ids` | multi | sites | — | — | — |  |
| Individual types | `party_types` | multi | party-types | — | — | — |  |
| Individuals | `party_ids` | multi | parties | — | — | — |  |
| Item categories | `category_ids` | multi | item-categories | — | — | — |  |
| Items | `item_ids` | multi | items | — | — | — |  |
| Due / Advance / Settled | `positions` | multi | — | Due, Advance, Settled | — | — |  |
| Due above (₹) | `due_above` | number | — | — | — | — |  |
| Not paid for N days | `unpaid_days` | number | — | — | — | — |  |
| From | `date_from` | date | — | — | — | — |  |
| To | `date_to` | date | — | — | — | — |  |
| Include sites with no activity | `include_idle` | flag | — | — | — | — |  |
| Comparison | `compare` | choice | — | None, one month earlier, three months earlier, one year earlier, chosen dates | none | — |  |
| Comparison From | `compare_from` | date | — | — | — | — |  |
| Comparison To | `compare_to` | date | — | — | — | — |  |
| Amount unit | `unit` | choice | — | Exact (to the paisa) | exact | — |  |
| Chapters | `sections` | multi | — | — | — | — | Book ke chapters (`/universal/options` ke `books[].sections` / `chapters[].key`). Khaali = saare 14. |
| Chapter order | `order` | multi | — | — | — | — | Chapters ka apna kram. Khaali = company ka usual order. |
| Site cards (Current Status) | `card_site_ids` | multi | sites | — | — | — | Current Status chapter me kin sites ke card chhapen. Khaali = har site. |

### Levels
Book → Chapter → Page (site / party / item / head / card)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right website ka apna niyam. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Book taiyaar nahi: 409 'The book is not ready yet'. Book hat chuki: 404 'This book is no longer kept. Prepare it again.' Do books pehle se ban rahi hain: 429. Galat filter: 400 website ke apne shabdon me. `job.status = failed` ho to `job.error` dikhao. Report check: books, chapters, saved views aur monthly books ki ginti = website.

### Pipeline
- `GET /api/owner-app/v1/reports/universal-report`
- `GET /api/owner-app/v1/check/universal-report`

## 8. Checklist
- [ ] Home / Aur reports par 'Universal Report' sahi jagah (#34) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 12 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`site_ids`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual types' (`party_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individuals' (`party_ids`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Item categories' (`category_ids`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Items' (`item_ids`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Due / Advance / Settled' (`positions`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Due above (₹)' (`due_above`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Not paid for N days' (`unpaid_days`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Include sites with no activity' (`include_idle`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Comparison' (`compare`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Comparison From' (`compare_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Comparison To' (`compare_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount unit' (`unit`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Chapters' (`sections`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Chapter order' (`order`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Site cards (Current Status)' (`card_site_ids`) website jaisa: same choices, same default, same result.
- [ ] Level 'Book' tap se khulta hai.
- [ ] Level 'Chapter' tap se khulta hai.
- [ ] Level 'Page (site / party / item / head / card)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
