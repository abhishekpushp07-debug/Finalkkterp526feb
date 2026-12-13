# Phase 3 — Checking Dashboard

Version: phase-3 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid. Phase 2 live journeys are PENDING-SERVER (owner's preview asleep) and run when it wakes.

## Goal
The bottom-bar "Checking" tab becomes the owner's Checking Dashboard: the website's own waiting list (All Pending / 2nd Opinion, type chips with counts, search), each entry opened with its facts, lines, edits and photos, and — only where the website allows (`can_decide`) — Check / Flag / Reject through the website's own Checking save, with the 30-second review clock.

## Decision recorded (CTO, 2026-12-13)
Guide README checklist + `05-APP-RULES.md` rule 9 / §8 + `01-PIPELINE.md` §13 allow Checking decisions from the app (Check / Flag / Reject, website rules). Page 035's line "App se koi entry kholi, pass ya flag nahi hoti" is read as: the read-only Checking REPORT (`/reports/checking`) never decides; decisions go only through `/checking/{module}/{id}`. Parked for owner's confirmation in the pending list; tests write only in ST7301 / WA2606.

## Must read first
`01-PIPELINE.md` §13, `05-APP-RULES.md` §8 (Checking part) + rule 9–10, `09-CHANGES-4.2.md`, `11-CHANGES-4.2.1.md` (can_decide, photo 30 minutes), `guide-5/pages/035-checking-flow.md`, `guide-5/looks/checking-flow.jpg`, `look/*checking*` if present; code (read only) `/app/backend/owner_app/checking.py`, `photos.py`, `/app/backend/routers/owner_app.py` lines ~195–240.

## Pockets
1. Checking tab frame: title "Checking", total, "updating" line, error / retry (door rules)
2. View switch (liquid segmented): All Pending · 2nd Opinion → `status` exactly as `checking.waiting` expects
3. Type chips from `types[]` (`name` + `count`), "All" first, single select, glowing liquid chip with faint red hint
4. Search box → `search` (debounced 400 ms)
5. Entry cards: type, `number`, `date`, `site`, `party`, `amount` (money2), `by`, `at`, `status` badge, `flag_reason` + `flagged_by` on 2nd Opinion; a small "can decide" mark only when `can_decide`
6. Paging: `page` / `limit=25` / `next`; FlashList; pull-to-refresh
7. Empty states: "No unchecked entries pending verification." (All Pending) / "No entries need 2nd opinion right now." (2nd Opinion)
8. Entry sheet: `GET /checking/{module}/{id}` → facts (label, value by kind), lines (cards), edits (after-save changes), status
9. Review clock: on open `POST /checking/{module}/{id}/open {session_id}` (one new session_id per opened sheet); liquid ring countdown on the Check button from `remaining_seconds`; Check enabled only at 0
10. Check: confirm box ("Check this entry?" Yes / No) → `POST {status:"checked", confirmed:true}` + new `Idempotency-Key`
11. Flag: reason sheet (required; empty → "Please add a reason") → `POST {status:"flagged", reason}`
12. Reject: reason sheet (required) → `POST {status:"rejected", reason}`
13. Buttons only when `can_decide: true` (list card and sheet); `read_only: true` or `own` → no buttons, just the facts
14. Answer handling: `ok` → website `message` as a soft toast, sheet closes, list + Home strip + tab badge refresh; `ok:false` → `errors[]` lines as given; `wait:true` → clock resumes with the given seconds
15. No answer / network drop on a decision → retry with the SAME Idempotency-Key (never a second decision)
16. Photos: `GET /checking/{module}/{id}/photos` → thumbs (`.../photos/{id}/thumb`) in a glass strip → full-screen view with swipe; photo bytes only in memory; expired link (30 min) → re-read the list
17. Internet off: decision buttons disabled with "Internet nahi hai"
18. 403 on `/checking` (no right) → the tab shows the `detail` line, no list; Home strip hidden (Phase 1 rule)
19. Register / report row → entry (`GET /entries/{module}/{id}`) with `read_only: true` shows no decision buttons (re-check of Phase 2 entry view)
20. Liquid look: cards in very light glass with type-tinted icon bubble; ring + chips per design system; Dark theme
21. Phase self-check (when the server answers): Owner, Checker (9111107303) and Site Supervisor (9111107302); writes only in ST7301

## Functional requirements
- REQ-102 [event] When the Checking tab opens, the system shall show All Pending = `GET /checking?status=unchecked&page=1&limit=25` with that answer's `total`, type chips and entry cards in the website's order (Home strip and tab badge keep `GET /checking?limit=1` `total`, guide §13.5).
- REQ-103 [event] When "2nd Opinion" is selected, the system shall reload the list with the flagged status filter.
- REQ-104 [event] When a type chip is tapped, the system shall reload the list with `type=<key>`.
- REQ-105 [event] When search text is typed, the system shall reload the list with `search=` after 400 ms of no typing.
- REQ-106 [event] When the list is scrolled to its end and `next` is set, the system shall load the next page.
- REQ-107 [state] While the list is empty, the system shall show "No unchecked entries pending verification." on All Pending and "No entries need 2nd opinion right now." on 2nd Opinion.
- REQ-108 [event] When an entry card is tapped, the system shall open its sheet with `facts`, `lines`, `edits` and `status`.
- REQ-109 [event] When an entry sheet opens, the system shall call `POST /checking/{module}/{id}/open` with a new `session_id`.
- REQ-110 [state] While `remaining_seconds` is above 0, the system shall show the countdown ring on a disabled Check button.
- REQ-111 [event] When Check is tapped, the system shall ask for confirmation before sending `{status:"checked", confirmed:true}`.
- REQ-112 [event] When Flag or Reject is confirmed with a reason, the system shall send `{status, reason}`.
- REQ-113 [unwanted] If Flag or Reject is sent with an empty reason, then the system shall show "Please add a reason" and send nothing.
- REQ-114 [always] The system shall send a new `Idempotency-Key` with every decision.
- REQ-115 [unwanted] If a decision gets no answer, then the system shall retry with the same `Idempotency-Key`.
- REQ-116 [always] The system shall show decision buttons only when `can_decide` is true.
- REQ-117 [state] While an entry is `read_only`, the system shall show no decision buttons.
- REQ-118 [event] When a decision answers `ok`, the system shall show its `message`, close the sheet and refresh the list, the Home strip and the tab badge.
- REQ-119 [unwanted] If a decision answers `ok: false`, then the system shall show every `errors[]` line as given and keep the sheet open.
- REQ-120 [unwanted] If a decision answers `wait: true`, then the system shall restart the countdown from the given seconds.
- REQ-121 [event] When an entry has photos, the system shall show their thumbs and open a full-screen swipe view on tap.
- REQ-122 [unwanted] If a photo link has expired, then the system shall re-read the photo list once and show the new link.
- REQ-123 [state] While there is no internet, the system shall disable decision buttons with "Internet nahi hai".
- REQ-124 [unwanted] If `/checking` answers 403, then the system shall show its `detail` line on the Checking tab with no list.
- REQ-125 [always] The system shall keep Checking data and photos only in memory and drop them on Darshan.

## Quality requirements
```
Q-15  Tag: Safety.OneDecision
      Scale: decisions saved twice for one tap (network retries, double taps)
      Meter: 20 decisions with forced drops in ST7301; website Checking history
      Must: 0
      Plan: 0
Q-16  Tag: Parity.WebsiteRules
      Scale: entries where app button presence differs from the website's (own entry, own first flag, final rejected, checker vs owner)
      Meter: 30 entries compared app vs website as Owner and Checker
      Must: 0
      Plan: 0
Q-17  Tag: Speed.ChecklistOpen
      Scale: ms from tab tap to first 25 cards drawn after the answer
      Meter: Expo web timing, median of 5
      Must: 300
      Plan: 150
Q-18  Tag: Look.Checking
      Scale: owner's verdict vs guide-5/looks/checking-flow.jpg parts + design system
      Meter: human screenshots Light / Dark
      Must: "beautiful"
      Plan: "perfect"
```
