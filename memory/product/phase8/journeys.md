# Phase 8 journeys — release readiness

Setup as Phase 1 for self-check; Live only for reachability (no login).

- id: JRN-122
  steps: Inspect the release bundle / config.
  expected: Base URL https://sitepe.app/api/owner-app/v1 in release; the preview host appears only in development config; package com.dharm.darshan; name धर्म; version 1.0.0 (1); allowBackup false; only INTERNET permission.
- id: JRN-123
  steps: curl https://sitepe.app/api/owner-app/v1/version without a token.
  expected: 401 (Live reachable); the agent never signs in on Live.
- id: JRN-124
  steps: Measure the release size estimate.
  expected: Under 40 MB including the 20 Darshan photos.
- id: JRN-125
  steps: Cold start on Expo web and (human) on a phone.
  expected: Darshan photo first; nothing of the app shows before it.
- id: JRN-126
  steps: PIN → Home timing (5 trials).
  expected: Skeleton at once; content in about 1 s on Wi-Fi (median).
- id: JRN-127
  steps: Run every Checklist line of guide pages 001–100 against the preview test website.
  expected: SELF-CHECK.md lists all 100 pages with pass / fail per line and a screenshot path; every fail is either fixed or a website-side item in pending.md.
- id: JRN-128
  steps: Privacy audit after a full session (link, open, reports, Checking, masters, books, Unlink).
  expected: No PIN / code / key / token / report data in logs or storage; only device_key + theme; cache empty after Darshan.
- id: JRN-129
  steps: Font scale 1.3× and reduce-motion on; walk Home, a report, Checking, Masters.
  expected: Nothing cut or overlapping; no animation with reduce-motion.
- id: JRN-130
  steps: Open STORE.md and the screenshot set.
  expected: Store text never names the company; screenshots Light + Dark of the 10 main screens are present.
- id: JRN-131
  steps: Owner: Publish → "Publish to Play store" → Generate new build; install; link from website Settings → Android app; open with PIN. (human)
  expected: App installs as धर्म, opens on Darshan, links and opens against Live with his own company.
