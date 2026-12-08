# Simplicity programme learnings
- 2026-12-08: "not called by the website" is not "dead". Before removing an API, grep the WHOLE backend app code for its path string (in-process callers): site_inactive_proof.REPORTS reads /api/dashboard/company-insights/insights_v1 on every site status change. Insights v1 stays.
- A dead module = no import anywhere + not mounted (check app.routes before/after; route count must match).
- Frontend: a changed onClick needs its controlPolicyManifest key moved (plugins/explicit-access-plugin.cjs hashes the handler).
- React useId suffixes (_r_xx_) in auto test ids vary per run: ui_parity normalises them.
