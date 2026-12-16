# 15 — 5.2.0 me kya badla (5.1.0 se)

Owner 16 Dec 2026: phone par **25 nayi reports**, Home ke naye khaane **"Naye reports"** me; upar **Important**, jo app ki stories (Insta jaisi) me bhi aaye.
Koi number, koi report ka jawab, koi pata nahi badla. Pehli 50, Home ki 35 lines, `more` ki 23 reports aur Check everything waise hi.

## 1. Catalog = 75 reports

- `GET /api/owner-app/v1/catalog` ke `groups` me ab **75 reports** (pehli 50 + Naye 25), har ek ke levels aur `dikhao` ke saath. Suchi: `REPORTS-50.md`.
- Naye 25 ke 6 doosre roop (`dikhao`): Site Performance → Project Overview · Loan & Interest → Loans Register · FD Summary → FD Ledger, FD Linked to BG ·
  BG Summary → BG Charges Register · Salary Payment Status → Salary Payments Register.
- Baaki 106 bani reports abhi bhi **baad me** (unka pata chalta hai, catalog me nahi).

## 2. Naya: `naye` — Home ka khaana "Naye reports"

```json
"naye": {
  "name": "Naye reports",
  "story": {"place": 2, "name": "Important", "group": "important"},
  "groups": [
    {"key": "important", "name": "Important", "reports": [{"report": "full.projects.site-performance", "name": "Site Performance"}, "..."]},
    {"key": "paisa", "name": "Paisa / Profit", "reports": ["..."]}
  ]
}
```

- Group is kram me: Important (8) · Paisa / Profit (3) · Site (4) · Loan, FD/BG, Tax (4) · Party / Supplier (3) · Stock (1) · Salary (2).
- Har line = `{report, name}` (Home ki line jaisi). Report ki poori entry (filters, levels, `dikhao`) `groups` me usi `id` se milti hai.
- Line par `form_of` ho to woh ek **roop** hai jo akela dikh raha hai: is vyakti ko asli report (`form_of`) ka haq nahi, roop ka hai (neeche §3).
- Sirf woh reports aati hain jo is vyakti ke haq me hain. `groups` khaali = khaana aur story mat dikhao.
- **Story:** `story` khaali nahi to Home ki stories (Insta jaisi gol tiles) me **"Important"** ki story `story.place` (= 2) par rakho; pehli story jaisi hai
  waisi rahe. Story kholne par Important group ki reports, isi kram me. Stories na hon to bas khaane ke upar Important hissa.
- App me Home par naya khaana "Naye reports" (purane 4 group ke baad), upar Important ubhra hua (bade cards), neeche baaki group.

## 3. Do purani dikkatein theek

- **`more` me `dikhao`** (R-BUG-507): "Aur reports" ki har report ke saath ab `dikhao` bhi aata hai, `groups` jaisa.
- **Roop akela** (R-BUG-505): jis report ke roop ka haq hai par report ka nahi (jaise Labour Register wale staff: Subcontract cards haan, Subcontract
  report nahi), woh roop ab apni jagah akela dikhta hai: `groups` me, aur `more` / `naye` me apni report ki jagah. Pehle woh kahin nahi dikhta tha.

## 4. Book 5.2

- Tasveer wali book ab `guide-5/DHARM-GUIDE-5.2.pdf` (text: `guide-5/GUIDE-5.2.md`), naye page **"Phone ki reports"** ke saath (75 ki suchi, khaana, story).
- 5.0 ki purani book zip me nahi aati; website project me history ke liye rakhi hai.

## 5. Check everything

- Abhi bhi sirf pehli 50 aur unke roop (jawab ka dhaancha wahi). Naye 25 background check (Start → progress → nateeja) banne ke baad judenge.

## App me kya karna hai

1. Guide version `5.2.0` (`GET /version` ka `guide_version`).
2. Home: "Naye reports" khaana `naye` se; Important = 2nd story (§2).
3. All Reports: `groups` se hi (ab 75). `more` ki report par bhi "दिखाओ" (khaali na ho to).
4. `form_of` wali line ko roop ki tarah kholo: `GET /reports/{report}`.
5. Baaki kuch nahi badla: Home ki 35 lines, Checking, Create, Masters, Universal Report, files, PIN, look.
