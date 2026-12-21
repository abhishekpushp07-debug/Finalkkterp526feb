# Phase 86 — Checking tab, same premium language (25 pockets)

Goal: Checking is one of the four tabs and the owner's daily control point. Bring it to the phase 65–85 standard: calm entry cards (one hero amount, who/what/when line, status chip), lens segment for types/views, facts sheet for every field, clear decision buttons with satisfying feedback, kind empty state and the phase-81 "Sab check ho gaya" moment — without changing what the website decides or sends. Context `../overview.md`, `CHECKING.md`, phases 65–85. Version: phase-86. No writes in this phase (decisions verified with fixtures; live decision tests only on ST7301/WA2606 in a later live pocket).

## Functional requirements
- REQ-1380 [always] The system shall draw each Checking entry as label (type · number) · hero amount · one line (party/site · date) · status chip, using website fields only.
- REQ-1381 [event] When an entry card is tapped, the system shall open the entry detail with every website field, history ("App se" etc.) and the decision bar.
- REQ-1382 [always] The system shall keep the decision bar (Approve / Reject / the website's other actions) fixed at the bottom of the detail with clear colours by meaning and ≥ 48 px targets.
- REQ-1383 [event] When a decision is confirmed, the system shall show a short liquid "done" animation and haptic, then continue the existing flow (back to the list, which is the shipped behaviour). (interpreted)
- REQ-1384 [unwanted] If the website refuses a decision, then the system shall show the website's words unchanged and keep the entry.
- REQ-1385 [always] The system shall show type counts on the lens segments exactly as the website sends them.
- REQ-1386 [always] The system shall keep "All Pending" using status=unchecked and the Home badge using the website's broader total (existing rule).
- REQ-1387 [always] The system shall reuse phase-67 table rules for line items inside an entry (aligned figures, website totals).

## Quality requirements
```
Q-1380 Tag: Look.Checking
       Scale: vision critique median, 8 Checking screens light + dark
       Meter: review script
       Must: ≥ 7   Plan: ≥ 8
Q-1381 Tag: Trust.Decisions
       Scale: decision requests that differ from the existing contract (idempotency, body)
       Meter: unit tests + request log with fixtures
       Must: 0   Plan: 0
Q-1382 Tag: Speed.ListScroll
       Scale: fps Checking list (500 entries fixture), 4× CPU
       Meter: fps script
       Must: 50   Plan: 55
Q-1383 Tag: Regression
       Scale: failing units / offline checks / harness differences
       Meter: full run
       Must: 0   Plan: 0
```
