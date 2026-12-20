# Phase 70 — Finance reports, one by one (25 pockets)

Goal: every money report (Bank, Cash, Ledgers, Current Status, Profit/Cash-flow, Dues, GST/TDS, Wallets — exact list = catalogue groups the builder maps in `REPORT-GROUPS.md`) is reviewed screen by screen with the new design (65–69), the hero figure is the one an owner would look at first, and the website's numbers are checked for internal sense. Context `../overview.md`. Website owns every number; the app never fixes one.

Version: phase-70.

## Functional requirements
- REQ-1060 [always] The system shall write `/app/mobile/REPORT-GROUPS.md` mapping every catalogue main report and view to one of 4 groups (Finance 70, Bills/Payments/Parties 71, Sites/Projects/Stock 72, Labour/Salary/Wallet/Kharch/P2/Govt 73) from the catalogue's own sections/names.
- REQ-1061 [always] The system shall, for each Finance report, record in `REPORTS-REVIEW.md`: hero shown, why (website hint / first money column), whether it is the figure a contractor-owner reads first, and any label cut, wrap or dark issue fixed.
- REQ-1062 [event] When the first-money-column rule picks a weak hero (e.g. entitlement instead of balance/due), the system shall use a website hint if any exists; else keep the rule and add the exact column to WEBSITE-FINAL.md "needs hero hint" as priority. (no app-side business choice)
- REQ-1063 [always] The system shall run read-only sense checks on Finance answers (recorded now, live when awake): website total row = sum of its lines as sent; opening + in − out = closing where the website shows all four; same figure for the same thing across two reports (e.g. bank balance in Bank Book vs Current Status).
- REQ-1064 [unwanted] If a sense check fails, then the system shall record report, block, figures and difference in WEBSITE-FINAL.md "numbers to check" and change nothing on screen.
- REQ-1065 [always] The system shall fix only presentation issues found (cut text, alignment, wrong tone mapping, spacing) inside the shared renderer, not per-report hacks.
- REQ-1066 [always] The system shall screenshot each Finance report light + dark after review into `reports-check/review70/`.

## Quality requirements
```
Q-1060 Tag: Coverage.Finance
       Scale: % Finance reports + views reviewed with a REPORTS-REVIEW row
       Meter: count vs REPORT-GROUPS
       Must: 100   Plan: 100
Q-1061 Tag: Trust.SenseChecks
       Scale: sense-check results recorded (pass/fail) per Finance report with totals
       Meter: script output
       Must: 100% run on recordings; live when awake   Plan: same
Q-1062 Tag: Money.Fidelity
       Scale: displayed values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
```
