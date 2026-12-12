# 05 — App "धर्म" ke niyam

Yeh panna App Agent ke liye hai. Website wala project in niyamon ke hisaab se pipeline aur sign-in deta hai; app in niyamon ke hisaab se banta hai.
Section 3, 4, 5 ke saare pate Phase 3 me ban chuke hain aur test company me jaanche ja chuke hain.

## 1. Pakke niyam

1. **Koi hisaab nahi.** App koi jod, ghatav, percentage, rounding ka faisla ya "total" khud nahi nikalta. Pipeline ka `value` + `kind` hi sab kuch hai (`01-PIPELINE.md`).
2. **Phone par kuch bacha kar nahi rakhna.** Koi report, list, number ya file phone par save nahi hoti (na database, na cache, na file). Bina internet ke sirf Darshan chalta hai.
   Phone par sirf yeh rehta hai: jodne par mili `device_key` (section 4); 4.2 se **Draft** (band store, 20 tak, 7 din) aur **Theme** (Light / Dark) — section 7.
3. **Labels English** (website jaise, pipeline jo deta hai wahi). App apne shabd nahi gadhta.
4. **Number Indian dhang me:** `₹1,63,415.00`.
5. **Ek darwaza:** sirf `/api/owner-app/v1/...`. App ka sign-in website ke kisi doosre pate par chalta hi nahi (server `403` deta hai).
6. **Website jaisa:** har report me wahi filters jo pipeline batata hai; na kam, na zyada.
7. **Halka:** har screen sirf wahi maangti hai jo use dikhana hai. Lambi list 50-50, lambi table 100-100.
8. **Report na khule:** pipeline ki `detail` line + "Try again". Khaali ya andaze ka number kabhi nahi.
9. **App se sirf yeh likhna (v4):** 13 entry ka Create (Supplier Challan, Individual Bill — supplier nahi, Payment, Daily Kharch, Govt Receipt / RA bill, P2 New Deal, P2 Receipt,
   Site Transfer, Labour entry, Trip, Kiraya, Fee entry, Other Income),
   unki photos (10 tak), aur Checking (Check / Flag / Reject). **Edit, delete, cancel, Settings app se nahi.** Supplier ka maal sirf Challan se.
10. **Internet zaroori:** Create, photo aur Checking sirf internet ke saath. Bina internet ke button band aur saaf line: "Internet nahi hai". Form ko sirf **Draft** bana kar rakh sakte hain (section 8); Save internet aane par, Jaanch dobara ke baad.

## 2. Pehla parda: Darshan

- App ka naam: **धर्म**. Icon dharmik (jaise ॐ ya diya). Company ka naam ya logo bahar kahin nahi.
- App khulte hi poori screen par sirf **श्री राम दरबार**. Na logo, na button, na "login", na company ka naam.
- Daayein-baayein swipe se 20 photos, isi kram me:
  1. श्री राम दरबार (hamesha pehla) 2. हनुमान जी 3. शिव जी 4. शिव–पार्वती 5. शिव परिवार 6. माँ दुर्गा 7. श्री कृष्ण 8. राधा–कृष्ण 9. माँ काली 10. ब्रह्मा जी
  11. विष्णु जी 12. ब्रह्मा–विष्णु–महेश 13. गणेश जी 14. माँ लक्ष्मी 15. माँ सरस्वती 16. लक्ष्मी–नारायण 17. सीता–राम 18. बाल गोपाल 19. कार्तिकेय जी 20. सूर्य देव
- Photos app ke andar hi rehti hain (bina internet ke bhi dikhti hain), ek hi sundar dhang ki. Owner koi bhi photo apni photo se badalwa sakta hai.
- Phone ke "recent apps" me bhi sirf Darshan ki photo dikhti hai, report nahi. Screenshot liya ja sakta hai.

### Photos ke liye App Agent ko

- 20 photos App Agent banata / lagata hai. Ek hi dhang (ek hi roshni, ek hi rang-parivaar), khadi (portrait), poori screen bharne wali; koi likhawat, watermark ya logo nahi.
- App ke andar file ke naam kram se: `darshan_01` (श्री राम दरबार) … `darshan_20` (सूर्य देव). Owner ki di hui photo usi naam ki file ko badal deti hai; code nahi badalta.
- Sujhaav: 1080 × 1920 ya us se bada, WebP, har photo lagbhag 300 KB tak, taaki app halka rahe.
- Sirf wahi photos jin par poora haq ho (khud banayi hui ya khule licence ki).
- "Recent apps" me Darshan: app peeche jaate hi (`onPause`) report ke upar Darshan ki photo le aao. Screenshot rokne wala flag (`FLAG_SECURE`) mat lagao: owner ko report ka screenshot bhejna hota hai.

## 3. PIN

- Photo par **2 second** dabaye rakhne se phone ka number keypad khulta hai. Koi box nahi, koi dot nahi, kuch type hota hua nahi dikhta.
- Sahi 4-digit PIN ka chautha ank padte hi Home khulta hai. Company code nahi maanga jaata.
- Galat PIN par kuch nahi hota — na sandesh, na kampan. Bas Darshan chalta rehta hai.
- App band karke dobara kholne par, ya 2 minute se zyada peeche (background) rehne par: phir Darshan, phir PIN. Tab app apna `token` aur dikhaya hua sab kuch bhool jaata hai.
- Lagataar 5 galat PIN: 15 minute tak PIN chupchaap nahi liya jaata; har baar yeh samay dugna (15, 30, 60 … zyada se zyada 24 ghante). Ek din me 20 galat: phone apne-aap Unlink.
  **Yeh ginti server rakhta hai, app nahi.** App bas har baar chaar ank bhejta hai aur jawab ke hisaab se chalta hai.
- PIN wahi hai jo us approve kiye user ka website par hai. Website par PIN badle to app me bhi turant wahi: purana khula app agli maang par Darshan par laut aata hai.
- Phone par galat PIN se us user ka **website ka PIN lock nahi hota** (phone ki ginti alag hai).

### Keypad kya bhejta hai

| Phone ka haal | Kitne ank | Kya bhejna hai |
|---|---|---|
| Juda nahi (`device_key` nahi hai) | 8 | `POST /phone/link` (Link code) |
| Juda hai (`device_key` hai) | 4 | `POST /phone/open` (PIN) |

- Poore ank padte hi maang apne-aap jaati hai; "OK" ka button nahi.
- Keypad band hone par (back, ya 10 second tak koi ank nahi) type kiye ank bhool jao.
- PIN, Link code, `device_key` aur `token` kabhi log, crash report ya analytics me nahi jaate.

## 4. Phone jodna, Unlink

### Website par (bana hua)

Settings → **"Android app"** (sirf Owner): Owner company ka ek approve kiya hua user chunta hai → **Approve** → ek baar ka **8-digit Link code** dikhta hai
(10 minute, ek hi baar, dobara nahi dikhta). Neeche "Linked phones": kis user ka, kab juda, aakhri baar kab khula; har ek ke saamne **Unlink**, aur **Unlink all**.
**Unlink**, **Cancel** (code ka intezaar) aur **Unlink all** ek bade **Yes / No** box ke baad hi hote hain; box sirf **No** ya **X** se band hota hai (bahar click ya Esc se nahi).
Usi panne par **Download guide (.zip)**: yahi guide, upar `START-HERE.md` ke saath (sirf Owner).
Ek approve = ek phone. Ek company me zyada se zyada 5 phone (jude + code ka intezaar kar rahe).

### App ke pate

Yeh chaar pate `/api/owner-app/v1` ke neeche hain. Pehle teen me `Authorization` nahi jaata.

**Jodna**

```
POST /phone/link        body: { "code": "<8 ank>" }
200  { "pipeline": "owner-app/v1", "guide_version": "3.0.0", "device_key": "<lambi chaabi>" }
401  { "detail": "Not linked" }     galat / 10 minute se purana / ek baar chal chuka code; ya is phone se abhi koi code nahi liya ja raha
429  bahut jaldi-jaldi (1 minute me 10 se zyada)
451  company lock hai (section 5)
```

- `200` par `device_key` ko phone ke **Android Keystore se band kiye hue** store me rakho (jaise EncryptedSharedPreferences). Yeh dobara kabhi nahi milti; server ke paas bhi sirf iski chhaap hai.
  App ka backup band rakho (`allowBackup="false"`), taaki chaabi kisi doosre phone par na pahunche.
- Parde par kuch nahi badalta: Darshan chalta rehta hai. Ab keypad 4-digit PIN lega.
- `401` par kuch mat dikhao. 5 galat code ke baad us phone / network se 15 minute tak koi code nahi liya jaata (sahi bhi nahi); har baar dugna.

**Kholna (har baar)**

```
POST /phone/open        body: { "device_key": "...", "pin": "<4 ank>" }
200  { "pipeline", "guide_version", "token": "...", "expires_in": 28800, "person": { "name": "...", "owner": true } }
401  { "detail": "Not opened" }     galat PIN, chupchaap wali rok chal rahi hai, ya user website par band hai  → kuch mat dikhao
403  { "detail": "Unlinked" }       phone ab juda nahi  → device_key mita do; ab keypad 8-digit Link code lega
429  bahut jaldi-jaldi (1 minute me 20 se zyada)
451  company lock hai (section 5)
```

- `token` sirf **memory** me (kabhi phone par likha nahi jaata). Har maang me `Authorization: Bearer <token>`.
- `token` zyada se zyada 8 ghante chalta hai aur badhaya nahi jaata. App waise bhi har baar khulne par PIN leta hai.
- `person.name` Home par dikhaya ja sakta hai. `person.owner` sirf jaankari hai; kya dikhega yeh `GET /catalog` batata hai, app nahi.

**Zinda hai? (har minute)**

```
GET /alive              Authorization: Bearer <token>
200  { "pipeline", "guide_version", "ok": true }
401  sign-in khatm (Unlink hua, PIN badla, user band hua, ya company lock ke baad khuli)  → Darshan
451  company lock hai  → Darshan (section 5)
```

Jab Home ya koi report saamne ho, app har 60 second me ek baar `/alive` maangta hai. Bahut halka hai (koi report nahi padhta).

**Unlink (app ki Settings se)**

```
POST /phone/unlink      body: { "device_key": "..." }
200  { "pipeline", "guide_version", "unlinked": true }      hamesha yahi jawab
```

App ki Settings me ek hi cheez: **Unlink** (ek baar "Unlink this phone?" poochh kar). Uske baad: `device_key` mitao, memory saaf, Darshan.

### Unlink ke baad (chahe app se, chahe website se)

- Server usi pal us phone ka har sign-in band kar deta hai: khule app ki agli maang ka jawab `401 Unlinked`, PIN ka jawab `403 Unlinked`.
- App: Darshan par lauto, `device_key` aur memory ka sab kuch mitao. PIN se ab kuch nahi khulta.
- Website se Unlink hua ho to app ko yeh **agli maang par ya 1 minute ke andar** (`/alive`) pata chalta hai; server phone ko khud sandesh nahi bhejta.
- Dobara jodna: website par naya Approve aur naya Link code. Purana code ya purani `device_key` kaam nahi aati.
- User website par band (suspend / reject) ho jaye: uska app usi pal `401` → Darshan; PIN se nahi khulta. User dobara chaalu ho to wahi phone bina naye code ke phir khulta hai.
- SMS / OTP nahi hai.

### App ko har jawab par kya karna hai (ek hi niyam)

| Jawab | App |
|---|---|
| `401` (kisi bhi maang par) | `token` aur memory saaf → Darshan. Kuch mat dikhao. |
| `403` + `detail` = `Unlinked` | `device_key` bhi mitao → Darshan. |
| `403` (aur koi) | Report ke parde par `detail` dikhao (is user ko yeh report nahi dikhti). |
| `451` | Section 5. |
| `429` | Kuch mat dikhao; `Retry-After` second tak us pate ko dobara mat maango. |
| `409` | Pipeline ki `detail` line (jaise "Ek entry par app se 10 photo tak", export bahut bada); form / draft waisa hi rakho. |
| `423` / `503` | "Thodi der me dobara" + "Try again"; form, draft aur save key waise hi; 2 second baad wahi maang. |
| Koi bhi aur failure | Pipeline ki apni line + "Try again". Kabhi crash ya khaali parda nahi. |

## 5. Emergency Lock ke waqt

- Lock aur Open **sirf website ke sign-in parde se** hote hain (PIN wale box me 6-digit Lock code / 10-digit Open code). App me in code ko type karne ki koi jagah nahi.
- Company lock ho to pipeline ki **har** maang ka jawab `451` hai, body `{ "detail": "" }` — koi shabd nahi.
- `451` milte hi app: **sirf Darshan**. `token` aur memory ka sab kuch saaf (khuli report, list, bani hui PDF / Excel). `device_key` **rehti hai** — juda phone juda rehta hai.
- Lock ke dauraan PIN se kuch nahi khulta (`/phone/open` bhi `451` deta hai). App kuch nahi dikhata: na sandesh, na nishaan, na kampan. Bahar se dekhne wale ko yeh sirf Darshan ka app hai.
- Khula hua app lock ko **agli maang par ya 1 minute ke andar** (`/alive`) pakadta hai.
- Company khulne (Open) ke baad: purana `token` kaam nahi karta (`401`); owner Darshan par PIN deta hai aur sab pehle jaisa. Naya Link code nahi chahiye.
- App ke andar lock kholne ka koi raasta nahi.

## 6. Home aur report screens

- Home: company ka naam, aaj ki tareekh (`/version` ka `server_day`), upar **Create** button (`/create` khaali na ho tab) aur **Checking ki ginti** (`/checking?limit=1` ka `total`),
  phir `/catalog` ka `home`: 35 line, 4 group, usi kram me; sabse neeche "Aur reports" (`more`). Line ka `query` report kholte waqt lagao; `also` = doosra button.
- Report: upar ek line me lage hue filters (`applied.filters`) aur tareekh (`applied.period.text`); number par tap se neeche ka level (`open`).
- Filters neeche se khulne wale panel me; har global list me search aur "Show more".
- Website jaisa rang-dhang aur wahi English labels, taaki dono ek hi cheez lagen. Tile ka `tone` (navy, teal, blue, green, purple, rose, gold, slate) rang ka ishaara hai.
- Report ke neeche ek chhota "Report check" button: `/check/{id}` ka nateeja.
- PDF / Excel (Universal Report): file ko app ke apne cache folder me banao, phone ke share box se bhejo, aur share box band hote hi (aur har Darshan par) mita do.
- Block `file` (jaise Subcontractor Statement PDF): ek button. Tap par file maango, wahi cache folder, share box (WhatsApp), phir turant mita do. Ruke to "Ban raha hai..." dikhao; error par `detail`.

## 7. Phone par kya rehta hai, kya nahi (App Agent ki zimmedari)

Server phone ke andar kuch nahi mita sakta; yeh kaam app ka hai.

| Cheez | Kahan | Kab mitti hai |
|---|---|---|
| `device_key` | Keystore se band store | Unlink par (`403 Unlinked`, ya app ki Settings se) |
| `token` | Sirf memory | Har Darshan par (app band, 2 minute peeche, `401`, `451`) |
| Report / list / number | Sirf memory (parde par) | Har Darshan par |
| PDF / Excel | Cache folder, sirf share ke liye | Share ke turant baad; har Darshan par |
| HTTP cache, database, log me data | Kahin nahi | — |
| 20 photos | App ke andar (APK) | Kabhi nahi |
| Create form ke box + save key | Sirf memory (form khula rahe tab tak) | Save `ok`, form band, ya Darshan |
| **Draft** (4.2): bhare hue box + chune hue naam + save key | Keystore se band store, 20 tak | 7 din baad; Save `ok` par turant; Unlink par; Emergency Lock (`451`) par. Darshan par aur PIN ke bina kabhi nahi dikhta |
| **Theme** (4.2): Light / Dark | App ki settings | Kabhi nahi (sirf switch se badalta hai) |
| Entry ki photo (chhoti ki hui) | Cache folder, sirf bhejne tak | Bhejne ke turant baad; har Darshan par |

## 8. Create, photo aur Checking ke parde (v4)

Pate aur niyam: `01-PIPELINE.md` §11-13; har form ke box: `07-CREATE.md`.

- **Ek hi form code:** saare 13 form `GET /create/{type}` ke `fields` se bante hain (box ka `kind`, `when`, `required`, `about`). Naye form ke liye naya screen code nahi.
- **Kram:** boxes bharo → **Jaanch** button → `preview` (website ke number) ya `errors` (website ke shabd) → **Save** → `message` + entry number → "Photo lagao" (10 tak).
- Jaanch ke baad koi box badla to Save phir band, jab tak dobara Jaanch na ho. Save dabate hi button band (ek hi tap); jawab tak "Save ho raha hai...".
- Jawab na aaye (internet gaya, timeout): form waisa hi rakho, wahi save key; "Dobara bhejo" — wahi ek entry banegi. Kabhi naya key bana kar dobara mat bhejo.
- `warning` aaye (same challan number, ya Trip ka Dohra bhaada `double_fare`): website ki line + purani entries dikhao; "Phir bhi save" chunne par `confirm_duplicate: true` aur dobara Jaanch.
- **Draft (4.2):** network jaaye ya aadmi ruk jaaye to "Draft rakho": sirf bhare box, chune naam aur save key (`/version` → `drafts`). Draft kholne par Jaanch **dobara** zaroori, phir Save — wahi save key, to pehle ka khoya jawab bhi wahi ek entry deta hai.
- Jaanch ka `mode`: `trial` = website ka save chala kar undo (figure ke saath); `checks_only` = Owner ne switch se sirf form ki jaanch rakhi — `preview` khaali, `note` dikhao, figure Save ke jawab me.
- App koi rakam nahi jodta: total, GST, net, wallet me bachega — sab `preview` se. Box me sirf wahi jo aadmi likhe / chune.
- **Photo:** camera ya gallery; bhejne se pehle chhoti (lambi taraf 1600 px, JPEG ~80); har photo ki progress; fail par "Dobara". 10 ke baad "Photo lagao" band.
- **Checking:** list (`/checking`), tap par entry (`facts`, `lines`, `edits`, photos). Kholte hi `open`; Check button par 30 second ki ulti ginti.
  Check se pehle confirm box. Flag / Reject par reason likhna zaroori. Button sirf jab `can_decide: true` (list ke har card par bhi, 4.2) — apni entry, apni pehli Flag / Reject ki 2nd Opinion, final Rejected par nahi. Faisle ke baad list taaza.
- Register ki row se khuli entry (`/entries/...`) me `read_only: true` = sirf dekhna (Checking ka haq nahi): koi button nahi.
- Har `403`: pipeline ki `detail` line, koi button nahi. Har `401` / `451`: Darshan.
