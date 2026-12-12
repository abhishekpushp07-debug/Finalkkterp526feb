# Publish checklist — January 2027 (SitePe owner)

Made 11 Dec 2026 after the Phase 1 release gate in Preview. Only the owner publishes. Nothing here writes to Live before you press Publish.

## A. Preview gate (done 11 Dec 2026, re-run the same day you publish)
- [x] Phone reports: `GET /api/owner-app/v1/check` in ST7301 and WA2606 — every report OK (48 reports with checks, 398 + 373 checks; 73 reports / levels built).
- [x] Client portal: TEST billpe Preview Client → Run check → "sab theek", all 14 reports "Numbers barabar".
- [x] Website books: safety net `pre_v41` vs `post_v41` — no status change, no company leak, no slower page; only expected changes (new test photos, opened-entry counters, activity logs).
- [x] Dashboard: every Current Status drilldown and every Company Insights drilldown opens; its total = the card (Govt Receipt GST / TDS / Retention / Other now count reversals too).
- [x] Jaanch safety proof (`test_reports/safety_net/jaanch_proof_v41.json`): whole database unchanged after Jaanch, never visible to others, server stop mid-Jaanch fully undone.
- [x] Phone security: Emergency Lock / Open, Unlink, person stopped / PIN changed, direct website writes blocked (403), 8-hour sign-in.
- [x] 12 Dec additions (Preview, ST7301 only): 6 new phone Creates (`check_dec12_c.py`), drafts contract (`check_dec12_d.py`), phone review fixes (`check_dec12_b.py`), salary safety (`check_dec12_a1/a3/a5.py`) — all BAD 0.
- [ ] Settings → Android app → "Jaanch: sirf checks": leave it as you want it on Live (OFF = Jaanch shows the website's figures, ON = only form checks).

## B. Publish day
1. In Preview, run the gate again: Settings → Client Portal → TEST billpe Preview Client → **Run check** (must be "sab theek").
2. Press **Publish**. Preview data does not go to Live.
3. On Live, sign in as Owner and open Dashboard, Bills, Payments, Checking once (pages open, numbers show).
4. Settings → Android app → **Download guide (.zip)** from Live → give it to the App Agent (guide **4.2.0**: 13 Creates, drafts, Light / Dark look with 10 pictures).
5. billpe.com: follow `06-JANUARY-HANDOVER.md` inside the Client Portal guide zip downloaded from **Live**.

## C. First week of January
- 1 Jan: real entries start. Phone app users: link phones (Settings → Android app), give Create rights as on the website.
- From 2 Jan: night jobs and the night portal Check run by themselves; look at Settings → Client Portal and the Checking count once a day.
- Anything red: do not change data by hand — note the screen and the time and ask for a fix.
