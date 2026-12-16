# धर्म app ko website (sitepe.app) se kya-kya chahiye — guide

Version 1 · 14 Dec 2026 · Likha: app CTO (E3) · Aadhaar: app ka asli code (`/app/mobile`), guide 5.0.1 (`/app/docs/owner-app/`), aur test website par mili cheezein (`pending.md`).
Ek line me: **app khud kuch nahi ginta, sab kuch website se aata hai.** Isliye website jitni saaf, app utna perfect.

---

## Hissa A — App website se kaise judta hai (aasaan bhasha me)

1. **Ek hi darwaza:** app sirf `https://sitepe.app/api/owner-app/v1` se baat karta hai (Play Store wale app me yahi pata pakka likha hai). Test ke waqt preview test website.
2. **Pehchaan (login) ke 2 raaste:**
   - **Raasta 1, link code (abhi chalta hai):** website par Owner phone ke liye 8 ank ka code banata hai, app me code aur PIN dalta hai, phone jud jaata hai. Website se kabhi bhi Unlink.
   - **Raasta 2, website wala login (Phase 26, ban raha hai):** wahi company code + phone + PIN jo website par chalta hai. App se nayi company ya join request bhi.
3. **Har 60 second "zinda ho?" (`/alive`)**: website kisi ko rokna chahe (Unlink, Emergency Lock, PIN badla) to agli call par app turant Darshan par chala jaata hai.
4. **Version milaan:** app `/version` se guide ka version milata hai. Website guide badle aur app purana ho, to app saaf bata deta hai.
5. **Phone par kuch nahi rehta:** na data, na PIN, na token. Sirf link key ya company code + phone, aur Light/Dark.

---

## Hissa B — Jo website pehle se deti hai aur app use karta hai (sab chal raha hai)

| Kaam | Website ka pata (`/api/owner-app/v1` ke aage) |
|---|---|
| Version, guide milaan | `GET /version` |
| Phone jodna / kholna / hatana | `POST /phone/link`, `POST /phone/open`, `POST /phone/unlink`, `GET /alive` |
| Home (strip, grid) | `GET /home` |
| Kaunsi report kisko | `GET /catalog` |
| Har report, har level, files | `GET /reports/{id}`, `GET /reports/{id}/check`, `GET /reports/{id}/files/{f}` |
| Naamon ki list (sites, parties…) | `GET /lists/{list}` |
| Checking list, entry, faisla | `GET /checking`, `GET /checking/{module}/{id}`, `POST …/open`, Check / Flag / Reject |
| Universal Report book | `/universal/options`, `/universal/estimate`, `/universal/books…` (outline, chapters, files) |
| 17 masters (dekhna, jodna, badalna, band/chalu) | `/masters/{key}…`, party bank accounts |
| Website login (Phase 26) | `/api/auth/login`, `/api/auth/signup/company`, `/api/auth/signup/employee` (website ke apne) |

240 reports me se 214 seedhe khulti hain, baaki 25 drill levels hain jo apni parent report se khulti hain. Phase 11 me 24 reports ki 45,175 values website se milayi gayi: **0 farak.**

---

## Hissa C — Play Store se PEHLE website se zaroori (Priority 1)

| # | Kya chahiye | Kyun |
|---|---|---|
| C-1 | **Account delete karne ka raasta** (app se request, ya ek web page jahan user apna account/data mitane ki maang kare) | Google Play ka niyam: jo app account banwata hai, use delete bhi dena padta hai. Phase 26 ke baad app account banwa sakta hai. (W-23/W-26) |
| C-2 | **Live par `/api/auth/login` ka token pipeline par chale**, jaise preview par chalta hai | Phase 26 ka login isi par khada hai. Preview par pakka hai; Live par publish ke waqt ek baar pakka karna. |
| C-3 | **Sign out par token band karne ka pata** (jaise `POST /api/auth/logout`) | Abhi website me logout ka pata nahi hai. App token phone me rakhta hi nahi, phir bhi server par band ho jaana zyada surakshit hai. (Achha hai, rukawat nahi.) |
| C-4 | **Live par "Settings → Android app" (link code) page** chalta rahe | Pehli baar phone jodne ka purana raasta. |
| C-5 | **`/version` me company ka naam** | Abhi non-owner ke Home par company ka naam nahi dikhta. (W-1) |

---

## Hissa D — Startup (ContractPe) ke liye website se (Priority 2, baad me)

| # | Kya chahiye | Kyun |
|---|---|---|
| D-1 | Nayi company signup par **phone OTP** ya koi jaanch | Hazaron log signup karenge, to farzi companies rokni hongi. Abhi signup sirf rate-limit se bacha hai. |
| D-2 | Join request aane par Owner ko pata chale (website notice / email) | App se join karne wala "approval ka intezaar" me atka na rahe. |
| D-3 | (Optional) Push notification ka pata, jaise "nayi entry Checking me aayi" | Bina app khole jaankari. Abhi zaroori nahi. |
| D-4 | Demo company (nakli data) Live par | Play Store ke screenshots asli ya test company ke naam se nahi daal sakte. (S-1) |

---

## Hissa E — Website ki taraf ki sudhaar list (Priority 2) — app inhe sahi tarah sambhal leta hai, par theek ho jaaye to aur perfect

**Reports**
- E-1 Bills / Challans / Payments / Other income / Payables registers: `page.search` aata hai par `q` par 400. Ya `q` chalao, ya `page.search` mat bhejo. Abhi app search chhupata hai. (W-2)
- E-2 `quick.people.transactions`: filter zaroori hai par `/catalog` me `required` nahi likha. (W-3)
- E-3 `current-status.entries` ki rows me `_open` nahi, isliye Entry tak nahi pahunchte. (W-4)
- E-4 Company Report → Site → "Bill Value" tile me site param nahi, isliye agla level poori company ka aankda dikhata hai. (W-5)
- E-5 P2 Deal Summary ka `title` party ka naam aata hai. Kya yahi chahiye? (W-14)
- E-6 "Total expense excl suppl" label server se kata hua aata hai. (W-16)
- E-7 Category Kharch row `/roznamcha/ledger/<id>` par 404. (W-20)
- E-8 Wallet ledger aur Staff ledger apne hi default par 400; Checker ko 403 ki jagah 400. (W-21)
- E-9 Salary slip photos ka link 400. (W-22)
- E-10 Guide me likh do ki blocks ke `open` / `role` / `note`, table `heat` aur tile `was` ka matlab kya hai. (W-24)
- E-11 Padhte waqt kabhi 409 "Company data changed during this read" aata hai. Ise guide ki error list me daalo, ya pipeline khud retry kare. (W-25)
- E-12 Universal book compare ki line "This report could not be read: Comparison needs…" seedhi karo. (W-15)

**Checking**
- E-13 Salary payment / other income ke facts aur Created / Updated / Last opened bina `kind` ke text me aate hain, isliye raw date ya bina format ki rakam dikhti hai. (W-6, W-12)
- E-14 Checking search entry number se nahi milta. (W-7)
- E-15 Kuch type lists 200/500 par rukti lagti hain. (W-8)
- E-16 Salary slip cards me `amount: null`. (W-9)
- E-17 Type chips ki ginti site/date filter nahi maanti. (W-11)
- E-18 Checker ko `/lists/sites` aur `/reports/checking` par 403, isliye uske filter me Sites nahi. (W-13)
- E-19 Checker ke `/catalog` me `current-status.fdbg` hai par uski parent `current-status` nahi. Ek faisla karo: dono do ya dono hatao. (W-23, Phase 11)

**Masters**
- E-20 Save mana hone par sirf "Field required", kaunsa field yeh nahi batata. (W-18)
- E-21 Unit type aur Relationship ki choices `/masters` me nahi. (W-19)
- E-22 Site Supervisor ko test company me `site_party_mapping.view` right do, taaki "sirf apni sites" pakka ho sake. (W-17)
- E-23 Sirf test companies ke liye test rows mitane ka raasta. (T-1, T-2)

**Test website**
- E-24 Preview test website tab band hote hi so jaati hai. App ki jaanch ke liye jaagti rahe to kaam nahi rukega. (W-10)

---

## Hissa F — Aage ke 13 entry form (Bill, Payment, Wallet, P2, Govt, Contract, Salary…) ke liye

Guide 5.0.1 me iska poora raasta **pehle se likha hai**:
- `GET /create`, `POST /create/{type}`: Jaanch, Save, save key (§11)
- Draft (§11 4.2)
- Photos chunk upload `POST /photos/{type}/{entry_id}`, `PUT /photos/uploads/{id}/{index}`, `…/complete` (§12)

Abhi website se **kuch naya nahi chahiye.** Jab aap Phase 0 + 1 Accept karoge aur form ka kaam shuru hoga, tab har form ko test website par ek-ek pocket me jaanch kar jo bhi kami mile, isi guide me Hissa G banakar likhunga.

---

## Hissa G — Website team ke liye 5 niyam (taaki app kabhi na toote)

1. Pipeline ka dhaancha (`blocks`, `kind`, `open`, `page`, errors) **badlo to guide version badhao** (`/version`). App version dekh kar chalta hai.
2. Naya block ya naya field ho to `01-PIPELINE.md` me likho. App anjaan block ko chhupa ke "website par dekho" dikhata hai.
3. Haq (rights) sirf website par. App wahi dikhata hai jo `/catalog` aur `can` bolta hai.
4. Galti ki line (`detail`) insaan ke padhne layak ho. App use bilkul waisi hi dikhata hai.
5. Live par koi badlav pehle preview test website par, phir app ki jaanch, phir Live.

---

## Bhejne layak chhota message (copy karke website agent ko do)

> "धर्म" Android app (guide 5.0.1, `owner-app/v1`) ke liye website se yeh chahiye. Poori list: `/app/memory/product/WEBSITE-NEEDS.md`.
> **Pehle (Play Store se pehle):**
> 1. Account delete ki maang ka raasta (Google Play ka niyam).
> 2. Live par `/api/auth/login` ka token `/api/owner-app/v1` par chale (preview par chalta hai).
> 3. `POST /api/auth/logout` jo token band kare.
> 4. Live par Android app link-code page chalta rahe.
> 5. `/version` me company ka naam.
>
> **Phir:** Hissa E ki 24 sudhaar (reports, Checking, masters, test website).
>
> **Niyam:** pipeline badlo to guide version badhao, aur pehle preview par.
