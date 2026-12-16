# 14 — 5.1.0 me kya badla (5.0.1 se)

Owner 14 Dec 2026: **"Phle 50 report ka pipeline bana lo, baaki ka record rakhna, baad me bhejenge."**
Koi number, koi report ka jawab, koi pata nahi badla. Sirf yeh badla ki phone ko **kaunsi** reports bheji jaati hain.

## 1. Catalog = pehli 50 reports

- `GET /api/owner-app/v1/catalog` ke `groups` me ab sirf **50 reports** (aur unke levels, jaise `current-status.entries`, `company-insights.drill`).
  Pehle 215 + levels the. Poori suchi aur kram: `REPORTS-50.md`.
- In 50 me Home ki saari 28 reports (35 lines) hain, `home` bilkul wahi hai.
- `more` ("Aur reports") = 50 me se jo Home par nahi (23).
- Baaki 137 bani hui reports **baad me**: unka pata (`GET /reports/{id}`) chalta rahega, par catalog me nahi aati. App inhe na dikhaye,
  aur pehle se save ki hui purani suchi se bhi inhe hata de. Inki suchi bhi `REPORTS-50.md` me hai.
- Catalog ka jawab ~800 KB se ~220 KB hua.

## 2. "दिखाओ" — ek report ke doosre roop

- 50 me se 12 reports ke paas doosre roop hain (kul 28). Woh is report ke catalog entry me `dikhao` me aate hain, 50 me nahi gine jaate.
- `dikhao` = list, har item ek poori report entry (catalog jaisi): `id`, `name`, `about`, `filters`, `files`, `levels`, `available`.
  Sirf woh roop aate hain jo is vyakti ke haq me hain. Khaali list = koi doosra roop nahi.
- App: report ke upar ek **"दिखाओ"** chunaav. Pehla vikalp = report khud (uska apna `name`), phir `dikhao` ke roop usi kram me.
  Roop chunne par `GET /reports/{roop ka id}` kholo, us roop ke apne `filters` ke saath. Jo filter dono me same `key` se hai
  (jaise `date_from`, `date_to`, `sites`), uska chuna hua maan saath le jao; baaki roop ke default.
- Misaal: Payments Analysis → Payment Summary · Payments by Bank · Payments by Party Type · Due vs Paid · Recent Payments · Payment History.
  Total Expense Summary → Site-wise, Category, Monthly Trend, Cash vs Accrual, Top Expenses, Party-wise, Verification Status, Daily.

## 3. Check everything

- `GET /check` ab sirf 50 reports aur unke `dikhao` roop jaanchta hai (har report ke levels uske andar). Pehle 215 the, isliye ab jaldi khatm hota hai.
- Jawab ka dhaancha wahi: `ok`, `reports`, `nothing_to_compare`, `nothing_to_pick`. Naya: `nothing_to_check` = `true` jab 50 me se koi bhi report
  is vyakti ke haq me nahi (tab `reports` khaali aur `ok` false); app "Aapke liye abhi koi report nahi" dikhaye, "OK nahi" nahi.

## App me kya karna hai

1. Guide version `5.1.0` (`GET /version` ka `guide_version`).
2. All Reports / Aur reports: catalog se hi suchi banao (ab 50). Purani save ki hui suchi mat dikhao.
3. Har report par `dikhao` khaali na ho to "दिखाओ" chunaav dikhao (upar §2).
4. Baaki kuch nahi badla: Home, Checking, Create, Masters, Universal Report, files, PIN, look.
