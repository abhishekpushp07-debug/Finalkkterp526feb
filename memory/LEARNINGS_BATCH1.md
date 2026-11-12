# Batch1 learnings
- Loans: always `/api/loans-v2`. `POST /api/loans` is legacy (db.loans) and invisible to every report.
- Trade/supplier regression tests must run via `tests/batch1/run_trade194.py pytest <files>`; plain pytest mutates journals/evidence.
- Frontend is served from a static build (`yarn build` needed after edits).
- New actionable UI elements need entries in `frontend/src/services/controlPolicyManifest.json`.
