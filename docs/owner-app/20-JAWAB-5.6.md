# Website ka jawab — App Agent ki aakhri suchi (website-final.md) · guide 5.6.0

Ek hi jawab, poori suchi par. Kisi bhi company ki koi entry nahi badli; sirf report ke naam, note, columns aur phone ke nishaan badle.
Version 5.6.0 hi hai: sab naye field **optional** hain (`hero`, `open`, `as_of`), purana app bina badle chalta rahega.

## 1. Numbers that disagree (20)

| # | Kaun sahi | Website ne kya kiya |
|---|---|---|
| NC-1 | Dono sahi. Line me "Dated loan openings" ka paisa kisi column me nahi tha. | Loans table me naya column **Opening added** (`period_opening_introduced`): Opening + Opening added + Drawn − Repaid = Outstanding, har line. |
| NC-2 | Wahi baat FD ki: "Opening balance" wali FD ka paisa. | FD positions me naya column **Opening added**. |
| NC-3 | Website ka tarika: Closing = raqam + taraf ("Cr — They Owe"). Signed figure proof line me hai. | Badla nahi. App size + side words dikhaye. |
| NC-4 | Dono sahi, alag aadhaar. Total Party Dues = har party ka **net** (uska advance uske due se ghata) **+ maal aaya par bill baaki wale challan**. Party Summary / Credit Analysis = **gross bill-wise payable**, advance alag (₹58,22,341.50), bina-bill challan nahi. | Total Party Dues ke "How this is counted" me dono baatein likhi. |
| NC-5 | Loan Register sahi (poori position, 30 loans). Loan & Interest ke tiles **sirf us page ke loans** (25) ka jod hain, legacy loans bina. | Phone tiles: "Closing principal · this page" aadi. |
| NC-6 | Register sahi (funded principal). Company Insights record ki hui principal jodta hai, "sirf record" FD bhi. | Label: "Active Fixed Deposits (72 FDs) · recorded principal". |
| NC-7 | Baaki = kimat − **ab tak ka gross bill** (katauti se pehle, poore samay ka), period ka Bill (net) nahi. 1,27,12,830 − 98,212.75 = 1,26,14,617.25. | Label: "Baaki (kimat − ab tak gross bill)" (website + phone). |
| NC-9 | Alag cheezein: Register = **is period ke bills** par roka gaya; Credit Analysis = **poore itihaas ka closing** (TDS jama hone ke baad bacha). | Badla nahi; app dono naam alag rakhe. |
| NC-10 | Dono sahi, NC-4 wali baat party par: S1 Supplier 33,299.62 = bill 5,172.80 + bina-bill challan 28,626.82 − paid 500; Credit Analysis −4,672.80 = 500 advance − 5,172.80 payable. Farq = bina-bill challan. | NC-4 wala note. |
| NC-12 | Movement total hai, stock value nahi. | Tile: "Entries value (in + out)". |
| NC-13 | Dono sahi. Money Snapshot me "bill cost" = supplier ke bill; labour + subcontract ke bill "other" me. Kul kharcha barabar. | Badla nahi. |
| NC-14 | Columns me TDS (withholding) nahi; "total due" me hai. | Badla nahi; app "excl. TDS" padhe. |
| NC-15 | Owner ka niyam (7 Dec 2026): staff ko diya advance **kharcha** hai. Tiles me 3 kharcha type nahi the. | Kharcha tiles / columns me jode: **Staff advance (diya − wapsi)**, **Site transfer kharcha**, **PC**. Ab tiles = Total cost. |
| NC-16 | Dono sahi. ₹400 salary cash **opening arrears** ke khilaaf gaya, kisi payslip par nahi. | Site Cost Summary tiles: "Paid (payslips)", "Due (payslips; arrears not here)". |
| NC-17 | Dono sahi. ₹1,200 = 5 Individuals (4 × 250 + 200) ka advance, jinka Salary me record nahi. | Staff Ledger Summary par naya tile: **Advance (Individuals not in Salary)** ₹1,200. |
| NC-18 | Total line galat thi: arrears 2 baar (entitlement me bhi). | Theek: entitlement me se arrears alag; ab har line aur Total: opening + arrears + entitlement − paid = closing. |
| NC-19 | 3 alag Salary staff (3 sites), ek hi Individual (Masters party) se jude the — kyunki naya staff phone number se purane Individual se jud jaata tha. Har staff ka due 18,000 sahi; party view me teeno jud kar 54,000. | Aage se: naya staff sirf **naam + phone dono** mile to hi purane Individual se judega. Purane jode nahi chhede (entry nahi badli). |
| NC-20 | Pending = jin deals me lena baaki hai unka jod (1,90,190); 300 = zyada mila ("Excess Collection"). Signed closing 1,89,890 = Pending − Excess. | Badla nahi; app dono saath dikhaye. |
| NC-22 | NC-16 se: arrears 2,100 aaye, 400 chuka, **1,700 baaki** — Payment Status ka "Arrears due" 1,700 aur Staff Ledger ka "arrears introduced" 2,100 alag cheez hain. 2,100 − 400 = 1,700. | Upar wale labels. |
| NC-23 | Dono sahi. 1 challan (1,043.20) ka bill reject hua aur theek ho raha hai: Approval Workflow use "correction" stage me ginta hai, "to bill" me nahi (do baar na gine). | Tile: "Value to bill (bill-correction wale alag)". |

NC-8, NC-11, NC-21, E-1, E-2, E-3: website ke apne shabd sahi; kuch nahi badla.

## 2. Hero (149) — `hero: true`

- Table column: `columns[i].hero = true`. Tile: `items[i].hero = true`. Har report jawab me, website khud lagati hai.
- 148 / 149 lage (kul 194 nishaan, kuch H par kai table). Nahi laga: **site-performance ka "company net profit" tile** — aisa tile hai hi nahi.
- Jis table / tile par `hero` nahi, wahan app apna niyam rakhe (Appendix A).

## 3. Open (60) — `open`

- Tile: `items[i].open`; poori table: `block.open` (har line wahi report kholti hai, line ka filter nahi). Shape wahi `open_link`: `{report, title, params}`.
- `params` me isi report ke din (`date_from` / `date_to`) aur site — sirf jab target report woh leti hai.
- **60 / 60** lage. `open` sirf tab aata hai jab is aadmi ko target report kholne ka haq hai.

## 4. Other asks (26)

| # | Jawab |
|---|---|
| P-1, P-5 | Test company me Individual Bill / unpaid slip ke liye entry chahiye; humne koi test entry nahi daali (niyam). Dharm chahein to ST7301 me ek bana dein. |
| P-2 | Abhi nahi badla: Individual Bill `types[]` me rehta hai; agla kaam (band ho to suchi se hatana). |
| P-3 | Dono naam sahi, alag kaam: `warnings[]` = halki baatein (save nahi rukta), `warning` = ruk kar "phir bhi save". Guide 01-PIPELINE theek kiya. |
| P-4 | Entry history abhi nahi; baad me. |
| P-6 | Site card ka tile `site` le jaata hai; company card + kai site wala drill: agla kaam. |
| P-7 | Haan, `{"master": {key, id}}` aur `{"checking": {module, id}}` sahi. |
| P-8 | Path-only open ko phone na khole; agla kaam. |
| P-9, P-10, P-11, P-12 | Abhi nahi. P-12: khaali = sahi (us column ka jod nahi banta). |
| P-13 | Lambi table ka `page.total` agla kaam. |
| P-14 | Chart nahi bhejte; app chart na banaye. |
| P-15 | Abhi text-% hi. |
| P-16 | Count hai — naam ab **"Biggest 5% (entries)"**. |
| P-17, P-20, P-24 | Abhi nahi. |
| P-18 | Haan, facts sheet ki aakhri line. |
| P-19 | Har report jawab me ab **`as_of`** (IST, jaise `2026-12-20T14:05:09+05:30`). |
| P-21 | Abhi koi filter aisa nahi; jab hoga, `clearable: false`. |
| P-22 | Haan, period header me ek baar. |
| P-23 | Theek: `*_count` ab count hai (website screen aur phone dono). |
| P-25 | Revenue 0 = margin **khaali** (`null`, "—"), 0% nahi. ±100% se bahar wala asli hisaab hai (bahut kam revenue). |
| P-26 | Ho gaya (section 2). |

## 5. Badle hue labels — app ke match ke liye

`Baaki (kimat − ab tak gross bill)` · `Entries value (in + out)` · `Closing principal · this page` (Loan & Interest tiles) · `Active Fixed Deposits (N FDs) · recorded principal` ·
`Paid (payslips)` · `Due (payslips; arrears not here)` · `Advance (Individuals not in Salary)` · `Biggest 5% (entries)` · `Value to bill (bill-correction wale alag)` ·
naye columns `Opening added` (Loans, FD) · naye kharcha tiles `Staff advance (diya − wapsi)`, `Site transfer kharcha`, `PC`.

## 6. Baad me (Owner, 20 Dec): Supplier advance alag tab me

- `expense.summary` par naya tile **Supplier advance (total me nahi)** (0 ho to nahi dikhta) aur nayi table **Supplier advance — total me nahi (bill aane par kharcha banega)**: har line ek payment (kis supplier ko, kab, kitna bacha), Total = tile.
- Total cost wahi: supplier advance kabhi kharcha nahi. Purana switch (26 Nov rule, jisse advance kharcha ban jaata tha) website se hata diya — ab koi chalu nahi kar sakta.
- Har line par **Din se pending** (`age_days`, aaj ke din tak; website 30 din se upar laal), purani line upar. Naya tile **Supplier advance 30+ din purana** (0 ho to nahi dikhta).
