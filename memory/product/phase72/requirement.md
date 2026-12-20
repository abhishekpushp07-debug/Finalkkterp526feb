# Phase 72 — Sites, Projects, Stock reports, one by one (25 pockets)

Same method as `phase70/` and `phase71/`, for group 72 in `/app/mobile/REPORT-GROUPS.md` (31 screens). Context `../overview.md`. Version: phase-72.

## Functional requirements
- REQ-1100 [always] The system shall add a Sites/Projects/Stock section to `REPORTS-REVIEW.md` with one row per group-72 screen.
- REQ-1101 [event] When the first-money-column rule picks a weak hero, the system shall use a website hint if any; else add the column to WEBSITE-FINAL.md "needs hero hint" PRIORITY.
- REQ-1102 [always] The system shall run read-only sense checks (recordings; live when awake): totals = sum of lines; per site revenue − cost = profit and margin = profit / revenue where all shown (check only, as the website states them); stock opening + in − out = closing; material received vs consumed vs balance consistent across Site Material Summary, stock and site cost; same site's figures equal across Site Performance, Project Overview, Current Status, Company Insights.
- REQ-1103 [unwanted] If a sense check fails, then the system shall add NC-n (figures, difference, possible by-design note quoting website text) to WEBSITE-FINAL.md and change nothing on screen.
- REQ-1104 [always] The system shall flag website figures that look implausible (e.g. margin −25,877.4 %) under WEBSITE-FINAL "numbers to check" as info, without changing them.
- REQ-1105 [always] The system shall fix only presentation issues in the shared renderer and screenshot every group-72 screen light + dark into `reports-check/review72/`.

## Quality requirements
```
Q-1100 Tag: Coverage.Group72
       Scale: % group-72 screens with a review row
       Meter: count vs REPORT-GROUPS
       Must: 100   Plan: 100
Q-1101 Tag: Trust.SenseChecks
       Scale: group-72 reports with totals/stock/site figures that have results
       Meter: script output
       Must: 100% on recordings   Plan: + live when awake
Q-1102 Tag: Money.Fidelity
       Scale: displayed values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
```
