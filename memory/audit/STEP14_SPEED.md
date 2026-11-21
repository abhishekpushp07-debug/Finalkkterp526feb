# Step 14 — API ki raftaar (2026-11-21)

Tools: `tests/phase2/sequential_timing.py` (ek-ek karke, browser jaisa), server ke PERF log (`Server-Timing`), `tests/phase2/profit_parity.py` (pehle = baad).

## Number (preview, chhota data)
| Naap | p50 | p95 | p99 | max |
|---|---|---|---|---|
| Server ke andar (4,270 requests) | 6 ms | 47 ms | 133 ms | 563 ms |
| Browser se ek-ek (451 GET, network ~120 ms sahit) | 141 ms | 216 ms | – | 1.15 s |

Sweep mein 4 parallel threads par kuch requests 12–68 s dikhin; usi waqt server ke andar sab < 2 s the aur akele chalane par 0.13 s. Yeh preview ke bahar wale gateway (Cloudflare/LB) ki line thi, app ki nahi. Production (Elite, 2 copies) par naap Step 21 mein.

## Sabse dheemi aur theek kiya
| Request | Pehle | Baad | Kya kiya |
|---|---|---|---|
| `/api/reports/site-profit` (NI0901) | 298 ms | 170 ms | profit engine har site ek-ke-baad-ek → ab 6 ek saath (same formula, same order). Number byte-for-byte same (FU1750 + NI0901, 3 reports) |
| `/api/reports/projects/site-performance` | 313 ms | 182 ms (dobara khulne par cache) | same + revision-bound report cache |
| Dashboard/company insights, expense reports | 250–400 ms | – | sab < 0.6 s; badi company par Step 21 mein dobara |

Tay samay (target): list/master < 300 ms, report < 1.5 s, export < 5 s (server ke andar, 10k entries tak).
