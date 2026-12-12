# SitePe: close everything still open before the "धर्म" app is built — salary safety, the full phone pipeline, guide 4.2 (look, light and dark)

This plan closes every open salary and phone-pipeline point and puts every remaining website entry on the phone. It also finishes the app guide with a look-and-feel page in light and dark, so the App Agent can build the whole app once, from one complete guide.
After you publish, Phase 2 and Phase 3 carry everything else still pending on the roadmap, each item listed below with its decision already taken.

## Who it's for

- **The owner:** approves what is built and the app's look, and publishes.
- **Site and office staff:** make entries on the website or the phone, and do the Checking.
- **The App Agent:** the separate builder who makes the Android app "धर्म" from the guide. This project does not build the app. It builds everything the app talks to (the pipeline), proves it in the test companies, and keeps the guide complete.

## Core features and experience (Phase 1)

### A. Salary: every open point from the last review
1. **One slip per staff per month, always.**
   - These three wait for each other inside one company and month:
     - the 1st-of-month night run (2:30 AM IST);
     - the "Missing slips" button;
     - a manual Payroll Run.
   - A double slip cannot happen, even with two clicks at the same second.
   - After any of them, the Dashboard and reports know the figures changed.
2. **CA / Tally history stays.** A Salary TDS entry already sent to the CA stays in the export, with its reversal, even after that slip is cancelled or rejected.
3. **Advance recovery on automatic slips.**
   - Staff Master gets an optional "Monthly advance recovery" amount.
   - The automatic slip deducts it as a visible line, never more than the advance still pending at month end. Advances given after month end are not touched.
   - Cancelling the slip gives the recovery back to the pending advance.
   - Without an amount, automatic slips recover nothing, as today.
4. **Staff without a joining date** are counted from the month they were added. The Salary banner shows "joining date missing" for them.
5. **Small salary fixes:**
   - Employer PF / ESI come back when an edited slip gets its Basic again.
   - A new bank account typed in Staff edit is saved only when the staff form is saved.
   - "Slip banaiye" returns to the payment after the slip is made.
   - Old salary payments with no chosen account show the staff member's main account with the existing label.
6. **Account picker on payment forms:**
   - Follows the payment right, not the Party View right.
   - Shows bank, IFSC and the last 4 digits. The full number appears only in the entry's own detail, for people with View or Checking.

### B. Phone pipeline: every open review point, closed before the app is built
- **Report check you can trust:**
  - Rows are rebuilt the website's way, independently, instead of reusing the report's own mapping.
  - Deeper levels are checked too.
  - An empty comparison is never "OK".
  - The salary check works without the Detailed Reports right.
  - People-register counts match the search.
- **Checking:**
  - The Check / Flag / Reject buttons appear only for someone the website's maker-checker rule allows.
  - Opening an entry without Checking rights shows it read-only, exactly as the website does.
- **Photos:**
  - A person with only Checking rights sees an entry's photos only while checking it.
  - PDFs are counted apart from the 10-photo limit.
  - A refused 11th photo leaves no file behind.
- **Registers:**
  - The Salary Register payout filter uses the staff member's designation at the time of payment.
  - Salary slip rows open their entry.
  - The staff picker is fast.
- **Govt Receipt:** the GST shown first is the last saved receipt that had GST.
- **Jaanch:** a "checks only" switch, so the owner can turn the trial-save step off for a company and fall back to plain checks.

### C. Every remaining website entry on the phone (7 → 13 types)
- **New:**
  - Site Transfer
  - Labour entry (haazri)
  - Trip
  - Kiraya (usage)
  - Fee
  - Other Income
- **The rule behind the choice:** every register the app shows can now also be filled from the phone. Salary slips and the stock ledger stay as they are, because they come from Payroll and from challans / transfers.
- **Each works exactly like the first 7:**
  - The same boxes, warnings and rules as the website form. For example, Trip's "double fare" warning is shown with "Save anyway", like the duplicate-challan warning.
  - The app never works anything out. Kiraya's meter hours and every amount come back from Jaanch, never from the app.
  - Jaanch runs the website's own save and fully undoes it.
  - Save with a save key: one tap = one entry.
  - Photos up to 10; the entry lands in Checking as Unchecked; history says "App se".
- **Rights:**
  - The same Create rights as the website.
  - A Create-only person sees names only in every list (no rates, balances or dues). Jaanch shows only that entry's own figures.
- Edit, delete, cancel and Settings stay off the phone.

### D. Saved drafts on the phone
- A form started while online can be kept as a draft when the network drops or the person is interrupted, and sent later.
- **Kept:** only the typed values and the names of what was picked. No lists, balances or photos; photos are added after Save, as now.
- **Locked** with the phone's secure key store; at most 20.
- **Deleted:**
  - after 7 days;
  - at once on Save;
  - on Unlink;
  - on Emergency Lock;
  - never shown on Darshan or without the PIN.
- **No double entries:**
  - A draft keeps its save key, and Jaanch must run again before Save.
  - The server remembers each save key for at least 30 days, so a draft re-sent days later after a lost answer still gives the same one entry.

### E. Guide 4.2: look and feel, light and dark
- **Two finished themes, the same layout.**
  - The app's Settings hold a **Light / Dark switch** next to Unlink.
  - On the first open the app follows the phone until the owner uses the switch.
  - Theme choice and drafts are the only new things stored on the phone.
- **Material:** soft frosted glass on a calm background.
  - Light: a pale sky / lilac / mint mist.
  - Dark: a deep navy-black with a faint grain.
  - Cards have a thin light edge. The two can mix: light glass chips in dark, a dark headline card in light.
- **Colour:** only the pipeline's tile `tone` sets colour, with one matched shade per theme. Text stays easy to read in both themes, even in sunlight.
- **Type and numbers:**
  - One bundled font family that covers English, Hindi and ₹, with equal-width digits.
  - Indian style: ₹1,63,415.00.
  - It follows the phone's text size, up to a safe limit.
  - A number always appears at its real value and never counts up from 0.
- **Motion (calm, quick):**
  - 150–250 ms fades and slides; buttons shrink a little when pressed; filter panels slide up from the bottom.
  - Old figures stay while new ones load, with a thin "updating" line.
  - The phone's "reduce motion" setting is respected.
  - A gentle arc when swiping the Darshan photos is the only richer motion.
- **Fast, no lag, no crashes (firm rules for the App Agent):**
  - Android 9 and newer.
  - Home within about 1 second after the PIN; smooth scrolling.
  - Glass blur only on Android 12+, and only on the top bar, the bottom bar and sliding panels. List cards use a ready-made see-through fill; older or weak phones get a plain tint by themselves.
  - Long tables load 100 rows at a time and draw only what is on screen.
  - App size stays under 40 MB, Darshan photos included.
  - Every documented answer (401, 403, 409, 423, 429, 451, 503) has its own calm reaction. Every failure shows the pipeline's own line and "Try again", never a crash or a blank screen.
- **Taken from your videos and pictures:**
  - The 4 Home groups as glass folders with their first reports peeking out.
  - Filter chips with a tick, and a frosted filter panel.
  - Rounded buttons; glass Share / Excel / PDF buttons.
  - A Create step line: Fill → Jaanch → Save → Photo.
  - A calm "Saved" card with the entry number.
  - A gentle ring for Checking's 30-second clock.
- **Left out on purpose:**
  - Sticker peel, page curl, 3D globe / orbit, scattering cards and moving colour backgrounds: heavy, they cause lag.
  - Count-up numbers: a screenshot mid-animation would show a number that isn't real.
- **Pictures:** 10 in all, each screen in light and dark, using test-company sample numbers and real labels:
  - Home
  - Report screen, with filters, Excel / PDF and Report check
  - Create: form + Jaanch result, one with a draft
  - Checking: list + an open entry
  - Settings
- **Darshan unchanged:** only the photo, full screen, no glass, no theme, no button.
- **The rest of the guide:**
  - The 6 new forms, the draft rules and the theme rule are added.
  - The "what stays on the phone" table and the hand-over checklist are updated.
  - Version 4.2.0, also in the guide zip on Settings → Android app and in the January publish checklist.

### Promises that hold through every pocket
- **Numbers do not move:** no figure changes in any read-only company. Only the fixes named above change behaviour.
- **History is kept:** no accounting, history, reversal, Checking, CA / Tally export, or company and site separation rule changes. Nothing is deleted.
- **What the app already uses stays:** the phone pipeline only ever grows (same `owner-app/v1`). Nothing the app already uses changes shape, so an app built on 4.2 keeps working through Phase 2 and Phase 3.

## User flow
1. **Website (staff):** everything looks and works as today; only the fixes above are visible. Salary shows the advance-recovery box and the joining-date line.
2. **Phone (after the App Agent builds it):**
   - Darshan → PIN → Home (glass folders, the Checking count, the Create button).
   - Report: filters, tap a number to go one level deeper.
   - Create (13 types, only those the person may make): fill → Jaanch → Save → photo, or keep as a draft and send later.
   - Checking: list → entry → 30 seconds → Check / Flag / Reject.
   - Settings: Light / Dark and Unlink.
3. **Owner:**
   - Approves this plan, then checks Preview and publishes, before real entries start on 1 January 2027.
   - Downloads guide 4.2 from Live (Settings → Android app), or uses Save to GitHub, and gives it to the App Agent. A test-company sign-in is given separately; no PINs or codes go into the guide.

## UI/UX feel
- **Website:** unchanged in look.
- **App:** calm, premium and quiet. Frosted glass, lots of air, one clear number per tile, quick gentle motion, and the same English labels as the website. Light and dark are equally finished. Speed comes before effects, always.

## Implementation phases
- **Phase 1 (now; in this order; each pocket touches only its own part):**
  1. One-slip-per-month safety and the CA TDS history.
  2. Advance recovery on automatic slips and the joining-date rule.
  3. The small salary fixes and the account-picker rights.
  4. The phone pipeline review points.
  5. The 6 new Creates, one pocket each: Site Transfer, Labour entry, Trip, Kiraya, Fee, Other Income.
  6. Save keys kept for 30 days, and the draft rules.
  7. Guide 4.2 with the look page and 10 pictures, then the publish checklist updated.
- **Phase 2 (after you publish; January–February 2027):**
  - **Live checks:**
    - After 2 January: the night jobs (backup, mails, photo night run, client-portal check, monthly book, monthly agreement dues).
    - 1 February: the first automatic salary run (January slips).
  - **Your Live steps:** set the real Lock / Open codes, link phones, create billpe.com keys, make the CA link, save the GSTIN.
  - **Salary Phase 2:**
    - Daily staff paid from attendance.
    - Pay many staff at once with a bank upload file.
    - Send every staff member their slip on WhatsApp in one go.
  - **Roadmap sweep:** every older open line is re-checked against today's code. What is already fixed is closed; the rest is fixed one pocket each, money first. This covers:
    - CA / Tally: Salary TDS edge cases, refunds and the security-deposit ledger, correction list, batch history.
    - Dashboard refresh races.
    - Insights and client-portal check points.
    - Receipt GST memory.
    - P2 fully in Checking.
    - A refund saved twice after a page reload.
  - **Owner-rule items**, applied as decided under Assumptions.
  - **Audit items:**
    - A history line when an unused staff member is deleted.
    - An index review.
    - The bank form layout on phones.
    - The old KPI detail popup as a full page.
    - A read-only deep API audit.
  - **Speed:** first open on slow 4G within 2.5 seconds; faster dropdowns; only the changed party recalculated after a save; the right number of server workers.
- **Phase 3 (growth; anything that costs money only after your cost "haan"):**
  - **Capacity:** a shared fast store for many servers, a production-like load test, India hosting, data splitting for 10 lakh staff.
  - **Voice entry** after the app is live (ElevenLabs, your own account).
  - **Budget rework:** date range, "Provide Budget" per head, Special Expense at company level, with a before/after proof of every total.
  - **CA extras:** GSTR-2B match, 26Q sheet, Form 16, PF / ESI deposit, a GST summary for the CA.
  - **Client portal:** monthly pack on WhatsApp, a photos on/off switch, client logs for the owner.
  - **Photos:**
    - A 2-minute private photo link.
    - A cheaper archive store.
    - "Try again" for a set-aside photo.
    - Photos on the remaining small entries.
  - **Reports extras:**
    - A saved site-card choice for the Universal Report.
    - Party-wise purchases export.
    - A material vs charges GST split.
    - Quarter-on-quarter tracking.
  - **App polish after real use:** your own Darshan photos, look adjustments from your feedback.

## Assumptions
- **Who builds:** the App Agent builds the Android app; this project builds the pipeline and the guide. Every existing app rule stays:
  - One door, no calculation in the app.
  - 8-hour sign-in kept only in memory; Emergency Lock and Unlink.
  - 10 photos per entry; no edit, delete or cancel from the phone.
- **The 6 new Creates** are exactly the website entries that already have a register in the app.
- **Drafts** are the one deliberate change to "nothing stays on the phone", fenced as described above.
- **Screens:** "My test" and "mission" are read as the **Create** and **Report** screens plus **Checking**, as you chose. Home and Settings are pictured because the theme switch lives there. Darshan and the PIN keypad are not pictured, because they stay plain by rule.
- **Theme:** a Light / Dark switch in the app's Settings; the first open follows the phone.
- **Motion:** calm, with the firm speed and no-crash rules.
- **Pictures:** drawn from screen mock-ups with test-company sample numbers, not AI-painted. Each is kept small. No paid service.
- **Owner-rule decisions** (the safest reading of your existing rules; applied in Phase 2):
  - A rejected instalment bill no longer counts in "bill bana" (final Rejected counts nowhere).
  - A bill TDS deposit cannot be dated in the future. It can be cancelled with a reason while not yet sent to the CA; after sending, it goes to the CA correction list.
  - A rejected P2 cancel entry can be corrected and sent again.
  - The CA Master Book gets a Bank Book check line for P2 bank / UPI money.
  - The BG / FD minimum FD % is a warning, never a block.
  - A tax payment counts while pending, like every other entry.
  - A munshi keeps seeing the haazri / kaam rate as today.
  - No one loses an existing right.
  - The CEO panel shows a locked company's name only, no figures or lists.
  - The old test rows in the read-only company stay untouched.
- **Safety:** writes during the work happen only in the test companies ST7301 / WA2606; every other company is only read. Night jobs are never triggered by hand. Nothing is published by the agent; Live changes only when you publish.
- **Checks:** each pocket is checked on phone and laptop sizes before the next starts, and one independent review runs at the end of Phase 1.
- **Language:** guide text stays in the guide's Hinglish; app labels stay English as the pipeline gives them.
- The finished salary plan (Phase 1 done and published) is replaced in this file; its later items are in Phase 2 above.
