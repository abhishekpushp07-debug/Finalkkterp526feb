# Phase 74 — Logic & results audit wrap-up + final website list (25 pockets)

Goal: turn phases 70–73 sense checks (NC-1…NC-23, live-confirmed 19 Dec) and design asks (needs hero hint, needs open target, P67–P71 asks) into ONE clear, owner-readable `WEBSITE-FINAL.md` that the owner sends once to the website agent; add a cross-report matrix; fix the 2 open app issues. Context `../overview.md`, phases 70–73. Website changes 5.6 §6–7 already integrated (F-73b).

Version: phase-74.

## Functional requirements
- REQ-1140 [always] The system shall rewrite WEBSITE-FINAL.md as: (1) numbers that disagree (NC-n: report A figure, report B figure, difference, date range, possible by-design reason quoting website text, live-confirmed date), (2) hero hints needed (report → table → column to lead with), (3) open targets needed (report → card → suggested catalogue target), (4) other asks (P-n), each with priority High/Medium/Low.
- REQ-1141 [always] The system shall start WEBSITE-FINAL.md with a 10-line plain Hindi-English summary the owner can paste as is.
- REQ-1142 [always] The system shall build `/app/mobile/CROSS-REPORT.md`: each shared figure (party dues, bank closing, salary paid, advance outstanding, loan outstanding, FD active, challans to bill, net profit…) × every report that shows it, live value, match yes/no.
- REQ-1143 [unwanted] If a hand-typed report link has a malformed filter part, then the system shall open the report with default filters and show "Link me galti thi, default filter lagaye" instead of the error screen.
- REQ-1144 [event] When more rows load in Staff Ledger Summary (and any list), the system shall keep the visible row in place (no jump).
- REQ-1145 [always] The system shall re-run all sense checks on the latest recordings and record pass/fail totals per group in PROGRESS.md.
- REQ-1146 [always] The system shall merge or drop NC items that are proven by-design by the website's own note text, moving them to an "explained" section rather than deleting. (interpreted)

## Quality requirements
```
Q-1140 Tag: Clarity.WebsiteList
       Scale: items in WEBSITE-FINAL without report id + figures + priority
       Meter: lint script over the file
       Must: 0   Plan: 0
Q-1141 Tag: Coverage.CrossReport
       Scale: shared figures appearing in ≥2 reports listed in CROSS-REPORT
       Meter: harness field-name match over recordings
       Must: 100%   Plan: 100%
Q-1142 Tag: Nav.ListJump
       Scale: px the top visible row moves on load-more, Staff Ledger Summary + 5 long lists
       Meter: scroll script
       Must: ≤ 4   Plan: 0
Q-1143 Tag: Regression
       Scale: failing offline checks / units
       Meter: offline suite + units
       Must: 0   Plan: 0
```
