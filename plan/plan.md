# SitePe Phase 2: what is still left (salary by haazri, bank salary files, WhatsApp slips, review points, speed)

This plan lists every Phase 2 item that is not yet finished and says how each one will work.
Everything is built and proved in Preview, in the test companies only. Live changes only when you publish.

## Who it's for

- **The owner:** approves this plan, checks Preview, publishes, and does the Live steps.
- **Salary / office staff:** fill the daily haazri, make the bank salary files, send the slips.
- **Site and office staff:** keep making entries and doing Checking as today. The fixes below make this safer and faster.
- **Staff members:** get their own salary slip on WhatsApp.
- **The App Agent:** keeps building "धर्म" from guide 4.2. Everything the app already uses stays as it is (`owner-app/v1`).

## Already done in Phase 2 (for reference, not repeated)
- Owner-rule items:
  - Rejected instalment bill counts nowhere.
  - Bill TDS deposit: no future date; cancel with a reason.
  - A rejected P2 cancel can be corrected and sent again.
  - BG / FD minimum % is a warning only.
  - A tax payment counts while pending.
  - Munshi rates unchanged.
- CA Master Book Bank Book check now includes P2 bank / UPI money.
- The CEO panel shows a locked company's name only: no figures, lists or history.
- Govt Receipt "Yeh Security Deposit hai" tick, with its own Tally ledger.
- Refund-saved-twice fix.
- Review 19 points:
  - Phone retry.
  - Checking photos.
  - Full slip / Trip / Kiraya / Labour / Site Transfer details.
  - Report row check.
  - Refused-photo erase.
  - Staff form on phone.
  - Joining-date banner.
  - Salary indexes.
- Four review 20 points:
  - Trip / Kiraya lines in Checking.
  - CEO history for locked companies.
  - CEO expense total.
  - Other Income guide example.
- Audit items:
  - Staff delete history line.
  - Index review.
  - Bank form on phones.
  - Old KPI detail as a full page.
  - Read-only deep check of every page: 0 changes, 0 data leaks between companies.
- Older roadmap lines checked against today's code. About 20 that were already fixed are now closed, including the CA / Tally correction list and batch history, dashboard refresh and receipt GST memory.

## Core features and experience (what is left)

### A. Open review points, money and access first
1. **Report check, deeper:**
   - Each row is compared on its type, Checking status, bank and slip fields, not only on number, date, party, site and amount.
   - A report with nothing to compare is never "OK". Zero is compared as zero.
   - Rows are picked from across the report, not only the first rows.
2. **Checking photo access ends:** a checker without View can open an entry's photos only while its Checking review is open, and for at most 30 minutes after. The owner always can.
3. **Phone retry, fully safe:** the save key is remembered in the same step as the entry itself, so even a server stop mid-save can never make two entries.
4. **Refused photo files:** a file that could not be erased is tried again by the existing night photo run too, not only on the next upload. It is still never triggered by hand; checked after 2 January.
5. **Trip "double fare" warning for the owner:** the owner also sees the earlier transport charge it matched, with its date and number.
6. **Guide 4.2.1 (only grows, nothing changes):**
   - Jaanch example answers for the 7 older forms too, so all 13 have one.
   - The guide zip checks itself for missing files before download.
   - A clear message when the guide cannot be downloaded: what failed and "Try again".
7. **Small speed index** for the refused-file lookup.

### B. Salary Phase 2
**1. Daily staff paid from haazri**
- Staff Master gets a salary type **"Daily"** with a **daily rate**. Monthly staff stay exactly as today.
- **Haazri grid:** one month on screen, one row per daily staff member, one box per day: **P / A / Aadha din**.
  - Boxes stay editable: tap to change. Every change keeps a history line (who, when, from what to what).
  - Days and the month's pay show live at the end of each row.
- **The slip:** (P + ½ × Aadha) × daily rate, plus the usual allowances, deductions, advance recovery, PF / ESI and TDS, exactly like a monthly slip.
- Only days marked P or Aadha are paid. A paid Sunday or holiday is simply marked P.
- **When the slip is made:**
  - The 1st-of-month night run and "Missing slips" make daily-staff slips from the grid.
  - A staff member with no haazri marked gets no slip. The Salary banner says "haazri missing".
  - If haazri changes after a slip is made, the slip shows "haazri badli — Make again". The slip never changes by itself.
  - Once the slip is paid, that month's haazri is locked. A change then needs the slip cancelled first, as today.
- **Rights:** the existing Salary rights. Whoever can make a slip can fill haazri; whoever can view salary can view the grid.

**2. Bank salary file (Axis and SBI)**
- **Make the file:**
  1. Pick the month and the company bank: Axis or SBI.
  2. Unpaid slips are listed, with their net pay and the staff member's main account.
  3. Tick the slips you want and download one file in that bank's bulk-upload format.
  - **Axis:** the salary-upload Excel, with text fields, amount to 2 decimals and the total matching.
  - **SBI:** the Corporate Internet Banking bulk upload. SBI-to-SBI and other banks (NEFT) go as separate files, as SBI needs.
- **Never pays twice:**
  - Slips in an open file show "Bank file me — wait".
  - They cannot go into another file or be paid by hand until that file is marked done or cancelled.
- **Left out, with the reason shown:**
  - Staff without an account or IFSC.
  - A slip that is not checked.
  - A net pay of 0.
- **After the bank pays:** "Bank ne pay kiya" with date and bank reference, for the whole file or row by row.
  - Each slip gets its normal salary payment, with the same accounting, Checking, history and CA / Tally export as a hand-made payment.
  - Rows the bank failed stay unpaid and can go in a new file.
- **Kept:** every file is kept in a file list (who, when, slips, total, status) and can be downloaded again.
- **Only the last 4 digits:** account numbers show only their last 4 digits on screen. The full number appears only inside the downloaded file.

**3. WhatsApp slips, one tap each (free)**
- A **"Slips bhejiye"** list for the month shows each staff member with a slip and a phone number.
- One tap opens WhatsApp to that staff member with a ready message:
  - name, month and net pay;
  - a private link to their own slip PDF.
- You press Send. The row turns "Bheja" and the next one comes up.
- **The private slip link:**
  - shows only that one slip;
  - needs no login;
  - works for 30 days;
  - a new link replaces the old one if the slip is made again or cancelled.
- Staff without a phone number are listed apart.
- No WhatsApp account or paid service is used.

### C. Rest of the roadmap sweep
- Insights checks, Client Portal (billpe.com) checks and every older open line still on the roadmap are checked against today's code.
- Lines already fixed are closed. The rest are fixed one pocket each, money first.

### D. Speed
- First open on a slow 4G phone within 2.5 seconds.
- Faster dropdowns (parties, staff, sites) on large companies.
- After a save, only the changed party's figures are worked out again, not the whole company.
- The right number of server workers for Live.

### Promises that hold through every pocket
- **Numbers do not move:** no figure changes in any read-only company. Only the features above add new behaviour.
- **History is kept:** no change to accounting, history, reversals, Checking, CA / Tally export, or company and site separation. Nothing is deleted.
- **The phone pipeline only grows:** what the app already uses stays.

## User flow
1. **Salary staff, daily:** Salary → Haazri → tap each daily staff member's box for today (P / A / Aadha). They can correct any day later in the month.
2. **1st of the month:** the night run makes every slip: monthly staff as today, daily staff from haazri. The banner lists anyone with haazri missing.
3. **Paying:**
   1. Salary → Bank file → choose Axis or SBI → tick slips → download.
   2. Upload the file on the bank's website.
   3. After the bank pays, come back and press "Bank ne pay kiya".
4. **Slips to staff:** Salary → Slips bhejiye → tap → WhatsApp opens → Send → next.
5. **Owner:** checks Preview, publishes, then does the Live checks and steps in Phase 2 below.

## UI/UX feel
- **Website:** same look as today. The three new screens (Haazri grid, Bank file, Slips bhejiye) follow the existing Salary pages and work on phone and laptop.
- **Haazri grid:**
  - Quick to tap, with clear colours: P green, A red, Aadha amber.
  - Today's column is highlighted and the staff names stay fixed while you scroll.
- **Bank file and WhatsApp lists:** calm checklists with a running total and clear "done / waiting / failed" labels.

## Implementation phases
- **Phase 1 (now, in Preview, in this order, one small pocket each, each checked on phone and laptop):**
  1. Open review points A1–A3 (report check, photo access, phone retry).
  2. A4–A7 (refused files, Trip warning, guide 4.2.1, index).
  3. Daily staff: salary type and haazri grid.
  4. Daily-staff slips from haazri: night run, Missing slips, "haazri badli" and the lock after payment.
  5. Bank salary file: Axis.
  6. Bank salary file: SBI.
  7. "Bank ne pay kiya" and the file list.
  8. WhatsApp slips with the private slip link.
  9. Roadmap sweep, one pocket per line, money first.
  10. Speed items.
  11. One independent review of the whole phase. Its open points are fixed before you are asked to publish.
- **Phase 2 (Live, after you publish; January–February 2027):**
  - **Live checks:**
    - After 2 January: the night jobs (backup, mails, photo night run, client-portal check, monthly book, monthly agreement dues).
    - 1 February: the first automatic salary run (January slips, daily staff from January haazri).
  - **Your Live steps:**
    - Set the real Lock / Open codes.
    - Link phones.
    - Create billpe.com keys.
    - Make the CA link.
    - Save the GSTIN.
    - Make the first Axis / SBI file and upload it once with a small amount.
- **Phase 3 (growth; anything that costs money only after your cost "haan"):** unchanged.
  - Capacity: shared fast store, load test, India hosting, data splitting.
  - Voice entry (ElevenLabs, your own account).
  - Budget rework.
  - CA extras: GSTR-2B, 26Q, Form 16, PF / ESI deposit, GST summary.
  - Client portal extras.
  - Photo extras.
  - Report extras.
  - App polish after real use.
  - Automatic WhatsApp sending to all staff without tapping, only if you want it later. It costs per message.

## Assumptions
- **Haazri:**
  - Only for staff set to "Daily". It is filled on the website, phone or laptop. It is not added to the phone app's Create list now, so the app guide does not change for it.
  - No half-day rate of its own: Aadha = half the daily rate.
  - There is no paid weekly off unless it is marked P.
- **Bank files:**
  - They use each bank's standard bulk-upload layout.
  - If your bank account was given a custom layout, the first Live upload (Phase 2) shows it. We then match that bank's sample file in one small pocket.
  - The file never moves money by itself. Payment is recorded only when you press "Bank ne pay kiya".
- **WhatsApp:** each message is sent by you from your phone or WhatsApp Web, one tap per staff member. The slip link expires after 30 days.
- **Checking photo access** after a review ends: 30 minutes.
- **Order:** money and access points first, then salary features, then the sweep and speed.
- **Safety:**
  - Writes during the work happen only in the test companies ST7301 / WA2606. Every other company is only read.
  - Night jobs and `/api/cron/*` are never triggered by hand. Night checks happen only after 2 January 2027.
  - Nothing is published by the agent. No paid service without your cost approval.
  - Backup, command and audit rows are kept.
- **Pockets:** each pocket touches only its own part and is checked on phone and laptop before the next one starts.
- **Language:** screens keep today's Hinglish / English labels. The guide stays in its Hinglish.
- **This file:** it replaces the earlier plan text. The finished Phase 1 and the done Phase 2 items are summarised above.
