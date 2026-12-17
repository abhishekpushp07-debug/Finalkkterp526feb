# Phase 56 journeys — guides 5.3.0 + 5.4.0
Setup: preview (guide 5.4.0), ST7301 Owner unless said.
- id: JRN-560
  steps: Open Wallet ledger.
  expected: "Kisko / kisse" cell shows the name bold with the narration small below; no separate narration column; rejected rows have empty credit/debit.
- id: JRN-561
  steps: Open Checking and a card with a late tag; open the entry.
  expected: Tag "2 din baad likhi · 16 Dec, 10:42 am" style next to Unchecked; same tag in the sheet.
- id: JRN-562
  steps: Start Check everything; leave the app for 10 s; return.
  expected: Progress done/total moves; resumes after return; result drawn like before; failed → website line.
- id: JRN-563
  steps: Open Document Aging (or a big report) Excel and PDF; and a new-25 report Excel.
  expected: Buttons present; file made (direct or job with progress) and shareable.
- id: JRN-564
  steps: Open Party Transactions.
  expected: Filter panel opens first with "Party type ya Party chuniye"; no request until one is chosen; then the report opens.
- id: JRN-565
  steps: Sign in as the challan-only Site Supervisor.
  expected: Home/All Reports show the website's empty text + fix lines.
- id: JRN-566
  steps: Look at Home top as Owner and as Checker.
  expected: Company name "Step One Test Co" shown for both.
- id: JRN-567
  steps: Sign out from Settings (signed-in phone); then try the old session in a second tab.
  expected: POST /sign-out sent; app at Darshan, remembered sign-in gone; the other session gets 401 within a minute.
- id: JRN-568
  steps: As a TEST staff user, ask to close the account (PIN + reason); then Cancel.
  expected: "Maang bheji gayi" with Cancel; Owner sees it in Staff ki maang; Cancel removes it. No account is actually closed.
- id: JRN-569
  steps: As TE3200 Owner (TEST company), open Account band karo, read the warning, send, then Cancel at once.
  expected: Warning with 30 days; open request line with date + Cancel; Cancel stops it; company still opens.
