# Phase 75 — dark, accessibility, speed, full regression, sign-off

- Container restarted mid-phase (all /tmp wiped); scripts now live in scripts/p75 (names75, open75, calm75, jumpq, reveal, signoff75).
- App fixes: Chips.tsx (44 px tap areas, pill 32), Explain.tsx (ⓘ row 44 tall, −6 margins, rowGap 12), TableParts.tsx (Table view pill in a 44 tap area; `up` variant for the pinned head so it never covers lines), Sticky.tsx (`up`), Sheet.tsx (scrim role button), headShrink.ts (ReduceMotion.System), Txt.tsx (web fit re-measures next frame: large text heroes uncut).
- keepPlace.ts reworked (Phase 74 regression in check65): anchor = first line wholly below the screen middle; stops when the person scrolls; no cascade (next auto page waits for ≥40 px scroll); MVCP stays disabled on the report list.
- Measures: contrast 0/0 (light/dark, 441 views each); names 4,495 tappables 0 issues; 1.3× 10 reports 0; open median 572 ms (prod export, 4×); fps 53.6 (4×); harness 0 differ; order/overlap 0; offline 83/0; units 213.
- contrast.mjs gained `--reports k/N` (reads /tmp/p75/screens.json — regenerate from .snapshot catalog).
