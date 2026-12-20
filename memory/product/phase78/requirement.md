# Phase 78 — Use the website's answers (as_of, hero, open, new labels, supplier advance) + re-check (25 pockets)

Goal: the website answered every WEBSITE-FINAL item (`../website-reply-20dec.md`, guide file `20-JAWAB-5.6.md`). Make the app use them, then re-run Check everything + cross-report comparisons on ST7301 and WA2606 (preview website) and produce a new NC list only for remaining differences. Context `../overview.md`. Version: phase-78.

## Functional requirements
- REQ-1220 [always] The system shall show `as_of` as "Abhi ka · 20 Dec 2026, 2:05 PM" quietly at the end of the report header area (replacing the phase-69 placeholder rule).
- REQ-1221 [always] The system shall use `columns[i].hero` / `items[i].hero` as the hero when present, else keep the phase-65/76 rule.
- REQ-1222 [always] The system shall honour `items[i].open` on tiles and `block.open` on whole tables (every line opens the same target with the open's params, no line filter); chevrons follow.
- REQ-1223 [always] The system shall show new columns/tiles/labels exactly as sent (e.g. "Opening added", "· this page", "Supplier advance (total me nahi)").
- REQ-1224 [always] The system shall show the expense.summary "Supplier advance — total me nahi" table as its own clearly separated section with a "total me nahi" badge, oldest first as sent, `age_days` lines over 30 in the website's red tone; the "30+ din purana" tile only when sent.
- REQ-1225 [always] The system shall show margin `null` as "—" (not 0%).
- REQ-1226 [always] The system shall show `*_count` values as counts (no ₹), in the chip row.
- REQ-1227 [always] The system shall show `_note` as the last line of the facts sheet.
- REQ-1228 [always] The system shall re-run Check everything (ST7301, WA2606) and all p70–p77 sense checks + CROSS-REPORT live, marking each old NC as resolved / explained / still different.
- REQ-1229 [unwanted] If a new difference remains, then the system shall write it in a fresh `WEBSITE-NEXT.md` in the same NC format (report ids, figures, difference, dates, priority).
- REQ-1230 [always] The system shall clear WEBSITE-FINAL items the website answered (mark done / explained) without deleting history.

## Quality requirements
```
Q-1220 Tag: Coverage.Hero
       Scale: website hero markers rendered as hero
       Meter: harness over all answers
       Must: 100%   Plan: 100%
Q-1221 Tag: Coverage.Open
       Scale: website open markers that navigate correctly
       Meter: harness click-through 60 targets
       Must: 100%   Plan: 100%
Q-1222 Tag: Money.Fidelity
       Scale: phone values differing from website
       Meter: verify harness 147+ screens
       Must: 0   Plan: 0
Q-1223 Tag: Trust.Recheck
       Scale: old NC items with a live verdict (resolved/explained/still)
       Meter: WEBSITE-NEXT / FINAL status
       Must: 23/23   Plan: 23/23
```
