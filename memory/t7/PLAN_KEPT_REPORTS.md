# T7 — भारी reports: पहले से तैयार जवाब + background में Export और Check everything

Owner 2026-12-14: "सबसे main 50 reports, priority order, 5 phase × 30 pocket। सारे reports मत करने लगना।"

## पहले से जो है (इसी पर बनेगा, नया नहीं बनाना)
- `cache.py` kept copy: company के save-revision से बंधी (कोई भी save = नई revision, पुराना जवाब कभी नहीं), memory + Redis (सिर्फ figures)। अभी ~6 reports।
- `prewarm.py`: save के बाद Home, Dues Book, Company Analysis background में फिर से तैयार।
- `speed_rollout.py`: SHADOW → CANARY → ENABLED (3 दिन + 200 check + 0 फ़र्क), एक भी फ़र्क = तुरंत बंद।
- `universal_book/store.py`: Universal Report background job + kept parts (gzip) + PDF/Excel kept book से।
- `fair_share.py`: एक company का भारी काम दूसरों को न रोके।

## कमियाँ (naapi gayi, preview, ST7301 owner)
- Company की **कोई भी** save से सारे kept copies बेकार → बड़ी company में बचत लगभग शून्य।
- सिर्फ ~6 reports kept; memory में 500 entries की सीमा; TTL 1–5 मिनट।
- Export (`/api/export/report`, Audit/CA/Dues files) request के अंदर बनते हैं।
- Check everything 215 reports एक request में: 26–37 सेकंड।
- बहुत बड़े जवाब, gzip नहीं: checking/pending 4.6 MB, document-aging 3 MB, approval-workflow 2.2 MB, cash-vs-accrual 2.1 MB, money-snapshot 1.8 MB, ~15 reports ~1 MB।
- Preview data छोटा है (पूरी DB में ~1.4k bills)। असली company (सालों का data) में ये reports कई गुना धीमी होंगी।

## 50 reports — priority order
(पहले = सबसे ज़्यादा खुलती + कई screens इसी पर + सबसे भारी)

### A. साझा engines (बाकी screens इन्हीं से बनती हैं)
1. Current Status card (`/dashboard/company-report/current_status_v1`) — Home/Status; Site P&L, Site Performance इसी से
2. Company Insights (`/simple-reports/company/detailed-analysis`) — 509 ms cold, 9 cards
3. Total Party Dues — 311 ms, 328 KB, 3 levels + Insights
4. Dues & Advance Book — 369 ms, 314 KB
5. Company Money Summary (Q16) — 272 ms, 449 KB
6. Sites Money Snapshot — 295 ms, 1.8 MB
7. Party-wise aggregate (Insights → parties) — 339 ms, 425 KB
8. Site parties (concurrent) — 299 ms, 427 KB
9. Site Trade Dues (Q09) — 488 KB
10. Outstanding Payables / Receivables

### B. Books
11. Universal Report (पाँचों books)
12. Audit Book
13. CA Book (master + Tally)
14. Bank Book — 1 MB / bank
15. Cash Day Book
16. Wallet (Roznamcha) ledger
17. Party / Individual ledger
18. Staff ledger (salary)
19. TDS Register
20. Stock ledger

### C. Payments, Bills, Challans, P2, Wallet, Labour
21. Payments register
22. Payments analysis family (summary / by party type / by bank / payment history — एक ही 1 MB source)
23. Bills register
24. Bills analysis
25. Supplier due summary / supplier analysis — 682 KB
26. Suppliers unchecked — 1 MB
27. Challans register
28. Receipts register
29. P2 Deal Summary
30. P2 Pending
31. P2 Receipts
32. P2 Party Statement
33. P2 Commission Cost
34. Wallet balances
35. Wallet site / staff / pending expenses
36. Wallet transfers summary
37. Labour register entries — 1.3 MB
38. Labour contractor report
39. Labour month
40. Subcontract report

### D. Company status + Insights के बाकी
41. Cash flow (quick + full) — 1.2 MB
42. Where money went — 1 MB
43. Gross / Net profit
44. Expense family engine (by site / party / category / daily / summary / monthly — ~1 MB each)
45. Site-wise P&L / Site performance / Projects overview
46. Approval Workflow — 2.2 MB
47. Checking pending — 4.6 MB
48. Document Aging + Exception report — 3 MB + 2 MB
49. Stock valuation + Real Stock Status
50. Owner Alerts + KPI dashboard

## हर pocket का नियम
- कोई हिसाब, कोई saved record, कोई इतिहास नहीं बदलेगा। Kept जवाब = ताज़ा जवाब, पैसे-पैसे तक (shadow check साबित करेगा)।
- हर नई चीज़ switch के पीछे: पहले SHADOW, फिर CANARY, फिर ENABLED; एक फ़र्क = अपने आप बंद।
- Rights: जिसे जो नहीं दिखता, उसे किसी और का kept जवाब कभी नहीं मिलेगा (key में role / sites / user)।
- Writes सिर्फ ST7301 / WA2606; बड़ी नकली company सिर्फ scratch DB (27018) में; hard delete नहीं; cron 2 Jan 2027 से पहले नहीं।
- Function < 50 lines, file नहीं बढ़ेगी, lint नहीं बढ़ेगा।

## Phase 1 — नींव (30 pockets): नापना + kept-copy engine v2 + background job engine
1. 50 reports का baseline: time, size, DB queries (ST7301, WA2606)
2. Scratch DB में बड़ी नकली company: 2 साल का data (bills, payments, challans, wallet, labour, P2), disk की सीमा में
3. बड़ी company पर baseline: time, size, memory हर report
4. Query counter: हर report कितनी queries / कितने documents पढ़ती है
5. Read-set recorder: जवाब बनाते समय कौन-कौन सी collections पढ़ी गईं (अपने आप, journal से)
6. Area revision: हर save सिर्फ अपनी छुई collections की revision बढ़ाए (shadow में, अभी कोई report इस्तेमाल नहीं करती)
7. Proof: हर save रास्ते (नया, edit, reverse, reject, opening, import) पर area revision बढ़ती है
8. Kept key v2: company + report + filters + rights (role, sites, user जहाँ ज़रूरी) + उसकी read-set की area revisions
9. Rights test: दो अलग roles को कभी एक-दूसरे का kept जवाब न मिले
10. Kept store: Mongo में gzip + memory में size वाली सीमा (MB); delete नहीं, पुरानी जगह पर नया लिखना
11. एक ही server बनाए (Mongo lease): 10 लोग एक साथ खोलें तो जवाब एक बार बने
12. बनाते समय save आ जाए तो रखना नहीं (मौजूदा guard को area revision पर)
13. Shadow compare हर report का: idle server पर 1 in 10 बार ताज़ा बनाकर पैसे-पैसे तक मिलान
14. हर report का अपना switch + gate (3 दिन, 200 check, 0 फ़र्क) + फ़र्क पर अपने आप बंद
15. Switch API + log (super admin; website पर नई screen नहीं)
16. Prewarm v2: save के बाद पिछले 20 मिनट में खुली reports, जिनकी read-set छुई गई, background में फिर तैयार
17. Background का fair share: company 1, server N, server busy हो तो रुको
18. Background job engine (Universal Book store के ढंग से): job, steps, progress %, kept result, 20 मिनट पर फिर से शुरू
19. Job contract (जोड़ा गया, पुराना नहीं बदला): start / status / result / file
20. Export engine: CSV / Excel / PDF kept जवाब से (दोबारा हिसाब नहीं)
21. बड़े JSON जवाब पर gzip (32 KB से ऊपर) — तुरंत बचत
22. बहुत बड़ी tables के लिए paging (limit / offset / total) — सिर्फ जोड़ा गया, default वैसा ही
23. Memory guard: बहुत बड़ा जवाब → job के रास्ते
24. 8 सेकंड से लंबा inline जवाब → "तैयार हो रहा है" job (जोड़ा गया)
25. Metrics: हर report hit / miss / बनाने का समय / queue लंबाई
26. Alerts: miss rate, queue, shadow फ़र्क
27. Load test harness (सिर्फ preview / scratch): 100 → 1,000 users
28. Engine के unit tests (keys, rights, revisions, single build)
29. Docs: engine के नियम memory + guide में
30. Phase gate: testing_agent + owner की हाँ

## Phase 2 — साझा engines 1–10 (30 pockets = हर report के 3)
हर report पर: (a) kept copy v2 जोड़ना, (b) prewarm v2 में जोड़ना, (c) shadow check + gate पार।
1–3 Current Status · 4–6 Company Insights · 7–9 Total Party Dues · 10–12 Dues & Advance Book · 13–15 Money Summary ·
16–18 Sites Money Snapshot · 19–21 Party-wise aggregate · 22–24 Site parties · 25–27 Site Trade Dues · 28–30 Outstanding

## Phase 3 — Books 11–20 (30 pockets = हर book के 3)
हर book पर: (a) period वाला kept जवाब (बंद महीने लंबे समय तक), (b) export background job से kept book पर, (c) shadow check + gate।
1–3 Universal Report (मौजूदा job पर area revision + monthly books) · 4–6 Audit Book · 7–9 CA Book + Tally · 10–12 Bank Book ·
13–15 Cash Day Book · 16–18 Wallet ledger · 19–21 Party ledger · 22–24 Staff ledger · 25–27 TDS Register · 28–30 Stock ledger

## Phase 4 — Registers + Status / Insights 21–50 (30 pockets = हर report का 1)
हर pocket: kept copy v2 + prewarm + shadow check (family engines साझा, इसलिए एक pocket काफ़ी)।
1 Payments register · 2 Payments analysis family · 3 Bills register · 4 Bills analysis · 5 Supplier due summary ·
6 Suppliers unchecked · 7 Challans register · 8 Receipts register · 9 P2 Deal Summary · 10 P2 Pending · 11 P2 Receipts ·
12 P2 Party Statement · 13 P2 Commission · 14 Wallet balances · 15 Wallet expenses · 16 Wallet transfers ·
17 Labour entries · 18 Labour contractor report · 19 Labour month · 20 Subcontract report · 21 Cash flow ·
22 Where money went · 23 Gross / Net profit · 24 Expense family engine · 25 Site P&L / performance ·
26 Approval Workflow · 27 Checking pending · 28 Document Aging + Exception · 29 Stock valuation + Real Stock · 30 Owner Alerts + KPI

## Phase 5 — Background Check everything + सभी exports + scale का सबूत + rollout (30 pockets)
1. Check everything को job बनाना: start → progress → result (phone के लिए जोड़ा गया, पुराना `/check` वैसा ही)
2. हर report का हिस्सा अलग रखना: बीच में रुके तो वहीं से आगे
3. Job में fair share: एक company का check दूसरों को धीमा न करे
4. Row check (1st, हर 3rd, last, total) job के अंदर
5. पूरा होने पर phone पर "तैयार" (मौजूदा owner alert रास्ते से)
6. Guide में नया job contract
7–12. 50 reports के exports kept जवाब से: CSV, Excel, PDF; बड़ा file → job; progress; वही file दोबारा बनाना नहीं
13. Load test 100 users (preview)
14. Load test 1,000 users (preview / scratch)
15. सबसे धीमे 10 की जाँच और सुधार
16. Memory / CPU profile बड़ी company पर
17. Mongo indexes फिर से (हर 50 report की query IXSCAN)
18. 1 लाख users का test plan (अलग environment; खर्च होगा → owner की हाँ के बाद)
19–24. Rollout: preview में हर report SHADOW → CANARY → ENABLED; owner की हाँ पर production; रोज़ फ़र्क की रिपोर्ट
25. Rollback drill: switch बंद = पुराना रास्ता, एक मिनट में
26. Monitoring dashboard (metrics API)
27. Docs + PRD + guide
28. testing_agent पूरा
29. Owner sign-off
30. Handoff

## जहाँ owner की हाँ चाहिए (उसी pocket पर पूछेंगे)
- Website पर export / Check के लिए छोटा "तैयार हो रहा है → download" संदेश (website freeze है)
- Redis का खर्च, अगर memory + Mongo काफ़ी न हो
- 1 लाख users का असली load test (अलग environment = खर्च)
- Production पर हर switch ENABLED करना
