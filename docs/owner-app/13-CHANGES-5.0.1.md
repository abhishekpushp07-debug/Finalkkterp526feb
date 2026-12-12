# 5.0.1 — Phase 0 poora + App look har page par (pipeline `owner-app/v1`, sirf juda)

Kuch purana jawab nahi badla. Sirf naye reports jude, aur book ke har page par ek nayi tasveer.

## 1. Website ki 19 bachi reports ab pipeline me

5.0 me yeh 19 website reports "pipeline pending" thi. Ab sab `GET /api/owner-app/v1/reports/<id>` aur `GET /api/owner-app/v1/check/<id>` se khulti hain:

| Website | Pipeline id |
|---|---|
| Outstanding Payables / Receivables | `outstanding.payables`, `outstanding.receivables` |
| Expense Reports (9) | `expense.*` |
| Inventory Reports (10) | `inventory.*` |
| Site Transfer Reports (10) | `transfer.*` |
| FD & BG Reports (6) | `fdbg.*` |
| Roznamcha Reports (5) | `roznamcha.*` |
| Full Reports (59) | `full.*` (party wali do reports me `party` zaroori, website jaisa) |
| Salary Reports S01–CTC03 (10) | `salary.*` |
| Category Kharch Report | `category-kharch` |
| Material Rates · Low Stock Alert · Stock Table | `insights.material-rates`, `insights.low-stock`, `insights.stock-table` |
| Wallet ledger · Staff ledger | `wallet-ledger` (`wallet` zaroori), `staff-ledger` (`staff` zaroori) |
| Owner Alerts · Audit Trail | `owner-alerts`, `audit-trail` (phone se hua badlav = "App se") |
| Detailed Reports ke baaki 7 tab | `register.other-expenses`, `register.roznamcha`, `register.salary-payments`, `register.p2-deals`, `register.loans`, `register.fd-bg`, `register.inventory-transactions` |
| Audit (CA) | `audit-book` (5.0 me hi tha) |

Saath me (menu ki report screens jo bachi thi): Quick Reports (26, `quick.*`), WP Reports (13, `wp.*`; R1–R3 me kam se kam ek site zaroori),
Rate Intelligence (`market-rates`), Reports Hub (`reports-hub`).

Kaise bani: har report website ka hi pata padhti hai, usi aadmi ke sign-in se. Tiles / tables / footers wahi config se jo website ki screen use karti hai
(website ki report config seedhe padhi jaati hai, dobara likhi nahi). Phone kuch nahi ginta. Har report ka apna Report check (pipeline = website).
Rights website ke route ke: right nahi = `403 This report is not in your access.` Ek family (jaise Expense Reports) = book ka ek page, us par
family ki har report aur uske apne filters.

## 2. Real Stock Status: sirf chuna hua item

Items filter me ek item chuno to ab sirf wahi item dikhta hai — usi naam ka doosra item (alag id) kabhi nahi judta. Purani line jisme item id nahi hai,
sirf tab naam se judti hai jab company me us naam ka ek hi item ho. Yahi niyam Party-wise kharida maal aur uske challan / bill list par bhi.
Bina filter ke report pehle jaisi.

## 3. App look — har page par

Har page ke hissa 4 me teen tasveerein: website (laptop), website (phone), aur **App look** (`guide-5/looks/<page>.jpg`). App look batata hai ki
"धर्म" app me woh page kaisa dikhe: 4.2 ka roop (Light, frosted glass, tone rang, Noto Sans), upar lage filter, tiles, table ki lines card ki tarah,
Excel / PDF / Report check. Tasveer test company ke asli pipeline jawab se bani hai — namoona hai, bana hua app nahi. Masters ke page par list +
"Naya jodo" panel. Ek bhi page ki App look na ho to guide download mana (503) hoti hai.
