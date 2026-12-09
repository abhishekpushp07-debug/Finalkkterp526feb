# Safety net (plan 11 Dec 2026, Phase 1 A) — run around EVERY pocket

Read-only, GET only, straight to the local backend (server time). Owners of ST7301 and WA2606.

```
cd /app/backend/tests
python3 safety_net.py capture <label>            # golden numbers + speed (3 passes) -> /app/test_reports/safety_net/<label>.json  (~4 min)
python3 safety_net.py compare base_1211 <label>  # must print: money changed 0 | status changed 0 | leaks 0 | slower 0
python3 safety_net.py isolation <label>          # A's owner asks B's ids on every id-route (both ways): leaks must be 0
python3 scale_audit.py ST7301 <label>            # DB cost per request (Mongo profiler on only while it runs)
```

- Golden number of a request = every number of its JSON answer (time-like keys out): count + sum + order-free hash. File (non-JSON) answers are not compared.
- Two speed passes mark answers that move by themselves (volatile) — never a compare failure.
- Slower = the fastest new time is > 1.5x and > 50 ms past the slowest old time (cache noise proof).
- Every JSON answer is also scanned for any OTHER company's id (leak).
- Baseline: `base_1211` (ST7301 1,464 requests, WA2606 619). Repeat `base_1211b`: 0 / 0 / 0 / 0. Isolation `1211`: 481 cross-company id requests, 0 leaks.
- Fixed dates (2026-04-01 .. 2026-12-31, month 2026-11) so the numbers do not move with today's date; ageing-type numbers may still move day to day — read the diff before calling it a fault.
