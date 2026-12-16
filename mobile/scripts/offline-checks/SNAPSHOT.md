# The website snapshot (Phase 29)

`/app/mobile/.snapshot/` is a recording of the preview test website's **READ answers**: what the app's GET calls got back. With it, the offline checks and dev work can run while the preview sleeps.

- **Test data only.** The answers come from the preview's test companies (ST7301 Step One Test Co, WA2606, TE3200 empty), with random figures. There are no tokens, PINs or phone keys in the files. Answers to the sign-in itself are never stored.
- **Never published.** `.snapshot/` is in `.gitignore` (the repo is public), and the Metro `blockList` in `metro.config.js` keeps it out of the bundle and the watcher.

## Layout
```
.snapshot/<company>/<role>/<path-encoded>.json   {path, status, headers (etag, content-type, retry-after, x-*), body, at}
.snapshot/<company>/<role>/manifest.json         {answers: {"<path?query>": {file, status, at, guide_version}}, updated}
```
`<path-encoded>` is the address after `/api/owner-app/v1`, URL-encoded (`/` → `%2F`). Long addresses are cut short and end with a hash.

## Refresh (only while the preview is awake)
```
cd /app/mobile
python3 scripts/offline-checks/record.py owner-core      # /version, /catalog, every list, every report default + /check
python3 scripts/offline-checks/record.py owner-checking  # Checking tabs (2 pages each, per type), 10 entries + photos list
python3 scripts/offline-checks/record.py owner-masters   # /masters and every master's rows, party bank accounts
python3 scripts/offline-checks/record.py errors          # a few 400 / 404 answers for the error-state checks
python3 scripts/offline-checks/record.py roles           # ST7301 Checker + Site Supervisor (their catalog, reports, Checking, 3 forced 403)
python3 scripts/offline-checks/record.py wa2606          # second company: catalog + 20 report defaults
python3 scripts/offline-checks/record.py te3200          # empty company: catalog + 10 report defaults
python3 scripts/offline-checks/record.py owner-deep      # levels (3 rows per open target, depth 3) + up to 5 next pages
```
- **What it sends:** only GETs. The one POST is `/api/auth/login`, for a token per person; tokens are kept in `/tmp/snapshot_tokens.json` (mode 600) for 50 minutes, so the 10-per-minute sign-in limit is never reached.
- **How it connects:** curl only, because Cloudflare refuses python urllib.
- **Phones:** none are linked.
- **Re-running:** answers already recorded are skipped. Delete a company / role folder (or its manifest) to record it again.
- **If the site sleeps:** after 3 answers in a row that are not answers (no reply, or an HTML 404 / 502), the step stops with `DOWN: …`. Everything recorded so far is already on disk.

## Use
`node scripts/offline-checks/run.mjs` answers each GET from the snapshot first: the exact `path?query` for the signed-in company and role (from the mocked sign-in). Non-report addresses also match on the path without its query. Anything missing falls back to the guide samples (`samples.mjs`). Writes are never sent anywhere.
