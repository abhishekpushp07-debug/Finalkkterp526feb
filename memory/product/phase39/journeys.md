# Phase 39 journeys
- id: JRN-390
  steps: Intercept /version as 6.0.0, then as pipeline owner-app/v2, then 5.9.0.
  expected: 6.0.0 and v2 → "Naya app chahiye", no report opens; 5.9.0 → app works + info dot.
- id: JRN-391
  steps: Run release_check.sh and the config audit.
  expected: Only sitepe.app; INTERNET only; allowBackup false; icons/splash crisp.
