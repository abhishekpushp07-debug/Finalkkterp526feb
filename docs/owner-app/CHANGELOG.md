# Changelog

## 5.6.0 — Kai Site Filter, reverse entry, Report Pin (18 Dec 2026)

- Full Reports (59): `site` ab multi (`?site=a,b`); ek site wala purana link wahi jawab; website par bhi kai site; Excel / PDF / Check wahi sites.
- Category Kharch ki reverse line apni hi entry kholti hai; entry jawab me `original` (asli entry ka pata).
- Home ke upar Pin: `catalog.pinned`, `GET/PUT /pins`, har vyakti ki apni, 8 tak; haq hate to chhupti hai, mitti nahi. Poora: `19-CHANGES-5.6.md`.

## 5.5.1 — App Agent ki W-44 / W-47 aur review ke baad (18 Dec 2026)

- Category Kharch ki har line ab phone par khulti hai: Daily Kharch = `GET /entries/expenses/{id}`, Wallet Spend = `wallet-ledger` (wahi wallet, wahi din). Website ka page-pata ab nahi aata (W-44).
- दिखाओ roop ka naam report jaisa ho to saath me website ka khaana: "Audit Trail (Full Reports)", "Stock Movement (Full Reports)", "Consumption Analysis (Full Reports)", "Dead Stock (Full Reports)" (W-47). Har दिखाओ roop par naya `form_of` (kis report ka roop).
- Full Reports: From / Period sirf jahan website report padhti hai (7 reports, list `18-CHANGES-5.5.md` §6); Site har Full Report me (website guard har padhai par lagata hai; 5.5.0 me 5 reports se hata Site wapas). Aankde nahi badle.
- Category Kharch: staff ko Wallet Spend sirf apne diye wallets ka (website bhi); band wallet ki line bhi wallet ledger me khulti hai.
- Check everything ka jawab: kaam ke ant ka haq bhi yaad (R-BUG-602), wallet ka haq hat jaaye to purana jawab nahi dikhta.

## 5.5.0 — Aur kaam ki reports (17 Dec 2026)

- 30 nayi reports phone ko: `naye.groups` me 6 group aur (`box: "Aur kaam ki reports"`), catalog me 105, 8 naye दिखाओ roop, sab par Excel / PDF, Check everything me; Party Transactions `either`; namoone `samples/aur/`. Pehli 75 aur Home ki 35 lines wahi. Poora: `18-CHANGES-5.5.md`.

## 5.4.2 badlav (version 5.4.1 hi) — Phase 1: files, Hindi PDF, sample answers, account band suraksha (18 Dec 2026)

- Bani hui file par haq / site dobara (`403` + wajah); PDF me Hindi sahi; guide me Sample answers (`page` sahi); staff maang ka ek faisla, band ka din pakka. Poora: `17-CHANGES-5.4.md` §9.

## 5.4.1 — Review ke baad (17 Dec 2026)

- `GET /jobs/latest/{kind}`; wahi kaam = wahi job; queue heartbeat; company-wise baari; aaj ke haq se jawab / file.
- Owner close me `company_code`; cancel dobara = `200`; report jawab me `either` / `files`; band company par phone / CA link bhi band. Poora: `17-CHANGES-5.4.md` §8.

## 5.4.0 — Background kaam, sabki Excel / PDF, saaf jawab (17 Dec 2026)

- Check everything (ab 75 + roop) aur Excel / PDF background me: `POST /jobs/check`, `POST /jobs/files/{report}/{fmt}`, `GET /jobs/{id}`, `GET /jobs/{id}/file`.
- Naye 25 + har दिखाओ roop par `files`. Report `either` (Party Transactions: party type ya party pehle). Catalog `empty` (role me koi report nahi, kyun).
- Account (Play Store): `POST /sign-out` (har session), `/account/close` (staff: Owner ki manzoori; Owner: 30 din baad company band), `/version` me `company`.
- Company Insights: Active Loans, Total Supplier Bills, Cumulative kharcha ke card ab apni report se milte hain. Book `guide-5/DHARM-GUIDE-5.4.pdf`. Poora: `17-CHANGES-5.4.md`.

## 5.3.0 — Tareekh ki khidki, Wallet naam, Checking tag (16 Dec 2026)

- Create: entry-din box par `days` (aaj + pichhle 3 din, India time; Owner / Super Admin koi bhi din), chips Aaj / Kal / Parson / 3 din pehle, `hint`, `outside`.
- Jaanch bhi ab khidki se pehle ka din mana karti hai (Save jaisi line), "sirf checks" switch me bhi.
- Wallet ledger: column `name` par `above: narration` = ek khaane me naam upar, narration neeche; narration me likhne wale ke apne remarks.
- Checking card: `late` ("2 din baad likhi" + likhne ka samay). Book ab `guide-5/DHARM-GUIDE-5.3.pdf`. Poora: `16-CHANGES-5.3.md`.

## 5.2.0 — Naye 25 reports phone par (16 Dec 2026)

- Catalog me ab 75 reports (pehli 50 + Naye 25), levels aur `dikhao` ke saath. Naya: `naye` = Home ka khaana "Naye reports" — upar Important (8), phir 6 group.
  Important = app ki 2nd story (`naye.story.place`). Poora: `15-CHANGES-5.2.md`.
- `more` ki har report me ab `dikhao` bhi (R-BUG-507). Jis roop ki report is vyakti ke haq me nahi par roop hai, woh roop akela dikhta hai (R-BUG-505).
- Book ab `guide-5/DHARM-GUIDE-5.2.pdf` (+ `GUIDE-5.2.md`); 5.0 ki purani book zip me nahi.
- Check everything abhi bhi pehli 50 aur unke roop. Koi number, jawab ya pata nahi badla.

## 5.1.0 — Phone ko pehli 50 reports (14 Dec 2026)

- Catalog, Aur reports aur Check everything me sirf 50 reports (Home ki 28 + 22), levels ke saath. Baaki 137 ka record `REPORTS-50.md` me (baad me bhejenge).
- Naya: catalog entry me `dikhao` (ek report ke doosre roop, 12 reports par kul 28). App me "दिखाओ" chunaav. Poora: `14-CHANGES-5.1.md`.
- Koi number, jawab ya pata nahi badla.

## Report check, 14 Dec 2026 (sirf juda, koi jawab nahi badla)

- Website catalog wali reports (Expense, Inventory, Site to Site, FD & BG, Roznamcha, Full, Salary, Quick, WP): har table ki **pehli line, phir har teesri
  (4, 7, 10 …) aur aakhri line** website ki usi jagah wali line se khaana-khaana milti hai (`<table>: lines 1, 4, 7 … and the last = website, box by box`,
  `left` = sahi lines, `right` = jaanchi lines, `note` = pehli 3 galat lines). Har footer total hamesha milta hai (`<table> · <khaana>: total = website`).
- Puraana `footer = every website row added` isi me aa gaya (ab har table ka, Full Reports ke bhi). Code: `backend/owner_app/rowcheck.py`.

## 5.0.0 — Guide Book 5.0 (tasveer wali) + App Phase 1 Masters

- Nayi book `guide-5/`: har report / book / master ka page, 8 hisse, laptop + phone screenshot (ST7301), ₹ wala example, checklist.
- Masters pipeline: `GET /masters`, list, naya, badlo (stamp), delete / band-chalu sirf jahan website deti hai, party ke bank. Global History "App se".
- Filter parity: Real Stock Status `items`, Individual Ledger `newest`. Poora: `12-CHANGES-5.0.md`. Koi purana jawab nahi badla.

## 4.2.1 — sirf juda: 13 ke 13 Jaanch namoone, `nothing_to_compare`, Owner ko Dohra bhaada ka ₹, Checking photo 30 minute

- Jaanch ke namoone ab saaton purane form ke bhi (`create.<form>.jaanch.json`), aur Bill switch band ka jawab.
- Report check: `nothing_to_compare` (khaali milaan = grey, galti nahi); row me type / Checking / bank / slip ka mahina; aakhri panna; neeche ke level shuru-beech-aakhir se.
- Trip Dohra bhaada: Owner ko pichhle challan ka ₹ bhi. Checking photo: `open` ke 30 minute baad `403`.
- Guide zip download se pehle apne aap poori hone ki jaanch; adhoori ho to `503` saaf line ke saath. Poora: `11-CHANGES-4.2.1.md`.

## 4.2.0 — 13 Create, Draft, Jaanch `mode`, Light / Dark roop

- 6 naye Create: Site Transfer, Labour entry, Trip, Kiraya, Fee entry, Other Income (ab 13; Fee = Fee + Bill ka haq). Trip ka `double_fare` warning.
- `/version` me `drafts` (20, 7 din, save key 30 din+, Jaanch dobara). Draft aur Theme hi naye phone par rehne wali cheezein.
- Jaanch ka `mode`: `trial` / `checks_only` (Owner ka website switch). Checking card par `can_decide`; entry me `read_only`; photo me `pdfs`.
- Report check row-row aur ek level neeche; khaali milaan kabhi OK nahi. Salary Register payouts: pad aur staff search filter.
- Naye panne: `09-CHANGES-4.2.md`, `10-LOOK.md`, `look/` (10 tasveer + `design-4.2.json`). Error table me `409`, `503`.
- Naye namoone: 13 form ke dhaanche, naye 6 ki Jaanch, Trip warning, checks-only Jaanch, create-only lists, `version` (`09-CHANGES-4.2.md` §9).

## 4.1.0 — Create bina View, photos, Checking poora, registers poore

- Create-only person: saaton form, lists me sirf naam (rakam `null`), Jaanch me entry ke apne number. Bill type `office_expense` juda.
- Photos: us type ki kisi bhi entry par; View nahi to `count` + sirf apni photo; theek 10, do phone ek saath bhi.
- Home line 35 = Checking ka kaam (`flow: "checking"`); purani report "Aur reports" me.
- Checking: website jaise filters (type, sites, status, tareekh), entry ki apni tareekh, `POST .../open` = ghadi + poori entry, `can_decide`.
- Registers: website jaise filters, row → entry (`_open.entry` + `GET /entries/{module}/{id}`), Excel / PDF (`files`, `GET /reports/{id}/files/{excel|pdf}`), Report check row-by-row aur screen ke filters ke saath.
- Jaanch ka suraksha saboot (pata nahi badla). Poora: `08-CHANGES-4.1.md`.

## 4.0.0 — Create, photos, Checking, Home 35, 13 registers

- `GET /catalog` me `home` (35 line, 4 group, owner ka kram) aur `more` ("Aur reports"). Purane `groups` waise hi.
- 13 naye register report (`register.*`, `stock-ledger`), har ek ka Report check.
- Naye pate: `/create` (7 entry: suchi, form, options, Jaanch, Save), `/photos/...` (10 tak, website ki photo jagah), `/checking/...` (list, entry, open, faisla).
- Save `Idempotency-Key` ke saath: wahi key dobara = wahi ek entry. Nayi entry Checking me Unchecked; history me "App se".
- Phone ka sign-in ab pipeline ke andar se sirf in save address tak pahunchta hai; baaki website abhi bhi `403`.
- Naye panne: `07-CREATE.md`; `01-PIPELINE.md` §10-13; `05-APP-RULES.md` §8.

## 3.3.0 — Work Programme (Real Stock Status, Work Programme)

- Naya group **Work Programme** (`work-programme`), sirf padhna: `real-stock-status` (site par abhi kitna maal, keemat, kharida, aaya-gaya; ek site chunne par site transfer) aur
  `work-programme` (ek site ke har stage ki plan start / end, ab tak plan aur kaam %, gap, status). Kul 60 report / level.
- Haq website jaisa: Real Stock Status = WP Reports dekhne wale (`reports.wp_reports.view`), Work Programme = `operations.work_programme.view`.
  Site-limited person ko sirf apni sites (koi site na chune to bhi); doosri site chunne par 400.
- `company-insights.parties` aur `company-insights.site-parties` me naya chhupa filter `types_out` (multi): in party types ko report se bahar rakhta hai, total dikhayi gayi parties ka jod.
  App ko ise bhejne ki zarurat nahi (khaali = pehle jaisa).
- Baaki pate, filters, levels, global lists, sign-in: **koi badlaav nahi**.

## 3.2.0 — Subcontract (S9)

- Naya group **Subcontract** (`subcontract`), sirf padhna: `subcontract.report` (Subcontract Report: har subcontractor ka ledger aur subcontracts ki kimat / bill / katauti / retention / baaki),
  uska level `subcontract.contractor` (ek subcontractor: ledger, totals, Statement PDF, har subcontract ka card) aur `subcontract.cards` (Labour Register → Subcontract: ek site ke Works aur har subcontract ka card).
  Kul 58 report / level.
- Haq website jaisa: cards Labour Register dekhne walon ko; Subcontract Report aur rakam sirf Owner, Super Admin aur bill banane walon ko (catalog me naya `also` niyam: doosra haq bhi chahiye).
- Naya block `file` aur naya pata `GET /files/subcontract-statement/{party_id}` (Subcontractor Statement PDF, website ki apni file). Ledger dekhne ka haq ho tabhi block aata hai.
- Baaki pate, filters, levels, global lists, sign-in: **koi badlaav nahi**.

## 3.1.0 — Paise tak rakam, Yes / No, guide zip

- Har rakam paise tak: Books ke `bank-book`, `cash-day-book`, `dues-advance-book` waghaira, Checking dashboard aur PC reports ab rakam `money2` me bhejte hain (pehle kuch `money`, bina paise). App number ko sirf format karta hai, badalta nahi.
- Universal Report: `unit` me ab sirf `exact` (paise tak). Purane `auto` / `cr` / `lakh` maange jaayein to bhi rakam poori aati hai; "Lakh" / "Cr" jaisa chhota roop kahin nahi.
- Website: Settings → "Android app" par Unlink, Cancel aur Unlink all ab bade Yes / No box ke baad hi hote hain (sirf No ya X se band). App ke niyam me koi badlaav nahi.
- Website: Settings → "Android app" par **Download guide (.zip)** (sirf Owner) — yahi folder, upar `START-HERE.md` ke saath.
- Pate, filters, levels, global lists, sign-in: **koi badlaav nahi**.

## 3.0.0 — Phase 3

- Phone jodna: `POST /phone/link` (8-digit Link code → `device_key`), `POST /phone/open` (`device_key` + PIN → `token`, 8 ghante), `POST /phone/unlink`, `GET /alive`.
- Naya jawab `451` (body `{"detail": ""}`): company lock hai → app sirf Darshan. `401` ke naye kaaran: Unlink, PIN badla, user band, lock ke baad khuli company.
- Phone ka `token` sirf `/api/owner-app/v1/...` par chalta hai; website ke doosre pate par `403`.
- Galat PIN ke niyam server par: 5 galat → 15 minute (dugna hota hua), din me 20 galat → phone Unlink.
- Website: Settings → "Android app" (Approve, Link code, Linked phones, Unlink, Unlink all) aur Settings → "Security" (Lock code, Open code). Sirf Owner.
- `05-APP-RULES.md` ka section 3, 4, 5 poora; naye section 7 (phone par kya rehta hai) aur photos ke niyam. `README.md`: Phase 3 ke Golden rules aur App Agent ko dene ki checklist.
- Reports, filters, levels, global lists: **koi badlaav nahi** (2.0.0 jaise).
- Theek hua (aakhri jaanch me mila): Global history us panne par nahi khulti thi jis par website ne koi field pehle hi chhupa rakha ho (jaise CA link ka `token_hash`). Ab khulti hai; aisa field `[hidden]` dikhta hai.
- `GET /lists/{key}`: `limit` zyada se zyada 200 (`users` me 100) — ab guide me likha hai.

## 2.0.0 — Phase 2

- Saare report group bane: Company Insights (9), Universal Report (1 + `/universal/*` darwaza), Books (11), Individual ledgers (3), P2 (5), PC (5), Government money (3),
  Employee tracking (10), Global history (1), Checking dashboard (1). Kul 55 report / level.
- Naye pate: `/universal/options`, `/universal/estimate`, `/universal/books`, `/universal/books/{id}`, `.../outline`, `.../chapters/{key}`, `.../chapters/{key}/page`, `.../files/{pdf|xlsx}`.
- `GET /catalog`: har report me `door` (`reports` / `universal`).
- Global lists me jude: `pc-officers`, `bank-book-banks`, `loan-interest-loans`, `site-cost-sites` (website ki apni chhoti lists) — dekho `03-GLOBAL-LISTS.md`.
- Har report ka apna Report check. `04-MILAAN.md`: 4 test companies + Universal Report ka book-by-book milaan.
- Company Insights site-limited user ki suchi me nahi aata (website bhi use mana karti hai).

## 1.0.0 — Phase 1

- Pipeline `owner-app/v1`: `/version`, `/catalog`, `/lists`, `/lists/{key}`, `/reports/{id}`, `/check`, `/check/{id}`.
- Global lists: sites, party-types, parties, items, item-categories, budget-heads, bank-accounts, cash-wallets, users, modules.
- Reports: Current Status (3 levels), Total Party Dues (3 levels).
- Guide: README, 01-PIPELINE, 02-REPORTS (poori list), 03-GLOBAL-LISTS, 04-MILAAN, 05-APP-RULES, 06-FINDINGS, samples.
