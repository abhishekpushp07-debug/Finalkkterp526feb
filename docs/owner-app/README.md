# "धर्म" owner app — App Agent ka guide

Yeh folder (`docs/owner-app/`) us agent ke liye hai jo Android app **"धर्म"** banayega. Website (SitePe) asli jagah hai; app wahi reports, wahi filters, wahi number **padhta** hai, aur v4 se website ke apne save se **13 entry banata** hai (photo ke saath) aur **Checking** karta hai.

- Pipeline: `owner-app/v1` · Guide version: **4.2.1** (pipeline `GET /api/owner-app/v1/version` me yahi version batata hai)
- Website ke Settings → "Android app" par **Download guide (.zip)** se yahi folder ek zip me milta hai, upar `START-HERE.md` ke saath.
- Is guide me koi PIN, code, phone number ya asli company ka data nahi hai. Namoone sirf test company ke hain.

## Kaise kaam hoga

| Kaam | Kaun |
|---|---|
| Report pipeline, global lists, number ka milaan, error check | Website wala project (yeh repo) — App Agent se pehle |
| Yeh guide | Website wala project |
| Website me "Android app" aur "Security" settings; Lock / Open | Website wala project (Phase 3) — ban chuka |
| Android app "धर्म": Darshan parda, PIN, Home, report screens, filters | **App Agent**, isi guide ke hisaab se |

App Agent ke liye teen baatein sabse pehle:

1. **App koi hisaab nahi lagata.** Na jod, na ghatav, na percentage. Jo number pipeline deta hai wahi dikhata hai, usi `kind` ke dhang me.
2. **App sirf ek darwaze se baat karta hai:** `/api/owner-app/v1/...`. Website ka koi doosra address app se nahi bulaya jaata. Entry bhi isi darwaze se (website ka apna save andar se chalta hai).
3. **App ek hi drawing code se saari reports banata hai.** Har report ka jawab ek hi dhaanche me aata hai (blocks: headline, tiles, table, facts, note ...). Nayi report ke liye naya screen code nahi likhna.

## Is folder me kya hai

| File | Kya |
|---|---|
| `README.md` | Yeh panna: kaise kaam hoga, Golden rules, phase ka haal |
| `01-PIPELINE.md` | Pipeline ka har pata, jawab ka dhaancha, filters, levels, error |
| `02-REPORTS.md` | Poori report list, har report ke 10 point (apne-aap banti hai) |
| `03-GLOBAL-LISTS.md` | Global lists aur "Global list check" ki table (apne-aap banti hai) |
| `04-MILAAN.md` | Website ka number = pipeline ka number, test companies me saboot (apne-aap banti hai) |
| `05-APP-RULES.md` | App ke niyam: Darshan parda, photos, PIN, phone jodna / Unlink ke pate, Lock ke waqt kya dikhana, phone par kya rehta hai |
| `06-FINDINGS.md` | Findings, "Nahi bani" list, khud liye gaye faisle |
| `07-CREATE.md` | 13 Create form: har box, list, kab dikhe, website ka save address (apne-aap banti hai) |
| `08-CHANGES-4.1.md` | Guide 4.1: 4.0 ke upar sirf kya badla, naye namoone ke naam |
| `09-CHANGES-4.2.md` | Guide 4.2: 4.1 ke upar sirf kya badla (6 naye Create, Draft, Jaanch `mode`, Checking `can_decide`) |
| `11-CHANGES-4.2.1.md` | Guide 4.2.1: 4.2 ke upar sirf kya juda (13 ke 13 Jaanch namoone, `nothing_to_compare`, Owner ko Dohra bhaada ka ₹, Checking photo 30 minute) |
| `10-LOOK.md` | App ka roop: Light / Dark, frosted glass, rang, font, motion, tez, error par kya dikhe |
| `look/` | 10 namoone ki tasveerein (5 parde × Light / Dark) aur `design-4.2.json` (rang aur naap) |
| `CHANGELOG.md` | Version aur badlaav |
| `samples/` | Test company se asli namoone ke jawab (chhote kiye hue) |

`02`, `03`, `04`, `07` aur `samples/` haath se nahi likhe jaate. Website wale project me yeh command unhe pipeline ki apni report list se banati hai:

```
cd backend && python tools/owner_app_guide.py                      # 02, 03 aur 07
cd backend && python tools/owner_app_guide.py --live BASE TOKENS   # 04 aur samples bhi (test company ke sign-in se)
```

## Golden rules (owner ke shabd)

> Always work in small and perfect pockets. Work in a way such that editing or working in a packet will not effect or disturb another packsts. Do not rush. Give your best. Be very, very sensitive to what we have already built. We have done great work. We are at the last phase of our application platform, so be very, very sensitive. Remember, we are building the world's lightest, most efficient, more importantly, most powerful, ultra-capable platform for my needs, and that must be perfect.

In par chalne ke niyam (website wale project ke liye; App Agent bhi inhi par chale):

1. Ek samay par ek hi pocket. Agla tabhi shuru jab pichhla alag se jaanch kar pass ho.
2. Har pocket sirf apne hisse ko chhuta hai.
3. Phase 1 aur Phase 2 me website ki koi screen, koi number, koi haq, koi entry nahi badalti. Pipeline sirf padhta hai; kuch likhta ya delete nahi karta.
4. Agar pipeline ka number website ke number se alag nikle, woh pocket rukti hai aur farq "Findings" me likha jaata hai. Website ka number "theek" karne ki koshish nahi hoti.
5. Sign-in ko chhune wala kaam (phone jodna, lock) sabse aakhir me, akela, Phase 3 me.
6. Jo pocket surakshit tareeke se nahi ban paati, use pehle jaisa karke "Nahi bani" list me likha jaata hai.
7. Jaanch sirf test company me, Preview me. Live par tabhi jab owner deploy kare.
8. Phases ke beech rukna nahi; har phase ke ant me alag se testing.
9. Owner ko report sirf ek baar, sab ke ant me.
10. Sawaal nahi pooche jaate; jis pocket ka jawab sirf owner de sakta hai woh "Nahi bani" list me jaati hai.

## Phase ka haal

### Phase 1 ke baad — Golden rules dobara

Phase 1 me bana: pipeline ki neev (report list, global lists, Report check), **Current Status** aur **Total Party Dues**, aur is guide ka pehla roop.

- Chhoti, poori pockets: P1 report list → P2 global lists → P3 Current Status → P4 Total Party Dues → P5 Report check. Har ek alag jaancha gaya.
- Kisi doosri pocket ko nahi chheda: website ki koi screen, number, haq, sign-in ya entry nahi badli. Pipeline ek naya, alag darwaza hai jo website ke apne address ko andar se padhta hai.
- Jaldi nahi: har number ka milaan teen test companies me paisa-paisa (dekho `04-MILAAN.md`).
- Bani hui cheezon ka dhyaan: pipeline koi formula nahi rakhta; website ka formula hi akela sach hai.

### Phase 2 ke baad — Golden rules dobara

Phase 2 me bana: owner ki list ke baaki saare report group — Company Insights, Universal Report (paanchon books), Books, Individual ledgers, P2, PC, Government money,
Employee tracking, Global history, Checking dashboard (sirf dekhna). Ab pipeline me **55 report / level** hain aur koi "abhi baaki" nahi.

- Chhoti, poori pockets: R1 Insights → R2 Universal → R3 Books → R4 Ledgers → R5 P2 → R6 PC → R7 Government money → R8 Employee tracking → R9 Global history → R10 Checking → R11 Guide v2.
  Har pocket apni file me hai (`backend/owner_app/r_*.py`, `universal.py`); ek ko badalne se doosri nahi hilti.
- Kisi doosri pocket ko nahi chheda: Phase 2 me bhi website ki koi screen, number, haq, sign-in ya entry nahi badli. Pipeline ne ek bhi website address nahi badla; sirf padha.
- Jaldi nahi: **har** report ka apna Report check hai (koi report bina milaan ke nahi). Chaar test companies me 752 jaanch-lines, sab OK; 869 neeche ke level khole gaye, koi fail nahi (`04-MILAAN.md`).
  Universal Report ki paanchon books chapter-chapter, page-page website se milayi gayin; PDF aur Excel byte-byte wahi.
- Bani hui cheezon ka dhyaan: jahan website ki report me koi kami dikhi (jaise filter me poori list na hona), use "theek" nahi kiya gaya; `06-FINDINGS.md` me likha gaya.
- App Agent ke liye: Universal Report `/universal/...` darwaze se chalti hai (catalog me `door: "universal"`); baaki sab `/reports/{id}` se. Checking aur Global history sirf padhne ke liye hain.

### Phase 3 ke baad — Golden rules dobara

Phase 3 me bana: website par Settings → **"Android app"** (Approve, 8-digit Link code, Linked phones, Unlink, Unlink all) aur Settings → **"Security"** (6-digit Lock code, 10-digit Open code);
app ke chaar pate (`/phone/link`, `/phone/open`, `/phone/unlink`, `/alive`); galat PIN ke niyam; Emergency Lock (sab safed, app me sirf Darshan, mail band) aur Open (sab ka dobara sign-in).

- Chhoti, poori pockets: S1 Android app page → S2 judna aur PIN → S3 Unlink → S4 Security page → S5 Lock → S6 Open → S7 Guide v3. Naya kaam apni files me hai
  (`backend/emergency_lock.py`, `backend/owner_app/phone.py`, `backend/routers/owner_app_phone.py`; website par do naye panne). Purani files me sirf chhoti, ek-ek line ki jod.
- Kisi doosri pocket ko nahi chheda: **reports, filters, number, haq — kuch nahi badla** (pipeline ka version sirf sign-in ke naye pate ki wajah se 3.0.0 hua). Jab tak kisi company me dono code set nahi,
  uska sign-in bilkul pehle jaisa chalta hai. Sign-in parda waisa hi dikhta hai; PIN wala box bas lamba code bhi le leta hai.
- Jaldi nahi: har pocket ke baad purana sign-in aur Phase 1 + 2 ki poori jaanch dobara chali. Lock sirf test company par lagaya gaya aur har baar khola gaya; doosri company par asar nahi (jaancha gaya).
- Bani hui cheezon ka dhyaan: lock kuch delete ya badalta nahi (lock se pehle aur baad ke number paisa-paisa wahi); raat ka backup chalta rehta hai; code kahin padhne layak roop me nahi rakhe jaate.
- App Agent ke liye: `401` aur `451` par seedha Darshan, bina kisi shabd ke. Phone par sirf `device_key` rehti hai. Server phone ke andar kuch nahi mita sakta — mitana app ka kaam hai (`05-APP-RULES.md` section 7).

### v4 Phase 1 ke baad — Golden rules dobara

v4 me bana: Home ki **35 report** (4 group, owner ka kram; baaki "Aur reports"), **13 naye register** (Bills, Payments, Govt Receipts, Daily Kharch, Other Income,
Supplier Challan, Site Transfer, Salary, Labour, Fee, Kiraya, Trip, Stock Ledger), **Create** (7 entry), entry ki **photos** (10 tak) aur **Checking** (Check / Flag / Reject).

- Chhoti, poori pockets: Home → register (5 pocket) → Create ki neev (Jaanch, save key) → photos → Challan + Bill → Payment + Daily Kharch → P2 → Govt Receipt → Checking → Guide v4.
  Naya kaam apni files me (`backend/owner_app/create.py`, `forms_*.py`, `photos.py`, `checking.py`, `writes.py`, `r_registers*.py`, `home.py`, `business_commands/dry_run.py`).
- Kisi doosri pocket ko nahi chheda: har save **website ka apna save address** hai (wahi niyam, wahi haq, wahi number, wahi Checking); pipeline koi hisaab nahi lagata.
  Purani 60 report waisi hi. Jaanch website ka save chala kar poora wapas karta hai (number, wallet, stock — sab pehle jaisa; jaancha gaya).
- Jaldi nahi: har register ka Report check dono test companies me OK; har form ka Jaanch aur Save test company me; ek save key = ek entry; photo 10 par ruki; Checking ke niyam website jaise.
- Bani hui cheezon ka dhyaan: phone ka sign-in ab bhi website ke kisi doosre pate par `403`; edit / delete / cancel / Settings app se nahi; Unlink aur Lock pehle jaise turant.

### 4.2 ke baad (12 Dec 2026) — Golden rules dobara

4.2 me bana: **6 naye Create** (Site Transfer, Labour, Trip, Kiraya, Fee, Other Income — ab 13), **Draft** ka niyam (20, 7 din, save key 30 din+),
Owner ka **"Jaanch: sirf checks"** switch, Checking card par `can_decide`, entry me `read_only`, photo me `pdfs`, row-row Report check, aur app ka **Light / Dark roop** (10 tasveer).

- Chhoti, poori pockets: B (review ke points) → C (6 Create, har ek apni file `forms_transfer.py`, `forms_labour.py`, `forms_usage.py`, `forms_income.py`) → D (Draft) → E (yeh guide).
- Kisi doosri pocket ko nahi chheda: har naya save website ka apna save address; pipeline `owner-app/v1` hi, sirf naye field jode — 4.1 ka koi jawab nahi badla.
- Jaldi nahi: har naya form test company me Jaanch, Save, ek key = ek entry, Unchecked, "App se", photo — sab jaancha; Create-only aadmi ko sirf naam.
- Bani hui cheezon ka dhyaan: Fee par website ka Bill wala haq bhi maana gaya (bypass nahi); website ke niyam, shabd aur number hi akela sach.

## App Agent ko dene se pehle (checklist)

Owner / website wala project:

- [ ] Website Live par deploy ho chuki hai (pipeline aur phone ke pate Live par hain). `GET <Live address>/api/owner-app/v1/version` bina token ke `401` deta hai = pata zinda hai.
- [ ] "Save to GitHub" ho chuka hai: `docs/owner-app/` GitHub par hai, guide version **4.2.1** (ya Settings → Android app se guide ki zip di gayi).
- [ ] App Agent ko diya gaya: (1) GitHub ka yeh folder, (2) Live website ka address (app ka ek hi server pata; guide me jaan-boojh kar nahi likha), (3) agar owner apni photos dena chahe to woh photos.
- [ ] App Agent ko **nahi** diya jaata: koi PIN, Link code, Lock / Open code, phone number, ya kisi user ka sign-in. App Agent test ke liye test company ka sign-in owner se alag se leta hai.

App Agent (banate waqt, isi kram me):

- [ ] `README.md` → `05-APP-RULES.md` → `01-PIPELINE.md` → `02-REPORTS.md` → `03-GLOBAL-LISTS.md` padha.
- [ ] Darshan parda aur 20 photos (bina internet ke chalta hai).
- [ ] Keypad: 8 ank → `/phone/link`; 4 ank → `/phone/open`. Kuch dikhta nahi.
- [ ] Ek hi drawing code: `samples/` ke har namoone ko bina naye screen code ke bana pata hai.
- [ ] `/catalog` se Home; `/lists/{key}` se filters; `open` se neeche ke level; `page` se agla panna.
- [ ] Universal Report ka `/universal/...` darwaza (book banana, chapters, PDF / Excel share).
- [ ] Har `401` → Darshan; `403 Unlinked` → `device_key` mitao; `451` → Darshan, memory saaf; har minute `/alive`.
- [ ] Phone par kuch nahi bachta (section 7 ki table); "recent apps" me sirf Darshan.
- [ ] App me koi hisaab, koi apna label nahi. Likhne wale button sirf Create (13), photo aur Checking; koi edit / delete / cancel / Settings nahi.
- [ ] Create: ek form code (`fields`), Jaanch → Save, save key dobara bhejne par wahi entry; photos chhoti karke, 10 tak.
- [ ] Checking: `open` → 30 second → Check (confirm) / Flag / Reject (reason); button sirf `can_decide: true` par; `read_only` entry me koi button nahi.
- [ ] Draft: band store, 20 tak, 7 din; Save / Unlink / Lock par mitao; Darshan aur bina PIN ke nahi dikhta; kholne par Jaanch dobara, wahi save key.
- [ ] Roop: `10-LOOK.md` (Light / Dark, Settings switch, blur sirf Android 12+ ki teen jagah, ~1 second Home, 100 line ka panna, APK 40 MB se chhota).
- [ ] Har report ke neeche "Report check" (`/check/{id}`); test company me har report "OK".
