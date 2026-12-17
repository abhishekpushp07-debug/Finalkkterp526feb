# 17 — 5.4.0 me kya badla (5.3.0 se)

App Agent ki website-list (W-27 … W-32) ke reports wale kaam. Koi number, koi purani entry, koi haq nahi badla: sab website ke jawab se, company-wise.

## 1. Check everything aur Excel / PDF background me (W-30)

| Raasta (`/api/owner-app/v1`) | Kya |
|---|---|
| `POST /jobs/check` | Check everything shuru: pehli 50 + Naye 25 + unke दिखाओ roop (sirf jo is vyakti ke haq me hain) |
| `POST /jobs/files/{report}/{excel\|pdf}?<filters>` | Ek report ki Excel / PDF shuru, wahi filters jo screen par |
| `GET /jobs/{id}` | Haal: `status` = `queued` / `running` / `done` / `failed`, `done` / `total`, `error`; check ka poora jawab `result` me (purane `GET /check` jaisa) |
| `GET /jobs/{id}/file` | Bani hui file. `done` se pehle `409` |

- Shuru karte hi jawab aata hai; phone har 3 second par `GET /jobs/{id}` puchhe aur beech me baaki kaam kar sake. Namoona: `samples/jobs.check.json`.
- Ek vyakti ka har kind (check / excel / pdf) ka ek hi kaam: naya shuru karne par purana hat jaata hai (us id par `404` = dobara shuru karo).
- Server par ek saath 2 kaam, baaki `queued`. 3 minute tak koi khabar nahi = `failed` ("Server beech me ruk gaya"). Company par doosra kaam chal raha ho (`423`) to `failed` + saaf line.
- Kaam sirf isi vyakti ka: doosra vyakti (ya doosri company) us id ko nahi dekh sakta (`404`). Company ki kitaabon me kuch nahi likha jaata.
- Purana seedha `GET /check` waisa hi (pehli 50 + roop).

## 2. Excel / PDF sab par (W-28)

- Naye 25 aur har दिखाओ roop ke catalog me ab `files: ["excel", "pdf"]`. Haq website ka "Reports export" (Owner / Super Admin hamesha).
- File me har table ki har line (saare panne, 10,000 line tak), tiles aur footer — sirf screen ki pehli lines nahi. Har report ke apne filters (site, tareekh, type…).
- Chhoti report seedha `GET /reports/{id}/files/{fmt}`; badi (jaise Document aging) ke liye background raasta.

## 3. Pehle chuno (W-27): `either`

- Report par `either` = in filters me se **ek chune bina** report nahi khulti. Party Transactions: `["party_types", "parties"]`.
- App: pehle filter box kholo ("Party type ya Party chuniye"), tab report mangao. Bina chune mangoge to saaf `400` line.

## 4. Khaali catalog (W-29): `empty`

- Jis vyakti ke website role me ek bhi report dekhne ka haq nahi (jaise sirf challan wala Site Supervisor), use phone par bhi 0 report — bilkul website ke Reports menu jaisa.
- Tab catalog me `empty: {"text", "fix"}` aata hai: screen par yahi do line dikhao (khaali screen nahi). Namoona: `samples/catalog.empty.json`.
- Haq Owner website par Roles me deta hai; haq milte hi reports apne aap aa jati hain. App khud koi haq nahi badhata.

## 5. Company Insights ke card ab apni report se milte hain (W-32)

| Card | Report me kahan milta hai |
|---|---|
| Active Loans | Loan report ka naya tile **Total Principal** (website modal me bhi) |
| Total Supplier Bills (excl. Transfer) | Supplier report me naya hissa **Bill Value ka hissa**: Bills + Bina-bill challan = card. Opening due sirf report me (card me nahi) |
| Cumulative real kharcha + aaj ka party due | Site-wise list me nayi line **Company level** (bina site ka kharcha / sites ke beech transfer ka farak), taaki jod card ke barabar ho |

Card ke number nahi badle; sirf report me batana ki woh number kahan se bana.

## 6. Account (Play Store): sign out, account band, company ka naam

| Raasta (`/api/owner-app/v1`) | Kya |
|---|---|
| `GET /version` | ab `company: {name, code, closes_at}` bhi (screen ke upar company ka naam; `closes_at` ho to "Company <din> ko band hogi") |
| `POST /sign-out` | Is vyakti ke **saare** session band: website, doosre computer, har phone. Phone ka jod bana rehta hai; PIN se dobara khulega |
| `GET /account/close` | `ask` (khuli maang ya `null`), `owner`, `close_days` (30), `company` |
| `POST /account/close` `{"pin", "reason", "company_code"}` | Staff: account band karne ki maang (Owner ki manzoori ke baad band). Owner: **30 din baad poori company band** — Owner ko `company_code` (apni company ka code) bhi likhna hota hai |
| `POST /account/close/cancel` | Apni khuli maang wapas (Owner: company band hona ruk jata hai) |
| `GET /account/close/requests` | Sirf Owner: staff ki khuli maang |
| `POST /account/close/requests/{id}/approve` ya `/decline` `{"pin"}` | Sirf Owner, apne PIN se. Approve = us vyakti ka account abhi band: sign in nahi, har session aur juda phone band, PIN mit jata hai |

- Website par wahi: Settings → Account (`/settings/account`); sab ek hi jagah likha jaata hai, isliye app aur website hamesha ek jaise. Website ka "Logout" bhi ab saare session band karta hai.
- Galat PIN = `403` (website / app ko sign out nahi karta). Ek vyakti ki ek hi khuli maang (dobara bhejo = wahi maang).
- Band account ka sign in: `403` "Aapka account band ho chuka hai". Company ka din aa gaya: har raste par `403` "Yeh company … ko band ho chuki hai".
- Kuch mitaya nahi jaata: entries, hisaab, history company ke records me rehte hain. Play Store ke liye bina sign-in wala page: `/delete-account`. Namoona: `samples/account.close.json`.

## 7. Chhote sudhaar (review ke baad)

- Wallet ledger: **Rejected** line (`_note` "Rejected: ₹… cash wapas (ginti me nahi)") par ab `credit` / `debit` khaali — website jaisa, woh rakam ginti me nahi.
- Excel / PDF me ab report ke note (jaise Tax Summary ka "Needs review …"), facts aur Subcontract ke har card ki tables bhi.
- `GET /alive` (website `/api/auth/alive` bhi) ab sign out / naya PIN / band account par `401` deta hai: doosre khule screen minute bhar me sign in par aa jate hain.
- Band (closed) account ko Users screen se dobara approve / badla nahi ja sakta (`409`).

## 8. 5.4.1 (17 Dec 2026, review ke baad)

- `GET /jobs/latest/{check|excel|pdf}` = is vyakti ka aakhri kaam us kind ka (app band karke kholne par wahi kaam dobara milta hai). `404` = koi nahi.
- Wahi kaam chal raha ho (check; ya wahi report + wahi filters) to `POST /jobs/...` **wahi job** lauta deta hai (naya nahi). Khatam / ruka hua ho to naya.
- Queue me khada kaam ab 3 minute baad "ruk gaya" nahi kehlata; ek company ka ek kaam ek waqt (doosri company ki baari nahi rukti). `done` sirf badhta hai.
- Rakha hua jawab / file aaj ke haq se: haq hat gaya to us report ki line nahi dikhti, file `403`.
- Check ki report line par `pick_closed: true` = chunne ki list is vyakti ke haq me nahi (`nothing_to_pick` ke saath); bina iske `nothing_to_pick` = list khaali.
- `GET /reports/{id}` ke `report` me ab `either` aur `files` bhi (Party Transactions jaisi report catalog me na ho tab bhi pata chale).
- Owner ka company band: `POST /account/close` me **`company_code`** bhi bhejo (galat = `400`). Maang wapas lena dobara = wahi jawab (`200`, `ask: null`).
- Band company (din aa gaya): phone open / link aur CA link bhi `403`.
- Naye 25 ke worked answers: `samples/naye/<report>.json` (har report ka bina-filter jawab, test company; har table ki pehli 3 lines). Banane ka tool: `backend/tools/naye_samples.py`.

## 9. 5.4.2 badlav (Phase 1: files, Hindi PDF, sample answers, account band suraksha)

- Version: `/version` aur guide **5.4.1 hi** (contract wahi); yeh badlav note "5.4.2" naam se.

- `GET /jobs/{id}/file`: file banne ke baad is vyakti ka koi haq hata, role badla, kisi site ya wallet (ya uske balance) ka haq gaya to **`403`** + wajah ("… Nayi file banaiye"). Haq badhne par file milti rahti hai. Owner / Super Admin ko hamesha. App: wajah dikhao, "Nayi file banao" button.
- PDF (seedha aur background): Hindi (Devanagari) naam / narration ab jude hue sahi akshar me (मात्रा, आधा अक्षर, श्री), card ke facts aur tile values me bhi. English lines bilkul pehle jaisi; rows / totals wahi.
- Loan interest (cursor se pages) ki Excel / PDF: tiles aur footer ab saare loans ka jod (pehle sirf pehle 25 ka).
- Guide book me naya front page **Sample answers**: Naye 25 ka ek-ek asli jawab. `samples/naye/<report>.json` ab pages wali table ko `limit=3` se maangta hai, isliye `page.total` / `page.more` asli; doosri table kati ho to `_sample` batata hai kitni lines thi. Har report ke **saare tiles** (pehle 8 par kat jaate the) aur har table ka **poora Total** column ke naam se; cursor wali report (Loan interest) me tiles / Total us page ke.
- Account band: staff ki maang ka ek hi faisla — Owner ne manzoori shuru kar di to staff ka "wapas lo" `409` ("Owner aapki maang manzoor kar chuke hain"); staff ne pehle wapas li to Owner ka approve / decline `404`. Beech me ruki manzoori Owner ki agli list par poori hoti hai (phone link aur PIN bhi band).
- Owner ka company band: wapas lene ke baad koi purana kaam band ka din wapas nahi la sakta; band ka din lock row tak na pahuncha ho to company ke agle sign-in / phone open par pahunch jaata hai.
- Band account ko Users screen ka koi saath-saath chala kaam dobara chalu nahi kar sakta (`409`).
