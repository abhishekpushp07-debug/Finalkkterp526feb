# 09 — Guide 4.2: 4.1 ke upar sirf kya badla

Pipeline wahi `owner-app/v1` (sirf jode gaye field aur pate; 4.1 ka koi jawab nahi toota). `/version` → `guide_version: "4.2.0"`.

## 1. Create: 7 se 13 entry

Naye chhe (kram owner ka, purane saat ke baad): **Site Transfer · Labour entry (haazri) · Trip · Kiraya (istemal) · Fee entry · Other Income**.
Har ek website ke apne save address se, usi ke niyam aur shabd ke saath (box: `07-CREATE.md`, apne-aap bani).

- Suchi (`GET /create`) me form tabhi jab saare haq website par hon. **Fee** = Fee entry ka haq **aur** Bill banane ka haq (Fee entry khud bill hai — website ka niyam).
- **Other Income** company ki (kisi site ki nahi) sirf poori company dekhne wale ke liye; `company_level` box chalu ho to Site box nahi dikhta.
- **Trip:** usi gaadi ka usi din ka doosra bhaada = `warning` (`double_fare`), "Phir bhi save" = `confirm_duplicate: true` aur dobara Jaanch.
- **Labour:** rate khaali chhodo to website ki rate list ka rate. **Kiraya / Labour / Trip:** Jaanch ke `preview` me website ka hisaab (ghante, din, rakam).
- Photos naye chhe par bhi (10 tak); Labour, Trip, Kiraya ki photo jagah website wali.
- Create-only aadmi ko in forms ki lists me bhi sirf naam (koi balance / rate / bakaya nahi); Jaanch me sirf usi entry ke number.

## 2. Jaanch ka `mode` aur Owner ka switch

Website par Settings → Android app → **"Jaanch: sirf checks"** (sirf Owner). Chalu = Jaanch sirf form check karta hai (`mode: "checks_only"`, `preview` khaali, `note`).
Band = pehle jaisa website ka save chala kar poora wapas (`mode: "trial"`). App dono ko ek hi tareeke se dikhata hai; figure na ho to `note`.

## 3. Draft (form beech me chhodna)

`/version` → `drafts` `{most: 20, days: 7, save_key_days: 30, jaanch_again: true}`. Poora niyam: `01-PIPELINE.md` §11 "Draft".
Draft sirf bhare box + chune naam + save key; Keystore se band; 7 din; Save / Unlink / Lock par mitta hai; Darshan aur bina PIN ke kabhi nahi dikhta;
kholne par Jaanch dobara, phir wahi save key se Save (server key 30 din se zyada rakhta hai — doosri entry kabhi nahi).

## 4. Checking aur entry

- List ke har card par `can_decide` (pehle sirf entry me). Button sirf jab `true` (apni entry, apni pehli Flag / Reject ki 2nd Opinion, final Rejected = `false`).
- Register ki row se khuli entry me `read_only: true` = Checking ka haq nahi, sirf dekhna (site ka haq phir bhi website jaisa).
- Checking ka haq (bina View): entry Unchecked / Flagged rahe tab tak saari photos Checking ke pate se; faisle ke baad nahi.

## 5. Photos

- `GET /photos/...` me `pdfs`: website par lage PDF, 10 photo me nahi gine jaate.
- Mana ki gayi file ka koi tukda server par nahi bachta.

## 6. Reports

- Report check ab row-row alag se milata hai (entry ke hisaab se), ek level neeche bhi; khaali milaan kabhi "OK" nahi.
- People register me search ke baad ginti = dikhti lines.
- Salary Register (payouts): `designation` aur staff search filter (payslip ke waqt ka pad); row se payslip khulti hai.

## 7. Roop (look)

Light aur Dark, frosted glass, tone rang, Noto Sans, motion aur tez ke niyam, error par kya dikhe: `10-LOOK.md`. Das tasveerein: `look/`.

## 8. Phone par naya kya rehta hai

Sirf do: **Draft** (band store, 20 tak, 7 din) aur **Theme** (Light / Dark). Baaki sab pehle jaisa sirf memory me (`05-APP-RULES.md` §7).

## 9. Naye namoone (`samples/`, test company ke asli jawab)

| File | Kya dikhata hai |
|---|---|
| `create.json` | Create suchi: 13 type, owner ke kram me |
| `create.{type}.json` (13) | Har form ka dhaancha (`fields`, `photos`) — naye: `site-transfer`, `labour`, `trip`, `kiraya`, `fee`, `other-income` |
| `create.{type}.jaanch.json` (naye 6) | `values` jo bheje gaye + Jaanch ka poora jawab (`mode: "trial"`, `preview` me website ke figure) |
| `create.trip.jaanch-warning.json` | Dohra bhaada: `warning.code = "double_fare"`, `confirm_box` |
| `create.other-income.jaanch-checks-only.json` | Owner ka switch chalu: `mode: "checks_only"`, `preview` khaali, `note` |
| `create-only.labour.contractors.json`, `create-only.trip.services.json` | Create-only aadmi ki lists: sirf naam (`rate: null`) |
| `version.json` | `guide_version: "4.2.0"` + `drafts` |
| `checking-list*.json`, `checking-entry.json`, `entry.bills.json`, `photos.*.json` | `can_decide` card par, `read_only`, `pdfs` |

Namoone website wale project me `backend/tests/owner_app_v4/guide_v42.py` se bante hain (sirf Jaanch, kuch save nahi hota).

## App Agent ka 4.2 kaam (4.1 bana chuke ho to)

1. Create suchi me 13 tak type (koi naya screen code nahi — wahi `fields` wala form).
2. Jaanch ka `mode` + `note`; Trip ka `double_fare` warning.
3. Draft (band store, niyam §3).
4. Checking card par `can_decide`; entry me `read_only`.
5. Light / Dark roop, Settings ka switch, `10-LOOK.md` ke niyam.
6. Error table: `409`, `423`, `503` (`05-APP-RULES.md` §4).

## 4.2 ke baad ke chhote sudhaar (pipeline wahi `owner-app/v1`, app me koi naya kaam nahi)

- **Save key dobara** (Create): wahi key + wahi `values` = wahi entry, chahe beech me supplier / item / site ka naam badla ho. Wahi key + alag `values` = `ok: false` ("This save key was already used for different values"), pehle jaisa.
- **Checking photos**: sirf Checking haq wale aadmi ko photos tabhi milti hain jab usne pehle `POST /checking/{module}/{id}/open` se entry kholi ho. App pehle se kholne ke baad hi photos maangta hai, isliye app me badlav nahi.
