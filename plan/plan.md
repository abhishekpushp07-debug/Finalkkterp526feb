# SitePe "Pakka Saboot": an ERP that proves it is right, and one phone for many companies

A safety net of automatic checks that proves every rupee, every company wall and every rule of the SitePe ERP before anything goes live, without changing how the website works today.
It also fixes the one live fault found in the test audit and adds "one phone, many companies" to the "धर्म" app guide. Each money rule that today lives in several places (bill pricing, paise rounding) moves to one home on the server, in small pockets that are proven not to change anything else. The full findings are in `/app/plan/architecture-audit.md`.

## Who it's for
- **Owner:** before every publish, gets one plain pass / fail line and an updated 20-level score. Nothing changes in daily work on the website.
- **Testing team:** gets checks that cannot show green while something is broken, skipped or never run.
- **App agent:** gets new guide pages for using several companies on one phone.
- **Every future change** (website fixes and App Phases 2–8): is checked by the same safety net, so a mistake is caught before it goes live.

## Core features and experience

### A. The live fault is fixed first
- The phone's **"Check everything"** says OK again.
- The 8 reports that need a pick first (Party Ledger, Transaction Summary, People Transactions, WP R1/R2/R3, Wallet Ledger, Staff Ledger) are checked with a sample pick instead of being counted as errors.

### B. Money guards: hand-worked rupee examples that must match exactly
- **Bill and challan maths:**
  - quantity × rate
  - GST at 5, 12, 18 and 28%
  - discount
  - transport / loading charges
  - grand total
  - paise rounding (half-up)
- **Stock:**
  - stock never goes below zero; the refusal leaves stock, ledger and history unchanged
  - stock value is right
  - the exact item picked, never a same-name item
- **Salary:** net pay = earnings − deductions, matching a worked example.
- **Proof:** each guard is proven by deliberately planting the matching mistake in a throwaway copy. The guard must turn red.

### C. Company and site walls
- **Companies:** using two test companies (ST7301, WA2606), every list, report, export, search and phone pipeline answer is checked. A company never receives another company's rows.
- **Sites:** a site-limited person never receives another site's rows.
- **Where code changes:** only at a spot where a leak is actually found.

### D. Real bugs found by the checks
- **How a real fault is fixed:**
  - in its own small pocket
  - with a check that fails before the fix and passes after
  - then reported to the owner in plain words
- **First to be examined:** the money cross-checks that fail today:
  - TDS register vs CA book
  - payment TDS vs CA book
  - salary TDS vs CA book
  - party dues
  - the lock proof
- **Business rules:** what is allowed and how money is counted are never changed without the owner.

### E. Pre-publish gate
- **One run of about 20 minutes** on a throwaway copy of the preview data, before every publish.
- **The result is one honest line,** for example "Gate: 1,240 passed · 0 failed · 0 skipped". It never says "100%" while anything was skipped or not run.
- **Red means "do not publish"**, with the failing check, what it means, and the fix pocket.

### F. An honest test suite
- **Problems show up as failures:**
  - check scripts end in failure when they find a problem
  - checks that can never fail are corrected
  - checks that skip themselves when the rule breaks are corrected
  - checks that accept "allowed or denied" both as fine are corrected
  - each refusal check also proves that nothing was written
- **Dead tests:**
  - the 1,852 tests that never run are rewritten on the two test companies, or removed;
  - the removed ones are listed, and git keeps their history (AGENTS.md: dead code is deleted, never parked).
- **Dates:** fixed dates that have become wrong ("tomorrow = 13 Dec") become dates counted from today.

### G. Independent report figures (Phase 2)
- A test company is built with entries whose results are worked out by hand, for the 15 key reports:
  - stock value, party ledger, outstanding, salary, profit
  - bank book, cash day book, TDS register, P2, loans
  - and others
- Report checks compare with these fixed numbers, not only "phone = website".

### H. One phone, many companies (Phase 2)
- **Today:**
  - the website already allows many companies (company sign-up, each with its own code);
  - the phone app holds exactly one company per phone.
- **New:**
  - the same phone can be linked to several companies, each with its own Link code;
  - one PIN entry opens them;
  - when more than one company is linked, a company picker appears after the PIN;
  - the owner can switch company from the top of Home;
  - Unlink and Emergency Lock work per company.
- **Unchanged:**
  - Darshan stays secret: no company name before the PIN;
  - company sign-up inside the app stays where it is already planned (the Play Store part of the app plan); a company made there joins the same phone.

### I. One home for each rule (architecture clean-up, from the audit)

**Owner's Rule 1 (2026-12-13, over-rides this section): his business logic is never touched.** So the money items below are
**proved and listed, never changed**:
- **Bill and challan pricing:** worked out in three places (screen, phone copy, server check that only adds up the parts). Now proved
  identical by hand examples + 300 bills (`backend/tests/money_guards`). The server does not work GST out from GST %: kept as is,
  pinned by a test, and listed for the owner ("Owner ke aane par").
- **Paise rounding:** seven versions (Govt receipts ₹2.345 → ₹2.34, bills → ₹2.35). Listed for the owner; nothing changed.
- **Financial year in bill numbers:** follows UTC (1 April before 5:30 am → previous year's series). Listed for the owner; nothing changed.

**Fewer paths, one meaning:**
- **Dormant switches:** 23 report-migration switches can never turn on as the code reads them. They are removed with the dormant code behind them.
- **Canary switches:** they mean two different things depending on where they are read; they get one meaning.
- **Site transfers:** reports and record history follow two different "who may see a site transfer" rules. One rule serves both. The choice between "both sites" and "either site" is shown to the owner with examples.
- **Rejected entries:** a check adds one Rejected entry to every module in a throwaway copy and proves every money report stays the same.
- **Missing figures:** one money look on screen; today a missing figure shows as ₹0.00 on some screens, "—" on others and "Unavailable" elsewhere.

**Structure, last:**
- the party ledger reader moves out of a router into its own module;
- switches that have been on for months lose their old path;
- the old sign-in rights list retires once every page is under the new rights guard.

**How each change is proven:**
- one module per pocket;
- the same answers before and after on every page, for every user;
- for any save change, the same "Jaanch" answers before and after.

**Not done:**
- a rewrite;
- splitting the shared base file that every page uses;
- a new central data guard;
- splitting the files on the code freeze list.

### J. The 20-level score
The score is re-measured after every phase, with the planted-mistake results as evidence:
- Today: 38 / 100 average on test trust, about 73 / 100 for the whole website.
- Targets: about 85 after Phase 1; 95 after Phase 3.

## User flow
1. **Daily work:** the owner and staff use the website exactly as today. Nothing new to learn.
2. **Before a publish:**
   1. the gate runs on a throwaway copy;
   2. the owner sees one line: passed / failed / skipped;
   3. green → the owner publishes; red → the failing check is explained in plain words, fixed in its own pocket, and the gate runs again.
3. **When a check finds a real money fault:** it is fixed with before/after proof, and the owner reads a short note: what was wrong, which entries it touched, what changed.
4. **Phone owner with two companies (Phase 2):**
   1. link the phone from Settings → Android app of each company;
   2. open the app, enter the PIN, pick the company;
   3. use Home; switch company from the top at any time.

## UI/UX feel
- **Website:** no new screens and no visual change. Results appear as short plain-language lines (Hinglish) in chat and in the score file.
- **Phone (guide pages):** the company picker follows the existing "धर्म" look (Light / Dark, frosted glass): a short list of company names, shown only after a correct PIN.

## Implementation phases

**Phase 1 (MVP, built now): proof and safety core**
1. Fix the phone's "Check everything" (section A).
2. A safe, separate test home: one throwaway copy at a time, never the real or live data.
3. Money guards: bill and challan maths, rounding, stock floor, stock value, exact item, salary net pay.
4. Company and site walls across every list, report, export and phone pipeline answer.
5. Examine the failing money cross-checks; fix real bugs in their own pockets.
6. Honest checks: failures show as failures in everything the gate uses.
7. The pre-publish gate, and the 20-level score measured again.
8. Proof of today's behaviour where rules are duplicated:
   - the shared pricing examples (screen and server)
   - rounding edge cases
   - the 1 April number series
   - site-transfer visibility
   - the Rejected-entry check across every money report
9. (Rule 1) No change to pricing, rounding or the financial year: they are proved, pinned and listed for the owner.

Phase 1 is done when:
- all 16 planted mistakes from the audit are caught;
- pricing (screen = phone = server) is proved by hand examples and planted mistakes;
- the gate runs in about 20 minutes;
- the live fault is gone.

**Phase 2: deeper proof and many companies on the phone**
- Independent report figures for the 15 key reports (section G).
- Every refusal check proves that nothing was written.
- Night jobs checked with a pretend clock, without starting any real night job:
  - the 1 February 2027 salary auto-run (January Daily-staff slips from January attendance)
  - morning mails
  - night backups
- The 180 dead test files rewritten or removed (with a list). The 421 failing tests brought in line with today's rules, or turned into bug fixes when the rule is right and the code is wrong.
- One phone, many companies: phone pipeline plus guide pages, delivered as Guide 5.1 through the existing download.
- Fewer paths, one meaning (section I):
  - dormant report switches removed;
  - one meaning for canary switches;
  - one site-transfer visibility rule;
  - the party ledger reader moved out of the router;
  - the bill "audit" flag confirmed as a server rule or a deliberate choice;
  - one money look on screen;
  - dead page code removed.

**Phase 3: screens, lightness and a steady watch**
- Screen checks for the 10 key website screens: sign-in, bill, challan, payment, Checking, Home reports, Real Stock Status, salary, Settings → Android app, Universal Report.
- A monthly planted-mistake run, so the safety net itself is proven to still work.
- **Lightness and speed:** measure, then remove only weight that is proven unused, with no change in behaviour.
- **Structure:**
  - switches that have been on for months lose their old path (one module per pocket);
  - the old rights list retires;
  - the very large files not on the freeze list are split by screen or entry type, as pure moves with identical answers.
- **Owner's list:** the seven overlapping report menus and the switched-off "site-transfer bill" fixes are listed with what each would change, for the owner to keep or remove.
- **Server health:**
  - database open-files limit (today about 900 of 1,024 are in use)
  - disk room (today 96% full)
  - platform support is requested where needed.

## Assumptions
- **The website stays as it is:** its behaviour, rules, calculations and screens. Only the live fault and real bugs found by the checks are fixed.
- **Company walls are proven by checks, not by a new central guard.** A guard would rewrite every module at the last phase. The walls are proven by checks on every list and report, and a spot is fixed only where a leak is found.
- **Real bugs** are fixed in their own pocket with before/after proof and reported afterwards. A change to a business rule waits for the owner.
- **Dead code and dead tests are deleted, not parked** (AGENTS.md rule 7): each removal is listed, and git keeps the history. Anything a user can open (a screen, a report, a menu) that looks duplicated is only listed for the owner and is removed only after his yes.
- **Code freeze list:** modules on it are not split or restructured unless the owner lifts the freeze. Fixes inside them still follow "one pocket, same answers".
- **No rewrite, no microservices, no new central data layer:** the shared base file is touched only for the India-time financial year and, later, to retire the old rights list.
- **Throwaway copies only:**
  - all checks run on a throwaway copy of the preview data, one copy at a time (the server has 8 GB);
  - real data, the live website and night jobs are never touched;
  - no paid service is used.
- **Publishing:** the owner remains the only one who publishes. A red gate is advice not to publish, not a lock on the button.
- **Many companies:** the website already supports many companies. The phone gets many companies per phone in Phase 2. Company creation inside the app stays as already planned in the app plan.
- **The approved app plan stands:** it is kept unchanged in `/app/plan/plan-guide-5.0.md`, and this plan adds to it. The website Phase 2 plan in `/app/plan/plan-website-phase2.md` also still stands: Live checks after 2 January and on 1 February 2027.
- **Store readiness** in the app's own 20 parameters stays gated by the app plan and is not raised by this work.
