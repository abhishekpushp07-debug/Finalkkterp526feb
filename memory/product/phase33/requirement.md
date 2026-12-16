# Phase 33 — Speed and weight

Master plan · pockets 326–350 · Mode S (snapshot/offline; live parts only when preview awake). Rules: no figure/rule/flow change; each fix its own pocket; offline suite + unit tests stay green; release growth recorded.

## Pockets
1. Baseline: cold start to Darshan, Darshan→Home, Home→report, register scroll fps, memory — web perf + bundle stats
2. Bundle analysis: biggest modules; remove dead code/unused deps (dev proof)
3. Lazy-load heavy screens (books, masters, story viewer) without behaviour change
4. Image weights: Darshan, silk, icons — WebP/AVIF sizes, no visible loss
5. Font subsetting (Devanagari + Latin only what is used)
6. List virtualisation audit (FlashList sizes, keys, recycling)
7. Memo/selector audit on Home and reports (render counts)
8. Network: request dedupe on rapid taps, abort on leave
9. gzip/br accepted (Accept-Encoding) — ready for the website's compressed answers
10. Startup work deferral (fonts, heartbeat after first paint)
11. Animation thread audit (all Flux on UI thread)
12. Memory leak check: 50 open/back cycles
13. Large register (bank-book 2,280 rows) scroll and paging time
14. Universal book outline time
15. Release bundle size report before/after
16. Low-end profile (CPU 4× slowdown) numbers
17. SPEED.md
18. Fix pockets
19. Fix pockets
20. Fix pockets
21. Fix pockets
22. Fix pockets
23. Fix pockets
24. Re-measure
25. Wrap-up

## Functional requirements
- REQ-760 [always] The system shall keep every behaviour and figure unchanged while becoming faster or lighter.
- REQ-761 [always] The system shall keep the offline suite and unit tests passing after every pocket.

## Quality requirements
```
Q-760  Tag: Phase33.Findings
       Scale: open findings at phase end
       Meter: phase report doc
       Must: 0 critical
       Plan: 0
```
