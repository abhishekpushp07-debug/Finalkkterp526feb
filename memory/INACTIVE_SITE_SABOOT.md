# Inactive site ka saboot ("Pehle = Baad") — teen darj test (pocket 11, 2026-11-28, preview, throwaway company ST7301)

Plan section 10: three tests whose result is written down; a heavy test site made inactive with every report compared before and after; only one door changes a site's status.

## A. The three tests — real route `POST /api/site-inactive/{site}/deactivate`, site "Lock Test Site"

File `backend/tests/test_site_inactive_proof_iter302.py` (9 tests, 12 seconds, all pass; log `test_reports/pocket11/proof_tests_run5.log`). The reports are read for real; only the one thing under test is disturbed.

| # | What was done on purpose | What the app did |
|---|---|---|
| 1 | While the site was inactive, Current Status "total expense" read ₹1 more | 409 "A number moved, so Lock Test Site was kept active. Nothing was changed." Site row exactly as before (status, reason, dates, who). History got one "inactivate stopped" record naming the number. No claim left on the site. |
| 1b | One entry of the site changed (its fingerprint) while inactive | Same: stopped, site active, record in History under "Entries · …". |
| 2 | Bank Book could not be read before the change | 503 "1 report(s) could not be read, so Lock Test Site was kept active. Nothing was changed. Please try again." The site row was never written (not even its updated time); no record in History. |
| 2b | Net Profit stopped answering after the change | Site put back to active; record says "report answered 200 → 500". |
| 3 | Nothing disturbed | Site inactive; proof kept: 16 reports, 5,364 numbers, every entry kind equal, first try. Statement Excel opens. A second "make inactive" = 409 "already inactive". Reactivate: proof equal, site active. |

## B. Heavy site: "S1 Site" (352 entries of 21 kinds) made inactive and active again — `backend/tests/tools/p11_inactive_heavy_site.py` 13 / 13

Journal `test_reports/pocket11/heavy_030942.json`. This check is separate from the app's own proof.

- 330 report addresses of the app tried; **311 answer**; each read with and without the site filter = 617 readings, taken twice before, once while inactive, once after. **1,53,172 numbers compared each time.**
- While inactive: every number the same. Three things differ, all meant to: the two site counts on Company Insights (active 4 → 3, inactive 0 → 1); today's haazri list does not offer the inactive site; the log of changes has one line more.
- While inactive the site is view only: a new challan, a payment and a TDS deposit on its bill were each refused with "S1 Site site inactive hai — sirf dekhne ke liye. Nayi entry ya badlaav nahi ho sakta. Owner site ko dobara active kare to entry khulegi." An old bill of the site still opens.
- Active again: every number the same as at the start (the log of changes has two lines more). The app's own proof said Before = After both times (5,391 numbers).

## C. Only one door

- Every address of the app that can save something about a site was listed from the running app: only `POST /api/site-inactive/{site}/deactivate` and `/reactivate` change the status.
- The two old doors answer 410 ("only by the owner, from the Inactive Sites screen"): `PATCH /api/sites/{id}/status`, `PUT /api/sites/{id}/lifecycle`.
- The Sites master edit saves name / code / address but cannot carry a status (tried with status sent: stayed active).
- Not the owner (Step Checker): 403 on deactivate, reactivate and the Inactive Sites screen. Office site: never. Site name must be typed exactly.
- In the code, only `routers/site_inactive.py` writes a site's status (the test reads every backend file).
- Not a door, but they do change it as part of a bigger act: a backup restore brings back the status of the backup day (plan assumption 16), and the platform panel can delete a whole company.

## D. Found and fixed while testing

1. **Test 2 was happening for real.** Outstanding Receivables answered an error (500) in every company that holds a Govt Receipt saved from the screen (the form stores "expected amount" empty). So that page was broken there, and **no site of such a company could be made inactive** ("1 report(s) could not be read…"). Seen in ST7301 and WA2606. Fixed in `routers/outstanding.py`: an empty expected amount = the receipt's gross, as for older receipts. No existing number changed (the page showed an error before).
2. **An inactive site could still get a new entry by itself.** Opening "Income from Other Source" makes that month's "Auto: FD … monthly interest" entries. It is a read, so the inactive-site lock did not see it. Now no such entry is made on an inactive site; the missed months are made when the site is active again (`routers/other_income.py`).

## E. Seen, NOT changed (owner to decide)

- **Outstanding Receivables, Govt line:** "pending" = gross − net, so every deduction of a govt receipt (TDS, GST, retention, other) is shown as money still to come.
- **Site Profit / Site Performance** add the automatic monthly FD interest lines (worked out, not received) to Other Income, and also the real FD income. Current Status, company profit and the Bank Book leave the automatic lines out. So opening the Other Income page on a new month raises Site Profit.
- The automatic FD interest lines are made up to the maturity date even for an FD that is already closed (read from code, not tried).
- A refused status change still tells open screens to read again once (the app's general "something was saved" counter). Harmless.

## F. Left in ST7301 (nothing deleted)

- Both sites end **active**. History of Lock Test Site and S1 Site has the new records (passed and stopped ones).
- My first full reading opened the Other Income list on the FDs' monthly day, so the app made its 6 automatic FD interest lines for Nov 2026 on Lock Test Site (OI00035–OI00040). That is the app's normal behaviour; kept.
