# (Archived 12 Dec 2026) SitePe Phase 2: what is still left (salary by haazri, bank salary files, WhatsApp slips, review points, speed)

> Archived when the "धर्म" app guide plan replaced /app/plan/plan.md. Phase 1 below is built; its Phase 2 (Live checks, owner Live steps) and Phase 3 still stand.

This plan lists every Phase 2 item that is not yet finished and says how each one will work.
Everything is built and proved in Preview, in the test companies only. Live changes only when you publish.

## Who it's for

- **The owner:** approves this plan, checks Preview, publishes, and does the Live steps.
- **Salary / office staff:** fill the daily haazri, make the bank salary files, send the slips.
- **Site and office staff:** keep making entries and doing Checking as today. The fixes below make this safer and faster.
- **Staff members:** get their own salary slip on WhatsApp.
- **The App Agent:** keeps building "धर्म" from guide 4.2. Everything the app already uses stays as it is (`owner-app/v1`).

## Core features and experience (what is left)

### A. Open review points, money and access first
1. Report check, deeper: each row compared on type, Checking status, bank and slip fields; nothing-to-compare is never "OK"; rows picked across the report.
2. Checking photo access ends 30 minutes after the review opens (owner always can).
3. Phone retry fully safe (save key stored with the entry).
4. Refused photo files retried by the existing night photo run too (never triggered by hand; checked after 2 January).
5. Trip "double fare" warning shows the owner the earlier charge.
6. Guide 4.2.1: Jaanch examples for all 13 forms; zip self-check; clear download error.
7. Small speed index for refused-file lookup.

### B. Salary Phase 2
1. Daily staff paid from haazri: P / A / Aadha grid with history; slip = (P + ½ × Aadha) × daily rate; no haazri = no slip; "haazri badli — Make again"; haazri locked after the slip is paid.
2. Bank salary file (Axis and SBI): pick month and company bank, tick unpaid checked slips, download; never pays twice (open file = wait); reasons for left-out rows; "Bank ne pay kiya" makes normal salary payments; file list kept; only last 4 digits on screen.
3. WhatsApp slips, one tap each (free): ready message with a private 30-day slip link; new link replaces the old; staff without phone listed apart; no paid service.

### C. Rest of the roadmap sweep
Insights, Client Portal and older roadmap lines checked against code; fixed lines closed; the rest fixed one pocket each, money first.

### D. Speed
First open on slow 4G within 2.5 seconds; faster dropdowns; only the changed party recalculated; right server workers for Live.

### Promises that hold through every pocket
Numbers do not move in read-only companies; history, accounting, reversals, Checking, CA / Tally export and company / site separation unchanged; nothing deleted; the phone pipeline only grows.

## Implementation phases
- **Phase 1 (Preview) — built:** review points A1–A7, Daily staff and haazri grid, slips from haazri, Axis / SBI bank files, "Bank ne pay kiya" and file list, WhatsApp slips, roadmap sweep, speed, independent review.
- **Phase 2 (Live, after you publish; January–February 2027):**
  - Live checks: after 2 January the night jobs (backup, mails, photo night run, client-portal check, monthly book, monthly agreement dues); 1 February the first automatic salary run (January slips, daily staff from January haazri).
  - Your Live steps: set the real Lock / Open codes; link phones; create billpe.com keys; make the CA link; save the GSTIN; make the first Axis / SBI file and upload it once with a small amount.
- **Phase 3 (growth; anything that costs money only after your cost "haan"):** capacity (shared fast store, load test, India hosting, data splitting); voice entry (ElevenLabs, your own account); budget rework; CA extras (GSTR-2B, 26Q, Form 16, PF / ESI deposit, GST summary); client portal extras; photo extras; report extras; app polish after real use; automatic WhatsApp sending only if wanted later (costs per message).

## Assumptions
- Haazri only for "Daily" staff, filled on the website; Aadha = half the daily rate; no paid weekly off unless marked P.
- Bank files use each bank's standard bulk-upload layout; a custom layout is matched after the first small Live upload; the file never moves money by itself.
- WhatsApp messages are sent by you, one tap each; slip link expires after 30 days.
- Safety: writes only in test companies ST7301 / WA2606; night jobs and `/api/cron/*` never triggered by hand, night checks only after 2 January 2027; nothing published by the agent; no paid service without cost approval; backup, command and audit rows kept.
