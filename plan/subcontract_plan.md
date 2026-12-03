# Subcontract: plan (2026-12-02), sirf PLAN, abhi koi code nahi

Owner ki baat: "Labour Register me ek bada tab **Subcontract**. Project/site chuno aur theka design karo. Design dheere-dheere badhta rahe. Kaam ka naam Masters me us site ke against bane. Har kaam ko kaise karna hai, mix karke. Har option ho, kuch na chhoote. Jo bana hai use todna nahi."

Owner ke jawab (2026-12-02):
- Kaamon ki list **Work Programme ke stages** aur **Data Masters ka naya "Site ke Kaam" tab**, dono jagah. Ek doosre me import ho sake.
- **Ek kaam par kai contractor** ho sakte hain.
- Fixed rakam ka bill **milestone % se bhi aur jab chahe kist se bhi**.
- Deals ka faisla mujh par chhoda (abhi testing phase hai).
- Katauti: **Retention, Material, Penalty**. Sab optional, kuch bhi compulsory nahi.
- **Advance ka alag system nahi hai.** Ledger chalta hai: bill ek taraf, paisa ek taraf. Jo zyada diya woh ledger me khud dikhta hai. Isliye bill me "advance katauti" nahi banegi.

---

## 1. Rahman ka example, system me kaise

Site: **"22 manzil tower"**. Contractor: **Rahman**.

| Rahman ne kya bola | Site ke Kaam | Rahman ka theka (us kaam par) | Rozana entry | Paisa kaise banega |
|---|---|---|---|---|
| "Foundation ka fix cost lunga" | Foundation | **Fixed ₹5,00,000**, milestones: Khudai 20%, PCC 30%, Raft 50% | haazri / kaam sirf record (₹0) | Milestone ya kist ka bill, kul ₹5 lakh tak |
| "1st manzil square foot par" | 1st Floor (plan 4,500 sq ft) | **Kaam rate**: Chinai ₹18 / sq ft | kaam line: 300 sq ft | 300 × 18 = ₹5,400 |
| "2nd manzil dihaadi par" | 2nd Floor | **Haazri rate**: Mistri ₹900 / din, Labour ₹600 / din | haazri: 2 mistri, 6 labour | 2×900 + 6×600 = ₹5,400 |
| "Kabhi sq ft bhi, labour bhi" | 3rd Floor | **Kaam rate** Plaster ₹12 / sq ft + **Haazri rate** Labour ₹600 | dono line | dono ka jod |
| "4th: sq ft + fixed + labour/mistri" | 4th Floor | **Fixed ₹1,00,000** + **Kaam** ₹15 / sq ft + **Haazri** Mistri ₹900, Labour ₹600 | dono line | entry se sq ft + haazri; Fixed alag kist / milestone se |
| Usi 4th floor par doosra contractor (shuttering) | 4th Floor | **Kaam rate** Shuttering ₹22 / sq ft (Salim ka apna theka) | Salim ki apni entry | Salim ka apna bill |

**Theka** = ek kaam par ek contractor ki shart. Har theka me 3 cheezein ho sakti hain, koi bhi mix, sab optional:
1. **Fixed rakam**: milestones (naam + %) ke saath ya bina. Bill milestone ya kist se banta hai.
2. **Kaam ke rate** (service × unit × rate): sq ft, cu m, rft, nos, jo bhi unit Masters me hai.
3. **Haazri ke rate** (service × ₹ / din; aadha din aur overtime wahi niyam jo aaj hain).

Jis theke me Haazri rate nahi likha, uski haazri **sirf record** rahegi (₹0). Jisme Kaam rate nahi likha, uska kaam bhi sirf record. Sq ft wale theke me bhi munshi haazri bhar sakta hai. Woh ginti me dikhti hai par paisa nahi banati.

---

## 2. Bade hisse

### A. Site ke Kaam (Data Masters → naya tab "Site Works")
- Site chuno → kaamon ki list (kram se): Foundation, Plinth, 1st Floor... Kabhi bhi naya kaam jodo. Pehle din poori list zaroori nahi.
- Har kaam par: naam, kram, **plan ki matra + unit** (optional, jaise 4,500 sq ft; isse "kitna % hua" dikhega), note, Chalu / Band.
- Edit, soft Delete, row aur tab ki History: baaki masters jaisa. Jis kaam par theka ya entry hai woh delete nahi hoga (pehle wala "still in use" box dikhega).
- **Work Programme se import**: us site ke stages (system wala "Unstaged" chhod kar) ek click me kaam ban jaate hain.
- **Work Programme me import**: jo kaam abhi stage nahi bane, unke stages Work Programme ke apne niyam se bante hain.
- Dono taraf **link** rehta hai, isliye dobara import karne par duplicate nahi banta. Naam badalna apne-aap doosri taraf nahi jaata; wahan ek "naam alag hai" ka nishaan dikhega taaki galti se kuch na badle.

### B. Subcontract tab (Labour Register → "Subcontract")
- Site chuno → kaamon ki list → har kaam ke neeche uske theke (contractor-wise).
- **"Theka jodo"**: contractor chuno (wahi contractor jo register me aate hain, unki services ke saath), phir Fixed / Kaam rate / Haazri rate me se jo chahiye bharo.
- Har theke par dikhega: theke ki kimat (Fixed + plan matra × rate), ab tak kaam (matra, %), haazri (man-din), entries ki rakam, bill bana, baaki, retention roka, katauti.
- **Design badhta rahe**: kabhi bhi naya kaam, naya theka, ya kisi theke me nayi cheez (jaise baad me haazri rate) jodo.
- **Rate badalna**: naya rate **ek tareekh se** lagta hai. Pehle ki entries purane rate par rehti hain. Owner chahe to us tareekh ke baad ki **bina bill wali** entries naye rate par dobara gin sakta hai (pehle saaf dikhega kya badlega).
- Jo cheez kisi entry ya bill me use ho chuki, woh delete nahi hogi. Use **"Band"** kiya jaata hai. Har badlaav wajah ke saath theke ki History me jaata hai.
- Contractor chunte hi uske **saare kaam ek jagah** bhi dikhenge (us site par aur baaki sites par).

### C. Rozana entry (aaj ka entry form, usi me)
- Site + contractor chunte hi, agar us contractor ka us site par theka hai, to **"Kaam"** chunna hoga (Foundation, 4th Floor...). Saath me **"Theke ke bahar"** ka option bhi rahega jo aaj jaisa chalega (rate list ka rate).
- Kaam chunte hi us theke ke rate lines me apne-aap bhar jaate hain. Rakam theke ke hisaab se banti hai: sirf kaam, sirf haazri, ya **dono**.
- **Fixed-only theka**: entry ₹0 (record), Checking me jaati hai, "Bill baaki" me nahi ginti (aaj ke Fixed hisse jaisa).
- **Naap (measurement)**: sq ft roz bhi bhar sakte hain, ya kaam poora hone par ek "sirf kaam" wali entry. Dono chalega.
- **Chetavni** (rokna nahi): naapi matra plan se zyada ho jaaye, ya entry theke ki shuruaat se pehle ki ho.
- Checking, edit (wapas unchecked), cancel ki wajah, bill ke baad lock: sab **aaj jaisa**.

### D. Subcontract bill (RA bill)
- Site + contractor chuno → har kaam ki line:
  - bina bill wali entries (kaam + haazri), tick karke,
  - Fixed: **milestone chuno** (jaise "PCC 30%" = ₹1,50,000) **ya kist ki rakam** likho. Kul Fixed se zyada kabhi nahi.
- **Katauti (sab optional)**:
  - **Material**: company ka diya cement / steel (rakam ya matra × rate, note ke saath).
  - **Penalty**: rakam + wajah zaroori.
  - Dono bill me aaj ke **"discount"** ki jagah jaate hain (bill ka sabse purana aur jaancha hua raasta). Bill ki rakam, GST, ledger, reports sab usi se sahi chalte hain. Katauti ka breakdown bill par naam se dikhta hai.
- **Retention**: % ya rakam. **Ledger me katauti nahi**, kyunki bill poora hi banta hai. Bill aur contractor ke dues me "**Retention roka: ₹X**" alag dikhta hai, taaki galti se pay na ho. Kaam poora hone par **"Retention chhodo"** (wajah ke saath). Iske baad woh normal dena ban jaata hai. Ledger ka niyam (bill ek taraf, paisa ek taraf) bilkul nahi badalta.
- Advance katauti **nahi**. Jo pehle diya, ledger me pehle se dikhta hai (owner ka niyam).
- Bill ek **aam bill** hi rehta hai: Checking, GST, Individual TDS, Audit switch, payment, ledger sab aaj jaise. Lines aur rakam bill form se nahi badalti (aaj ke register bill jaisa lock).

### E. Reports
- **Kaam-wise**: har kaam par sab theke, kimat, kaam %, haazri, rakam, bill bana, baaki, retention, katauti.
- **Contractor statement**: ek contractor ke saare kaam (sab sites), aur ledger ka bacha hua (sirf dikhana, ledger wahi).
- **Fixed ki tulna**: haazri ke hisaab se ₹X, kaam ke hisaab se ₹Y, Fixed ₹Z (sirf jaankari, aaj jaisa).
- Excel + PDF. Aaj ke Contractor report me har contractor ke neeche kaam-wise lines (aaj ke "Hisse" jaisa).

### F. Kaun kya kare (koi naya role nahi)
- Theka banana / badalna: **Owner aur Super Admin** (aaj ke Deals jaisa).
- Munshi / entry wala: kaam ke naam aur haazri / kaam ke rate (entry ke liye zaroori). **Fixed rakam, milestones, katauti aur retention nahi dikhenge.**
- Subcontract bill: jo aaj "Register se bill" bana sakta hai.
- Site ke Kaam master: Masters ke baaki tabon jaisi permission (`masters.site_work.*`).

### G. Deals ka faisla (owner ne mujh par chhoda)
- Subcontract banne aur poora jaanchne tak **Deals bilkul nahi chhuega**.
- Ek entry ya to Deal ke hisse me hogi ya Subcontract ke kaam me, **dono me kabhi nahi**.
- Aakhri pocket me: **naya Deal banana band**, Deals tab "Purane deals" (sirf dekhna, unki entries aur kist pehle jaisi). Subcontract Deals ka bada roop hai, isliye do raaste rakhna galti ki jagah banata.

---

## 3. Data (technical, chhota)
- `site_works`: company, site, name, seq, planned_qty, unit, note, status, wp_stage_id (link), history.
- `subcontracts` (theka): company, site, work_id, party_id, fixed {amount, milestones[{id, name, percent, billed_bill_id}]}, work_rates[{item_id, unit, rate, from_date}], attendance_rates[{item_id, rate, from_date}], status, history.
- `labour_register` entries: naye fields sirf theke wali entries par: `work_id`, `subcontract_id`, `charge_on: "both"` (purani entries jaisi hain waisi).
- `bills`: `source: "subcontract"`, refs (entries, milestone, kist), `katauti[]` → `discount_amount`, `retention {amount, released_at, reason}`.
- Koi purana collection, field ya number nahi badlega. Sab naya, alag.

## 4. Pockets (kram se; har pocket akele jaanchi jaayegi)
| # | Pocket | Kya bachana hai |
|---|---|---|
| S0 | Before / After sheet + har us jagah ki list jo bill ka total ya register entry padhti hai (koi code nahi) | sab |
| S1 | Site ke Kaam master (Masters tab): add / edit / delete / history / in-use | baaki masters |
| S2 | Work Programme ↔ Site ke Kaam import (dono taraf, link, koi duplicate nahi) | Work Programme |
| S3 | Subcontract tab: kaam → theke, Fixed + milestones, Kaam rate, Haazri rate, rate tareekh se, Band, History, permissions | Deals, register |
| S4 | Entry form me "Kaam" + theke ke rate + dono taraf ki rakam; Checking me kaam dikhe | aaj ki entries, Deals |
| S5 | Subcontract bill: entries + milestone / kist + Material / Penalty katauti | aaj ka register bill, kist, ledger, GST, Audit |
| S6 | Retention roka / chhodo: bill, dues, payment screens par dikhna | ledger, dues |
| S7 | Reports: kaam-wise, contractor statement, Excel / PDF, Contractor report me kaam lines | aaj ke reports |
| S8 | Deals: naya band, purane sirf dekhna | Deals ki entries / kist |
| S9 | Owner app guide / reports me jodna (sirf padhna) | Android guide 3.1.0 |

Har pocket ke baad testing agent. Pocket tabhi aage jaayegi jab pichli pass ho.

## 5. Faisle jo maine liye (owner badal sakta hai)
1. Ek kaam par kai contractor, aur ek contractor kai kaam (kai sites) par.
2. Haazri / kaam ka rate theke me na ho to woh line sirf record (₹0) rahegi.
3. Rate badlav tareekh se. Purani entries apne rate par. Dobara ginna sirf owner ke button se aur sirf bina bill wali entries ka.
4. Material / Penalty katauti bill ke "discount" ki jagah (GST se pehle). Retention ledger se bahar, sirf "roka" ka nishaan.
5. Theke wale contractor ki entry me "Kaam" chunna zaroori, saath me "Theke ke bahar" ka option.
6. Deals: Subcontract poora pass hone ke baad naya Deal band, purane sirf dekhna.

## 6. Owner ke pakke faisle (2026-12-02): "sab possible, sab optional, kuch compulsory nahi"
- **Katauti aur GST**: har katauti line par chuno: **GST se pehle** (taxable rakam ghatti hai) ya **GST ke baad** (GST poori rakam par, katauti baad me). Default: GST se pehle. Dono me bill ka total aaj ke discount wale raaste se hi banta hai (GST ka base = subtotal - "GST se pehle" wali katauti).
- **Retention chhootna**: teeno tareeke possible:
  - owner ka button, kabhi bhi,
  - poora ya thoda-thoda,
  - optional "chhootne ki tareekh": us din ke baad woh apne-aap "chhootne layak" dikhta hai.
  Bill me pehle se **retention ka system hai** (`retention_amount` + "Retention release" events, jo cash nahi hai). S6 usi ko use karega, naya nahi banayega.
- **Plan se zyada naap**: har kaam / theke par chuno: **Chetavni** (default), **Rokna**, ya **Kuch nahi**.
- Theke ki har cheez optional hai: Fixed, milestones, kaam rate, haazri rate, plan matra, katauti, retention.

## 7. S0 ki jaanch se mili baatein
- Bills me retention pehle se hai (`bill_retention_events`, `routers/bill_settlements.py`, transactions `retention_amount`). Isliye Subcontract bill isi ko use karega.
- Backup har collection apne-aap copy karta hai. Naye collections (`site_works`, `subcontracts`) ko sirf sahi module label dena hai. Company reset bhi sab collections apne-aap leta hai.
- Bill total (`grand_total`) 300+ jagah padha jaata hai. Isliye bill ka formula **nahi badlega**: katauti = discount, retention = `retention_amount`.

## 8. Haal (2026-12-03)
- S0, S1, S2, S3: **ban gaye, preview me jaanche gaye** (iteration 349, 350, 351). Live nahi.
- Data jaisa bana: `subcontracts.lines[]` (kind work / attendance, item_id, unit, versions[{rate, from_date, reason, from_start?}], status), `fixed {amount, milestones[{id, name, percent}]}`, `over_plan` (khali = kaam ka niyam), `live_key` (ek contractor ka ek kaam par ek hi chalu theka).
- S4 se pehle faisla: (a) jo pehla rate apni tareekh ke bina bana woh theke ki shuruaat ke saath chalta hai; shuruaat badalne par entries ho to kya kare. (b) usi tareekh ka rate dobara likhne par woh "shuruaat ke saath chalna" chhod deta hai.
- 2026-12-03: **Theka sheet PDF, S4 (entry me Kaam + theke ke rate), Kaam Progress ("Ab tak")** ban gaye, preview me jaanche (iteration 352, 353).
  - Entry data: `work_id`, `work_name`, `subcontract_id`, `charge_on: "both"`, lines `sc_line_id` (+ `sc_rate_later` jab rate baad me shuru), `sc_record` (rakam 0).
  - Plan check aur "Ab tak": har service + unit ki matra (bina rate wali record lines bhi), sirf chalu entries.
  - Abhi baaki: S9 Owner app; Contractor Statement PDF (owner ne maanga, S8 ke baad).
- 2026-12-03 S8 Deals freeze (owner: option B, "abhi testing mode hai, freeze kar do"):
  - `labour_deals.py` FROZEN = True: naya deal, hissa jodna, hissa badalna, Band / Chalu -> 409 "Deals ab band hain..."; `labour_kist.py` kist bill -> 409; `part_for_entry`: nayi entry ya doosre hisse me le jaana -> 409, jo entry pehle se hisse me hai woh usi me sudhar sakti hai (ya 'Bina deal' ho sakti hai). `GET /deals` -> frozen: true, can_manage: false.
  - Frontend: tab "Purane Deals" + amber note; Naya deal / Hissa jodo / Badlo / Band / Kist ka bill buttons hate; upar ka "Fixed deal ki kist" button hata; entry form me nayi entry ke liye Hissa nahi dikhta, purani deal entry ka apna hissa dikhta hai. Subtitle ab Subcontract batata hai.
  - Kuch delete / migrate nahi hua: deals, entries, kist bills, ledger, reports wahi. P2 Deals (alag module) nahi chhua.
  - Tests: `backend/tests/test_labour_deals_frozen_s8.py` (4). `test_labour_deals_iter333.py` skip (woh naye deals banata tha).
- 2026-12-03 S7 Subcontract Report (owner choices: paid sirf contractor ka; har contractor ka segment aur uske theke cards me; dono jagah khule - Subcontract tab "Report" + Reports > Progress > Resources & Contractors "SC7"; global filters; Excel + PDF; jo theke ki rakam dekh sakte hain):
  - `backend/subcontract_report.py`, `GET /api/labour-register/subcontracts/report` (site_ids, party_ids, work_ids, status, date_from, date_to). Read only. Bill / katauti / GST / kaam / haazri chuni tareekhon ke beech; retention roka, baaki, bina-bill entries, ledger 'Tak' par. Ledger = supplier report (Ledgers / Dues jaise hi numbers). Kai theke wala bill kaam + Fixed ke hisse se baanta, paisa-paisa milta hai.
  - Page `/labour-register/subcontract-report` (`pages/SubcontractReportPage.js`, `components/labour/subcontract/report/*`): filters (Shuru se / Aaj / hafta / mahina / saal / From-To, sites, contractors, kaam, Chalu / Band), dhoondho, sirf retention / bina-bill, kram; tiles; contractor segments; theka cards; Excel + PDF.
  - Tests: `backend/tests/test_subcontract_s7_report.py` (5). Shared-bill test ek TEST bill har run banata hai (S5 + S4 fixture).
- 2026-12-02/03 S5 + S6 + Rate dobara lagao (owner choices: bill sirf Edit, Delete nahi; retention % ka aadhaar har bill par chuno; GST optional; milestone poora ya thoda-thoda; rate dobara lagana sirf Owner / Super Admin):
  - S5 `backend/subcontract_billing.py` + `routers/subcontract_bills.py` (`/api/labour-register/subcontract-bills` billable / preview / create / edit). Ek contractor + ek site: uske thekon ki bina-bill entries, Fixed milestone (poora/thoda) ya kist, katauti Material / Penalty / Other (GST se pehle ya baad, rakam ya matra x rate), GST optional. Normal bill hai (ledger, payment, Checking); generic Bill Edit / Linked adjustment band; badlaav sirf "Bill badlo" se wajah ke saath, bill dobara Checking me. Delete nahi. Fixed ka bill bana ho to theke ka Fixed/milestone ghata ya hata nahi sakte.
  - S6 retention: % (GST se pehle ki rakam ya poora bill) aur/ya Rs, chhootne ki tareekh optional. Theka card, Bill page, Checking aur Payment form par "Retention roka" dikhta hai; "Retention chhodo" purane retention release ko use karta hai (cash nahi, bill checked hona chahiye, release Checking me jata hai).
  - Rate dobara lagao: theka card par preview (har entry ki purani / nayi rate aur rakam), tick karke wajah ke saath lagao; sirf bina-bill live entries, har badli entry dobara Checking me.
  - Tests: `backend/tests/test_subcontract_s5_s6.py` (7). Probe ne iter352 fixture theka par ek TEST rate (20, 2026-12-01) aur 2 entries chhodi thi; rate version hata di, entries cancel, probe bill BILL00237 se entry hata di (bill rehta hai, bills delete nahi hote).

- 2026-12-03 Naam ek jaise (owner: "kr do"): screen / message / PDF me **Work** = site ka kaam (Data Masters > Site Works), **Subcontract** = ek Work par ek Subcontractor ki shart (pehle "theka"), **Subcontractor** (Subcontract pocket me; Labour Register ki general entry me "Contractor" hi), **Old Deals** (pehle "Purane Deals"). "Kaam rate", "kaam matra", "Haazri aur kaam" wahi (yeh naap ka kaam hai). Sirf likhe hue naam badle: data, API keys, field names, data-testid, bills, ledger kuch nahi badla. PDF: SUBCONTRACT SHEET / SUBCONTRACT FROM / SUBCONTRACTOR / QUANTITY RATES, file "Subcontract <naam> <work>.pdf".

- 2026-12-03 teen pockets (owner choices: same naam par dobara jode; todna sirf Owner / Super Admin; app me website jaisa haq; PDF app me bhi):
  - **Subcontractor Statement PDF**: `backend/subcontract_statement.py`, `GET /api/labour-register/subcontracts/statement/{party_id}` (site_ids, date_from, date_to = report ke filters). Total paid (cash), bills, retention roka, closing; har chalu / kaam wala subcontract (idle band wale ginti me); subcontract bills; poora ledger running balance ke saath (verified /ledgers statement ke rows). Nahi chhapta: Checking, remarks, Fixed ka plan (plan matra / % / kimat / baaki). Haq: Owner / Super Admin ya (Ledger view + bill banane wala + LR export). Report ke har subcontractor segment par 'Statement PDF' (download) aur phone par 'WhatsApp / Share'. Tests `test_subcontract_statement.py` (4).
  - **Work Disconnect**: `POST /api/masters/site-works/{work_id}/unlink-wp {reason}` (Owner / Super Admin). `wp_stage_id` hatta hai, `wp_unlinked {stage_id, at, by, by_name, reason}` rehta hai, audit log; Work, stage, plan, subcontract, entries sab wahi. Same naam => agla Work Programme sync dobara jodta hai (owner ki marzi). Site Works ke WP column me 'Disconnect' + wajah box. Tests `test_work_disconnect.py` (2).
  - **S9 Owner app**: `backend/owner_app/r_subcontract.py`: `subcontract.report`, `subcontract.contractor` (level, block `file` = Statement PDF), `subcontract.cards` (ek site ke Works + har subcontract card). Naya pata `GET /api/owner-app/v1/files/subcontract-statement/{party_id}`. `registry.allowed` me `also` (doosra haq: bill maker). Guide 3.2.0, 58 report / level, /check 33. Tests `test_owner_app_s9_subcontract.py` (4); p2 / p2_agent ki ginti badli.
  - testing agent iteration_358: backend 16/16; frontend sab chala; reason box ab scroll hokar dikhta hai; statement button Ledger haq bina nahi dikhta.
  - **S0-S9 sab ban gaye (Preview)**.
