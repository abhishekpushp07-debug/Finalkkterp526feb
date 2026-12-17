# 18-CHANGES-5.5 — Aur kaam ki reports (30)

Guide **5.5.0** (`GET /version` → `guide_version`), book `guide-5/DHARM-GUIDE-5.5.pdf`. Owner 17 Dec 2026: App Agent ki pasand ki 30 reports
("Baad me" ki suchi se) phone ko. **Pehli 75 reports, Home ki 35 lines, `more` (23) — kuch nahi badla.** Saare aankde website se, company-wise.

## 1. Kahan aati hain

- `GET /catalog` → `naye.groups`: pehle wahi 7 group (Important + 6), phir **6 naye group**. Har group par naya field **`box`**:
  `"Naye reports"` (pehle 7) ya **`"Aur kaam ki reports"`** (naye 6). Jo app `naye.groups` dikhata hai, woh inhe bina code badle dikhata hai;
  chahe to jahan `box` badle wahan naya sirlekh "Aur kaam ki reports" dikhaye (Home par alag khaana).
- `naye.story` wahi (Important, 2nd story). Naye 6 group story nahi hain.
- `GET /catalog` → `groups` (All reports): ab **105** top reports (50 + 25 + 30), har ek apne website group me, levels aur `dikhao` ke saath.
- Sirf wahi report aati hai jiska haq is vyakti ko website par hai (wahi niyam: Owner / Super Admin sab; baaki ko report ke rights me se koi ek).
  Haq na ho to group hi nahi aata; ek bhi na ho to `naye.groups` me yeh 6 nahi.

## 2. Ye 30 (kram wahi jo `naye.groups` me)

| # | Group | Report | id | Website ka haq | दिखाओ (doosre roop) |
|---:|---|---|---|---|---|
| 76 | Party aur paisa | Party Transactions | `quick.people.transactions` | `reports.simple_reports.view` | — |
| 77 | Party aur paisa | Roznamcha Register | `register.roznamcha` | `reports.detailed_reports.view` | — |
| 78 | Party aur paisa | Category Kharch Report | `category-kharch` | `finance.expense.view` | — |
| 79 | Party aur paisa | Other Expenses (Total Expense) | `register.other-expenses` | `reports.detailed_reports.view` | — |
| 80 | Party aur paisa | P2 Deals Register | `register.p2-deals` | `reports.detailed_reports.view` | — |
| 81 | Party aur paisa | FD & BG Register | `register.fd-bg` | `reports.detailed_reports.view` | — |
| 82 | Staff aur salary | Staff Salary Ledger | `salary.staff-ledger-summary` | `finance.salary.view` | — |
| 83 | Staff aur salary | Staff Salary & Advance | `quick.people.staff-advance` | `reports.simple_reports.view` | — |
| 84 | Staff aur salary | Site-wise CTC | `salary.ctc-site-wise` | `finance.salary.view` | `salary.ctc-month-wise`, `salary.ctc-period-wise` |
| 85 | Staff aur salary | Site-wise PC | `pc.site-wise` | `finance.pc.view` | `pc.officer-wise`, `pc.summary` |
| 86 | Site aur Checking | Site Unchecked Control | `quick.sites.unchecked-control` | `reports.simple_reports.view` | — |
| 87 | Site aur Checking | Site Material Summary | `quick.sites.material-summary` | `reports.simple_reports.view` | — |
| 88 | Site aur Checking | Checking Status | `full.operations.checking-status` | `reports.operations.view` | — |
| 89 | Site aur Checking | Audit Trail | `audit-trail` | `operations.audit_logs.view` | `full.operations.audit-trail` |
| 90 | Site aur Checking | User Activity | `full.operations.user-activity` | `reports.operations.view` | — |
| 91 | Supplier aur rate | Supplier Item Spend | `quick.suppliers.item-spend` | `reports.simple_reports.view` | — |
| 92 | Supplier aur rate | Rate Comparison | `full.parties.rate-comparison` | `reports.parties.view` | — |
| 93 | Supplier aur rate | Rate Intelligence | `market-rates` | `operations.market.view` | — |
| 94 | Supplier aur rate | Credit Analysis | `full.parties.credit-analysis` | `reports.parties.view` | — |
| 95 | Supplier aur rate | Subcontractor Analysis | `full.parties.subcontractor-analysis` | `reports.parties.view` | — |
| 96 | Supplier aur rate | Labour Contractor Analysis | `full.parties.labour-contractor-analysis` | `reports.parties.view` | — |
| 97 | Stock | Inventory Transactions Register | `register.inventory-transactions` | `reports.detailed_reports.view` | — |
| 98 | Stock | Stock Movement | `inventory.movement` | `reports.inventory_reports.view` | `full.inventory.movement-summary` |
| 99 | Stock | Site-wise Distribution | `inventory.by-site` | `reports.inventory_reports.view` | — |
| 100 | Stock | Rate History | `inventory.rate-history` | `reports.inventory_reports.view` | — |
| 101 | Stock | Consumption Analysis | `inventory.consumption` | `reports.inventory_reports.view` | `full.inventory.consumption-analysis` |
| 102 | Stock | Dead Stock | `inventory.dead-stock` | `reports.inventory_reports.view` | `full.inventory.dead-stock` |
| 103 | Stock | Delayed Receipts | `transfer.delayed-receipts` | `reports.site_transfer_reports.view` | — |
| 104 | Kaam ki pragati | Progress Tracking | `full.projects.progress-tracking` | `reports.projects.view` | — |
| 105 | Kaam ki pragati | Daily Progress | `full.projects.daily-progress` | `reports.projects.view` | — |

Naye दिखाओ roop (ginti me nahi, apne id par khulte hain): Site-wise CTC → Month-wise / Period-wise CTC; Site-wise PC → Officer-wise PC, PC Summary;
Audit Trail → Full Reports ka Audit Trail; Stock Movement / Consumption Analysis / Dead Stock → Full Reports ke wahi roop.

## 3. Niyam jo app ko maanne hain

- **Party Transactions** (`quick.people.transactions`): `either: ["party_types", "parties"]` — inme se ek chuno, tabhi report khulti hai;
  bina chune `400` ("Party Type ya Parties: choose first …"). App pehle chunne ka box dikhaye (website bhi pehle yahi maangti hai).
- **Excel / PDF**: sab 30 aur unke roop par `files: ["excel", "pdf"]` (seedha `GET /reports/{id}/files/{fmt}` ya background `POST /jobs/files/...`).
  10,000 se zyada lines (jaise bina tareekh ka Audit Trail) = `409` "Tareekh ya site chhoti karke dobara" — app wahi sandesh dikhaye.
- **Check everything** (`POST /jobs/check`): ab sab 105 aur unke roop (jo is vyakti ke haq me). `done` / `total` wahi.
- Har report ka jawab, filters, pages, levels: pehle jaisa dhaancha (`01-PIPELINE.md`); har naye report ka asli namoona `samples/aur/<id>.json`
  (test company, pages wali table `limit=3`, saare tiles aur har table ka Total; Party Transactions `party_types=supplier` ke saath).

## 4. Website se milaan (release se pehle, preview)

Har report: khuli (`200`), apni Report check (`GET /check/{id}`), aur ST7301 par Excel + PDF.

| Company · role | Haq me | Check OK | Milane ko kuch nahi (0 = 0) | Haq nahi (403, catalog me nahi) | Galat |
|---|---:|---:|---:|---:|---:|
| ST7301 · Owner (+ files) | 38 | 33 | 5 | 0 | 0 (Audit Trail file = 409 by design) |
| WA2606 · Owner | 38 | 28 | 10 | 0 | 0 |
| WA2606 · Checker | 1 | 1 | 0 | 37 | 0 |
| FU1750 · Owner | 38 | 28 | 10 | 0 | 0 |
| JO2026 · Owner | 38 | 19 | 19 | 0 | 0 |
| JO2026 · Accountant | 32 | 18 | 14 | 6 | 0 |
| JO2026 · Supervisor | 28 | 14 | 14 | 10 | 0 |

(38 = 30 reports + 8 दिखाओ roop.)

## 5. App me kya karna hai

1. Kuch zaroori nahi: `naye.groups` jaisa hai waisa dikhao to 30 apne-aap aa jaati hain (Home ke Naye reports khaane, All reports, Check everything).
2. Achha ho: `box` badalne par naya sirlekh "Aur kaam ki reports"; Party Transactions par pehle Party type / Party chunne ka box.
3. Har report ki jaanch: aankde (Report check), filter, page, files, aur teeno role (Owner, staff, site-limited).

## 6. 5.5.1 badlav (18 Dec 2026: App Agent ki W-44 / W-47, review ke baad)

`GET /version` → `guide_version: "5.5.1"`; book wahi `guide-5/DHARM-GUIDE-5.5.pdf`. **App me code badalna zaroori nahi** — sab catalog / report jawab se aata hai.

1. **W-44 · Category Kharch ki lines** (`category-kharch`, tables `entries` aur `payments`): har line ka `_open` ab phone ki apni jagah hai, website ka page-pata nahi.
   - Daily Kharch line: `{"entry": {"module": "expenses", "id": …}, "path": "/entries/expenses/{id}"}` — poori entry (jaise baaki registers).
   - Wallet Spend / Payment line: `{"report": "wallet-ledger", "params": {"wallet": …, "date_from": din, "date_to": din}}` — wahi wallet ka ledger, us din ka (website bhi wahi kholti hai).
   - App ne jo lines "dabti nahi" ki thin, unhe ab phir dabne do: `_open` me `entry` ya `report` hai to khol do.
2. **W-47 · Ek jaise do chip:** jis दिखाओ roop ka naam report jaisa hi tha, uske naam ke saath website ka khaana: `full.operations.audit-trail` = **"Audit Trail (Full Reports)"**,
   `full.inventory.movement-summary` = "Stock Movement (Full Reports)", `full.inventory.consumption-analysis` = "Consumption Analysis (Full Reports)",
   `full.inventory.dead-stock` = "Dead Stock (Full Reports)". Roop hataya nahi (website par yeh alag page hai, alag aankde).
3. **`form_of`** (R-BUG-610): har दिखाओ roop ki line (catalog `groups`, `more`, `dikhao`) par naya field `form_of` = kis report ka roop. Akela dikhe (report ka haq nahi) tab bhi app bata sake "… ka roop".
4. **Full Reports ke filter** (R-BUG-611 / 612): ab sirf wahi box aata hai jo website report sach me padhti hai. Pehle Site / From / Period bhi aate the, par website unhe chhod deti thi
   (Site chuno to bhi poori company ke aankde) — ab woh box hi nahi. Website ke **"as on"** report (`as_of`) sirf To padhte hain. **Aankde kisi ke nahi badle.**

| id | Report | Kahan | Ab box | Hata |
|---|---|---|---|---|
| `full.operations.approval-workflow` | Approval Workflow | #49 | Site, To | Period, From |
| `full.operations.document-aging` | Document Aging | दिखाओ of `full.operations.approval-workflow` | Site, To | Period, From |
| `full.projects.site-performance` | Site Performance | #51 | Period, From, To | Site |
| `full.projects.overview` | Project Overview | दिखाओ of `full.projects.site-performance` | — (koi nahi) | Period, Site, From, To |
| `full.financial.bank-reconciliation` | Bank Reconciliation | #61 | Period, From, To | Site |
| `full.projects.cost-analysis` | Cost Analysis | #62 | Period, From, To | Site |
| `full.projects.material-consumption-vs-budget` | Material vs Budget | #63 | To | Period, Site, From |
| `full.parties.supplier-analysis` | Supplier Analysis | #71 | Period, From, To | Site |
| `full.parties.credit-analysis` | Credit Analysis | #94 | Site, To | Period, From |
| `full.parties.subcontractor-analysis` | Subcontractor Analysis | #95 | Period, From, To | Site |
| `full.parties.labour-contractor-analysis` | Labour Contractor Analysis | #96 | Period, From, To | Site |
| `full.projects.progress-tracking` | Progress Tracking | #104 | To | Period, Site, From |
| `full.projects.daily-progress` | Daily Progress | #105 | To | Period, Site, From |

   Aakhri 5 (#94-#105) 5.5.0 ki aakhri build me hi theek ho gaye the; baaki 8 pehli 75 me hain (sirf box hata, report wahi). Purana link jisme hata hua box ho:
   woh box chup-chaap chhoda jaata hai (report wahi khulti hai).
5. **Check everything ka jawab** (R-BUG-602): kaam ke ant par bhi vyakti ka haq padha jaata hai; jawab tabhi dikhta hai jab dono waqt ke haq (wallet / balance samet) ab bhi hon,
   warna `status: "failed"` + wajah ("… Check everything dobara chalaiye").

6. **Category Kharch me wallet ka haq** (R-BUG-614, website aur phone dono): staff ko Wallet Spend sirf apne diye hue wallets ka dikhta hai (Factory Cash kabhi nahi),
   jaise Roznamcha Reports me. Owner / Super Admin ke aankde wahi. **Band (inactive) wallet** ki purani line bhi ab `wallet-ledger` me khulti hai (R-BUG-613).

App Agent ke liye jaanch: Category Kharch ki line dabao (entry / wallet ledger khule); upar ke 4 roop ke chip ab alag naam; 13 reports me hata box nahi dikhta aur aankde pehle jaise.
