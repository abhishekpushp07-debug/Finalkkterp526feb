# "धर्म" owner app — App Agent ka guide

Yeh folder (`docs/owner-app/`) us agent ke liye hai jo Android app **"धर्म"** banayega. Website (SitePe) entry ki jagah hai; app sirf **padhne** ke liye hai: wahi reports, wahi filters, wahi number.

- Pipeline: `owner-app/v1` · Guide version: **2.0.0** (pipeline `GET /api/owner-app/v1/version` me yahi version batata hai)
- Is guide me koi PIN, code, phone number ya asli company ka data nahi hai. Namoone sirf test company ke hain.

## Kaise kaam hoga

| Kaam | Kaun |
|---|---|
| Report pipeline, global lists, number ka milaan, error check | Website wala project (yeh repo) — App Agent se pehle |
| Yeh guide | Website wala project |
| Website me "Android app" aur "Security" settings; Lock / Open | Website wala project (Phase 3) |
| Android app "धर्म": Darshan parda, PIN, Home, report screens, filters | **App Agent**, isi guide ke hisaab se |

App Agent ke liye teen baatein sabse pehle:

1. **App koi hisaab nahi lagata.** Na jod, na ghatav, na percentage. Jo number pipeline deta hai wahi dikhata hai, usi `kind` ke dhang me.
2. **App sirf ek darwaze se baat karta hai:** `/api/owner-app/v1/...`. Website ka koi doosra address app se nahi bulaya jaata.
3. **App ek hi drawing code se saari reports banata hai.** Har report ka jawab ek hi dhaanche me aata hai (blocks: headline, tiles, table, facts, note ...). Nayi report ke liye naya screen code nahi likhna.

## Is folder me kya hai

| File | Kya |
|---|---|
| `README.md` | Yeh panna: kaise kaam hoga, Golden rules, phase ka haal |
| `01-PIPELINE.md` | Pipeline ka har pata, jawab ka dhaancha, filters, levels, error |
| `02-REPORTS.md` | Poori report list, har report ke 10 point (apne-aap banti hai) |
| `03-GLOBAL-LISTS.md` | Global lists aur "Global list check" ki table (apne-aap banti hai) |
| `04-MILAAN.md` | Website ka number = pipeline ka number, test companies me saboot (apne-aap banti hai) |
| `05-APP-RULES.md` | App ke niyam: Darshan parda, PIN, Home, filters, Unlink, Lock ke waqt kya dikhana |
| `06-FINDINGS.md` | Findings, "Nahi bani" list, khud liye gaye faisle |
| `CHANGELOG.md` | Version aur badlaav |
| `samples/` | Test company se asli namoone ke jawab (chhote kiye hue) |

`02`, `03`, `04` aur `samples/` haath se nahi likhe jaate. Website wale project me yeh command unhe pipeline ki apni report list se banati hai:

```
cd backend && python tools/owner_app_guide.py                      # 02 aur 03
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

(Phase 3 poora hone par yahan likha jayega.)
