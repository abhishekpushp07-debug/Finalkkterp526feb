# Phase 64 — Report audit + "Entry coming soon" (25 pockets)

Goal: an honest, screen-by-screen picture of every report's cards before redesign, and the "+" sheet shows "Entry coming soon" instead of the 3 half-built entry forms. Owner words (18 Dec 2026): report cards "clutterly, bas content bhar diya, too ugly", "cards click bhi nahi ho rahe", "+ sign rehne do, andar entry coming soon". 12 phases (64–75) × 25 pockets; plan in `../overview.md`.

Version: phase-64. Website owns every number; the app adds nothing. Writes: none in this phase.

## Functional requirements
- REQ-940 [always] The system shall keep the "+" bubble on the tab bar.
- REQ-941 [event] When the "+" sheet opens, the system shall show one row "Entry — coming soon" (not tappable, muted) in place of the entry-form rows.
- REQ-942 [always] The system shall keep the masters "Naya jodo" rows in the "+" sheet unchanged.
- REQ-943 [always] The system shall keep the Phase 63 create code in the repo but unreachable (no route reachable from any screen or deep link). (interpreted)
- REQ-944 [unwanted] If someone opens a `/create/...` address directly, then the system shall show "Entry coming soon" and make no create call. (interpreted)
- REQ-945 [always] The system shall produce a screenshot (light + dark, 390×844) of every main report, every दिखाओ view and every first drill level in the live catalogue for ST7301 Owner.
- REQ-946 [always] The system shall produce `/app/mobile/CARDS-AUDIT.md` listing, per report: block types used, number of cards above the fold, lines of text per card, which cards have a website `open`, which do not.
- REQ-947 [always] The system shall score each report on clutter (cards above fold, text lines per card, figures per card, competing colours) with the rule used written in the audit.
- REQ-948 [always] The system shall list every card/tile without a website `open` in `/app/memory/product/WEBSITE-FINAL.md` (draft; not sent) as "needs open target".
- REQ-949 [always] The system shall write a proposed card anatomy (one hero figure, one label, at most one secondary line, chip/trend optional) with 3 before/after mock screenshots for the owner, without changing live screens yet.
- REQ-950 [always] The system shall list the test entries created by the Phase 63 code on ST7301 / WA2606 (company, type, number, time) in PROGRESS.md.

## Quality requirements
```
Q-940  Tag: Coverage.Audit
       Scale: % of catalogue main reports + views + first levels with screenshot and audit row
       Meter: script count vs live catalogue
       Must: 100   Plan: 100
Q-941  Tag: Trust.NoWrites
       Scale: write calls (POST/PUT/DELETE except /alive, sign-in, sign-out) during the phase
       Meter: harness request log
       Must: 0   Plan: 0
Q-942  Tag: Regression
       Scale: failing existing offline checks / unit tests
       Meter: offline suite + units
       Must: 0   Plan: 0
```
