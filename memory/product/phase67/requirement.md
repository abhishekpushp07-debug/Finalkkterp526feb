# Phase 67 — Tables & long lists (25 pockets)

Goal: registers and big tables (Audit Trail 51,888 lines, Salary Register, ledgers, Bank Book) read like a premium statement: aligned figures, calm separators, sticky header + group headers, running totals only as the website sends them, fast on thousands of rows. Builds on phase 65 card anatomy and phase 66 taps. Context `../overview.md`.

Version: phase-67. No figure computed by the app.

## Functional requirements
- REQ-1000 [always] The system shall right-align all figures in a column on one baseline with tabular digits.
- REQ-1001 [always] The system shall show the table's column names in a sticky header while scrolling that table.
- REQ-1002 [state] While a table carries website group rows / sections (date, site, party), the system shall pin the current group name under the header.
- REQ-1003 [always] The system shall show website total/subtotal rows with a distinct, quieter "total" style and never compute its own.
- REQ-1004 [always] The system shall alternate a very light row tint (≤3% contrast) or hairline separators, not boxes around every row. (interpreted)
- REQ-1005 [event] When a table has more columns than fit, the system shall show the phase-65 row anatomy (title · hero · one secondary) and put the rest in the facts sheet; a "Table view" toggle shall show the full grid with horizontal scroll and a frozen first column.
- REQ-1006 [always] The system shall show debit/credit or in/out columns with the website's tone (no app-made colours).
- REQ-1007 [event] When the person reaches the end of a loaded page, the system shall load the next website page with a quiet inline loader and keep position.
- REQ-1008 [always] The system shall show "N of M lines" from the website's counts in the table head.
- REQ-1009 [unwanted] If a table is empty, then the system shall show the website's empty text (or "Is filter me kuch nahi") with the active filter chips.

## Quality requirements
```
Q-1000 Tag: Speed.BigTable
       Scale: fps scrolling Audit Trail (2,000 loaded lines), web export, CPU 4×
       Meter: fps script
       Must: 50   Plan: 58
Q-1001 Tag: Memory.BigTable
       Scale: JS heap after scrolling 5,000 lines
       Meter: browser heap snapshot
       Must: ≤ 120 MB   Plan: ≤ 80 MB (estimate)
Q-1002 Tag: Money.Fidelity
       Scale: table values differing from website
       Meter: verify harness all tables
       Must: 0   Plan: 0
Q-1003 Tag: Look.Alignment
       Scale: misaligned figure columns (pixel x of decimal point differs > 1 px)
       Meter: DOM measure script over 20 registers
       Must: 0   Plan: 0
```
