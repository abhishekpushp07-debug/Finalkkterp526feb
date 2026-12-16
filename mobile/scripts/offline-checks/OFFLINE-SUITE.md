# Offline suite (Phase 30)

The saved checks (`/app/.emergent/scripts/checks/*.mjs`) run with the website unreachable:

```
cd /app/mobile
node scripts/offline-checks/run.mjs            # all 81; LANES=3 by default, OUT=/tmp/offline-checks.json
node scripts/offline-checks/run.mjs p7- p26-   # only names containing these
```

A check either **PASSes**, **FAILs** (a real difference in the app's behaviour), or is **`live only`**. A `live only` check needs an answer that is neither recorded nor buildable from the guide, so it is listed with its reason and not run (REQ-702).

## Where the answers come from (in this order)
1. **The snapshot** `.snapshot/<company>/<role>/` (see `SNAPSHOT.md`): the exact `path?query` the app asks, per signed-in company and role. A 250 ms delay imitates the network.
2. **`fixture` answers** in `run.mjs`. Each is built from recorded answers or guide lines and labelled in the code:
   - **Master lists** (`mastersList`): the recorded pages of a master (pipeline §masters `{master, rows, next, total, can}`), filtered by `q` / `status`, with `fx:<offset>` cursors.
   - **Extra master rows:** the 3 rows the checks name by id (item `3a2012b9…`, unit `bc1e05e5…`, party `885c125c…`) sit past the recorded first page. They are added in the recorded row shape and marked `_fixture`.
   - **List searches** (`listSearch`): the recorded unfiltered list (`?search=&limit=50`) filtered by name, as the website does.
   - **Rejected join:** sign-in for the rejected Phase 26 join person answers 403 "Your account has been rejected", as seen live on 2026-12-14 (test_credentials).
   - **Checking `/open`:** POST `/checking/…/open` is never recorded (it starts a review). It is built from the recorded entry plus a recorded review clock.
3. **The guide samples** (`samples.mjs`, `/app/docs/owner-app/samples`), with their "… N more" placeholders removed.
4. Anything else: 404 `Not found`. Writes are answered `Sample mode: not sent`, unless the check intercepts them itself.

Sign-in (`/api/auth/*`) is always answered by the runner. The runner aborts every other call to the preview host, so nothing reaches the website.

## Check changes (data selection / timing only; app-behaviour assertions unchanged)
- `p28-elastic-pull`: the idle probe looks once more after 1.5 s when it lands while the previous screen's string is still fading (same `> 0.05` assertion).

## `live only` (22): what still needs the website
- **They call the website themselves (9)**: link codes, unlink, row stamps (`request` fixture). door-open-errors-and-away, link-and-open-pin, p26-linkcode-path-session-rules, p27-darshan-glass-keypad-link, p8-keypad-link-privacy-fontscale, settings-unlink-no-yes, website-unlink-returns-darshan, p7-item-409-then-status-fresh, p7-item-add-resend-change-409-band.
- **Website answers to writes (4)**: p7-item-band-chalu (status), p7-plus-unit-add-nostatus-delete (add / delete), p7-party-bank-account-add, p8-409-back-fresh-stamp (409 on a stale stamp).
- **Answers not recorded (6)**:
  - p23-checking-decision-intercepts-offline-photos: the `/open` review session.
  - p23-checking-ring-check-flag-own: KR00063.
  - p23-report-check-errors-unknown-block: `/check` with filters.
  - p4-memory-cleared-after-away and p4-party-dues-reset-concurrent-choices: site-filtered answers.
  - p4-dates-400-and-drill-params: the website's 400 line.
- **Live comparisons / jobs / binaries (3)**:
  - p23-checking-list-switch-chips-paging: totals against fresh reads.
  - p6-prepare-outline-chapter-files: the book job.
  - p6-subcontract-file-block: PDF.

Refresh the snapshot while the preview is awake (`record.py`) to turn the "not recorded" ones into runnable checks.
