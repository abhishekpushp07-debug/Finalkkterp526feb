# Phase 3 journeys — Checking Dashboard

Setup as Phase 1. Writes ONLY in ST7301 (or WA2606). Figures are random test data.

- id: JRN-53
  steps: As Owner open the Checking tab.
  expected: Title "Checking" with the same total as GET /checking?limit=1; type chips with counts ("All" first); entry cards (type, number, date, site, party, amount, by, status) in the website's order; tab badge = same total.
- id: JRN-54
  steps: Switch to "2nd Opinion", then back to "All Pending".
  expected: The bubble slides; 2nd Opinion shows only flagged entries with their flag reason and who flagged; or "No entries need 2nd opinion right now." when none.
- id: JRN-55
  steps: Tap a type chip (e.g. Payment), then type part of a party name in search.
  expected: List reloads with type=<key>; after a short pause it reloads with search=…; counts on the chips stay as the pipeline gives.
- id: JRN-56
  steps: Scroll to the end of the first 25 cards.
  expected: The next page loads (page=2) without duplicates.
- id: JRN-57
  steps: Open an entry the Owner did not make.
  expected: A sheet with facts (labels as given, money formatted), lines, edits (if any), photos strip (if any); POST …/open was sent with a session_id; the Check button shows a 30-second ring and is disabled until 0.
- id: JRN-58
  steps: When the ring reaches 0 tap Check, then No; tap Check, then Yes.
  expected: No sends nothing; Yes sends status checked with confirmed:true and an Idempotency-Key; the website's message shows; the sheet closes; list total, Home strip and badge drop by one.
- id: JRN-59
  steps: Open another entry, tap Flag, leave the reason empty and send; then type a reason and send.
  expected: Empty → "Please add a reason", nothing sent; with reason → flagged saved, the entry now appears under 2nd Opinion with that reason.
- id: JRN-60
  steps: As the Checker (9111107303) open that flagged entry under 2nd Opinion; as the Owner (who flagged) open it too.
  expected: Checker sees decision buttons (can_decide true); the Owner who flagged it sees none (website rule: own first flag needs a second person).
- id: JRN-61
  steps: Open an entry the Owner made himself (own).
  expected: No decision buttons; facts still shown.
- id: JRN-62
  steps: Intercept a decision to answer {ok:false, errors:["Entry already checked"]}; then {ok:false, wait:true, remaining_seconds:12}.
  expected: First shows that line and keeps the sheet open; second restarts the ring at 12 s.
- id: JRN-63
  steps: Intercept the first decision POST to drop the connection, let the app retry.
  expected: The retry carries the SAME Idempotency-Key; only one decision is saved on the website.
- id: JRN-64
  steps: Turn the network off with an entry sheet open.
  expected: Decision buttons disabled with "Internet nahi hai".
- id: JRN-65
  steps: Open an entry with photos; tap a thumb; swipe.
  expected: Full-screen photo view with swipe; closing returns to the sheet; nothing saved on the phone.
- id: JRN-66
  steps: As the Site Supervisor (9111107302, no Checking right if so configured) open the Checking tab.
  expected: If /checking answers 403: its detail line, no list, no Home strip; otherwise only his sites' entries.
- id: JRN-67
  steps: From Bills Register open an entry (row → entry view).
  expected: read_only entry: facts only, no Check / Flag / Reject.
- id: JRN-68
  steps: View the Checking tab, an entry sheet with the ring, the reason sheet and photos in Light and Dark.
  expected: Very light liquid glass look matching the design system and the parts of guide-5/looks/checking-flow.jpg; nothing clipped. (human)
