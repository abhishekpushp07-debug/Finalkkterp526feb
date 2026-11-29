# (POORA HO CHUKA — sirf record ke liye) SitePe Home — Royal black dashboard aur "Current Status" ka blood-red royal card

Home dashboard dark mode me royal black ho jaata hai: upar se neeche tak ek hi rang, alert wali patti samet.
"Current Status" Overview se nikal kar royal showcase me aata hai, Company Insights ki tarah, apne blood-red silk roop me.

(Pichhla Payment-TDS plan poora ho chuka hai. Woh jyon-ka-tyon `/app/plan/plan_payment_tds_done.md` me rakha hai. API contract audit "Deep Audit" naam se `/app/plan/deep_audit.md` me baad ke liye rakha hai.)

## Who it's for

- **Owner aur team**, jo roz Home kholte hain: unhe ek saaf, ek-rang wala royal dashboard milta hai, aur Current Status baaki bade cards ke saath ek hi jagah milta hai.

## Core features and experience

### 1. Hamesha lagu niyam

1. Sirf Home dashboard badalta hai. Koi doosri screen, sidebar, header, alert ka rang, number, haq ya click nahi badalta.
2. Light mode aur light/dark button jaise hain waise rehte hain.
3. Koi naya number ya data nahi aata. Home ke khulne ka samay nahi badhta.
4. Do alag chhote pockets. Pehla pass ho, tabhi doosra.
5. Kaam Preview me. Live par tabhi jab owner deploy kare.

### 2. Aaj ki haalat

- Dark mode me Home ka apna hissa gehra hai, par upar ki patti (laal alert banner aur "History / Log" button wali jagah) halki safed-grey rehti hai. Isliye dashboard do rang ka dikhta hai.
- Royal showcase me 4 card hain: Universal Report (upar bada), aur neeche ek line me 3 card: Company Insights, Dues & Advance Book, Cash Day Book.
- "Current Status" abhi Overview me ek alag card hai (06 / 06), Govt Receipts ke bagal me. Usme "Sites" ki ginti hai aur "Open report" se Current Status khulta hai.

### 3. Pocket E1 — Royal black dashboard (sirf dark mode)

- Dark mode me poora Home ek hi royal black rang me aata hai: upar ki patti se le kar sabse neeche tak.
- Royal black ka matlab: gehra kaala, halki shahi chamak ke saath (jaise kone me bahut halka jamuni aur sunehri noor). Fizool chamak nahi.
- Laal alert banner, History / Log button, cards aur saare likhe shabd jaise hain waise rehte hain. Bas unke peeche ka rang badalta hai.
- Doosri screen par jaate hi unka rang aaj jaisa rehta hai.
- Light mode bilkul aaj jaisa.

### 4. Pocket E2 — Current Status ka blood-red royal card

- Showcase ka naya roop:
  - Upar: **Universal Report** bada card, aaj jaisa.
  - Neeche ek line me chaar card: **Company Insights · Current Status · Dues & Advance Book · Cash Day Book**.
  - Laptop par chaaro ek line me (card thode patle). Tablet par 2-2. Phone par ek ke neeche ek.
- **Current Status card:**
  - Gehre blood-red silk ki asli jaisi tasveer, kaale par, sunehri chhuan ke saath. Baaki royal cards jaisa hi dhaancha.
  - Likha hua aaj jaisa: "Current status", Sites ki ginti (jaise "3 Sites · Drilldown"), aur "Open report".
  - Click par Current Status (company report) khulta hai, aaj jaisa.
- Teen chhote card (Insights, Dues, Cash) ka design, number aur click aaj jaisa. Bas line me jagah chaar me batti hai.
- Overview me ab 5 card rehte hain. Ginti "Overview · 5" aur Govt Receipts par "05 / 05".

## User flow

1. Owner Home kholta hai (dark mode). Upar se neeche tak royal black.
2. Thoda neeche: Universal Report ka bada card, phir ek line me Insights, Current Status (blood-red), Dues Book aur Cash Book.
3. Current Status card dabaya: Current Status khulta hai.
4. Light mode chuna: Home aaj jaisa light dikhta hai.

## UI/UX feel

- Shaant, shahi, ek-rang ka kaala canvas. Card uspar gehne ki tarah chamakte hain.
- Har card ka apna rang: Universal (silver), Insights (emerald-gold), Current Status (blood-red + sunehra), Dues (aaj jaisa), Cash (aaj jaisa).
- Card aane ki halki animation baaki cards jaisi.
- Labels English me, jaise aaj.

## Implementation phases

### Phase 1 — abhi banega (2 chhote pockets, isi kram me)

| Pocket | Kaam | Pass hone ka matlab |
|---|---|---|
| E1 | Dark mode me poora Home royal black, upar ki patti samet | Upar se neeche ek rang. Doosri screens aur light mode me koi farq nahi. Koi shabd, number ya button nahi hila. |
| E2 | Current Status blood-red card showcase me; chaar card ek line me; Overview se Current Status hata | Card Current Status kholta hai. Baaki teen card aaj jaise. Phone, tablet, laptop par sahi. Home pehle jitna tez. |

### Phase 2 — baad me (owner ke kehne par)

- **Deep Audit:** API contract audit, sirf problems dhoondhna, urgent se ignorable tak baant kar (`/app/plan/deep_audit.md`).

### Phase 3 — aage

- Deep Audit me Live ki asli errors padhna (sirf padhna).
- Owner jo problems chune, unke chhote fix pockets.

## Assumptions

1. Royal black sirf Home dashboard par aur sirf dark mode me lagta hai. Sidebar aur upar ka app header nahi badalte.
2. Upar ki patti ke laal alert banner waise hi laal rehte hain; sirf unke peeche ki jagah kaali hoti hai.
3. Current Status Overview se showcase me aata hai, dono jagah nahi rehta.
4. Current Status card par koi naya live number nahi; Sites ki ginti hi uska number hai, jo Home ke paas pehle se hai.
5. Chaar card ka kram: Company Insights, Current Status, Dues & Advance Book, Cash Day Book.
6. Current Status card wahi log dekhte hain jo Current Status screen khol sakte hain, baaki royal cards ki tarah. Kisi ka haq nahi badalta.
7. Jis user ko kuch card nahi dikhte, uske bache card line me barabar phail jaate hain.
8. Overview me Current Status hatne ke baad Govt Receipts apni line me poori chaudai leta hai.
9. Blood-red silk ki nayi tasveer baaki tasveeron jaisi halki, chhoti file me banti hai.
10. Kaam Preview me; Live par owner ke deploy karne par.

## Status (2026-11-29)
- E1 — DONE in Preview (self-checked, then iteration_318 PASS).
- E2 — DONE in Preview (iteration_318 PASS, frontend 100%).
- Phase 2 (Deep Audit) — waiting for owner.
