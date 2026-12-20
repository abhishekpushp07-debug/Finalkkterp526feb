# Phase 71 — Bills, Payments, Parties reports, one by one (25 pockets)

Same method as `phase70/` (read it), for group 71 in `/app/mobile/REPORT-GROUPS.md` (38 screens). Context `../overview.md`. Version: phase-71.

## Functional requirements
- REQ-1080 [always] The system shall add a Bills/Payments/Parties section to `REPORTS-REVIEW.md` with one row per group-71 screen (hero, why, owner-first yes/no, fixes).
- REQ-1081 [event] When the first-money-column rule picks a weak hero, the system shall use a website hint if any; else keep the rule and add the column to WEBSITE-FINAL.md "needs hero hint" PRIORITY.
- REQ-1082 [always] The system shall run read-only sense checks (recordings; live when awake): total row = sum of lines; bill amount − paid − TDS/retention = due where all shown; the same party's dues equal across Total Party Dues, Party Summary, party ledger, Money Summary; payment totals equal between Payment register and party/bank views.
- REQ-1083 [unwanted] If a sense check fails, then the system shall add it to WEBSITE-FINAL.md "numbers to check" (NC-n, figures, difference) and change nothing on screen.
- REQ-1084 [always] The system shall fix only presentation issues in the shared renderer and screenshot every group-71 screen light + dark into `reports-check/review71/`.

## Quality requirements
```
Q-1080 Tag: Coverage.Group71
       Scale: % group-71 screens with a review row
       Meter: count vs REPORT-GROUPS
       Must: 100   Plan: 100
Q-1081 Tag: Trust.SenseChecks
       Scale: group-71 reports with totals/dues that have sense-check results
       Meter: script output
       Must: 100% on recordings   Plan: + live when awake
Q-1082 Tag: Money.Fidelity
       Scale: displayed values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
```
