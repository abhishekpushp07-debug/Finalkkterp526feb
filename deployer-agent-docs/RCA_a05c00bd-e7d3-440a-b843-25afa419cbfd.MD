# RCA — SitePe ERP: "no free-text vehicle box on Bill/Challan forms"

Deployment: ceo-auth-refactor (https://ceo-auth-refactor.emergent.host, also sitepe.app)
Active run: a05c00bd-e7d3-440a-b843-25afa419cbfd (type=replacement, SUCCESS)
Image: 287883095218.dkr.ecr.us-west-2.amazonaws.com/customers-app-3@sha256:0d061ff668e68a5103d21a741b98f1de854757e17fd5ad66353fc767f9749038
Build completed (CodeBuild BUILD phase): 2026-11-21 15:41:10 UTC · run promoted/completed: 2026-11-21 15:43:29 UTC
Frontend: Cloudflare (static served from R2). Entry bundle: /static/js/main.073b94d4.js

## Headline
The free-text Vehicle No box IS deployed to production and renders unconditionally. The reported "no way to type the vehicle by hand" is NOT a missing-build / failed-deploy problem. Most likely a stale cached frontend in the owner's browser, or the specific bill-from-challan flow (which intentionally shows challan refs read-only).

## Q1 — which build is live + does the bundle contain the strings
- Production runs the active run above. There is NO git commit SHA embedded in the pulled source (no .git, no version.json/build-info.json), so a commit hash cannot be reported; the identifier is the run_id + image sha + build time above.
- Build log of the active run shows it uploaded `static/js/main.073b94d4.js` to S3/R2 — i.e. the live bundle hash is THIS run's own output, not a stale artifact.
- IMPORTANT: this app uses route-based code splitting (named chunks ledger/dashboard/etc). The target strings are NOT in main.js; they are in lazy-loaded chunks. A full scan of all 140 JS files in /asset-manifest.json (fetched live from prod) found:
  - 'Gaadi ka number likhiye'  -> present (5 chunks incl. 1547.20b74037, 2053.2a4e6de2, 247.094cdccb, 2710.d3a2eec0, 6960.7cb75f46)
  - 'Gaadi ho to likhiye'       -> present (same 5 chunks)
  - 'bill-challan-vehicle'      -> present (same 5 chunks)
  - 'vehicle-no'                -> present (9 chunks)
  - 'Challan jodo' (BillChallanLines add btn) -> present (5 chunks)
- Source confirmation (eph sandbox, active run source at /app/scratch):
  - frontend/src/components/entry/ChallanNumbers.jsx defines VehicleNoField (free-text, testid vehicle-no, placeholder "Gaadi ka number likhiye, ya khaali chhodiye") and BillChallanLines (testid bill-challan-vehicle-{i}, placeholder "Gaadi ho to likhiye").
  - ChallanFormPage.js line 347 renders <VehicleNoField> unconditionally (no permission/role guard).
  - BillFormPage.js line 390 renders <BillChallanLines> for normal bill creation; line 388 renders read-only <ChallanRefsTable> when the bill is created FROM a challan (source_challan_id) — in that flow vehicle is inherited from the challan and not editable on the bill.
  - controlPolicyManifest.json entries for these components are visual-edit metadata, NOT a role gate.
- No data-testid stripping plugin in babel/craco config, so testids legitimately appear in the prod build.

## Q2 — production DB for company EG9708 (id 1d54d53f-ed4e-487f-94a8-04c3df9860e3)
- companies: EG9708 = "e.g.KKT Construction", created 2026-11-21T15:50:05 UTC (brand-new, ~7 min after go-live).
- challans for this company: 0. bills: 0. vehicles: 0. => No vehicle_no values because there are no documents at all for this company yet.
- db.vehicles collection is EMPTY across the entire database (count{} = 0, all companies) — the vehicle master has never had a row created.
- Across all companies: 24 challans have a non-empty vehicle_no (so vehicle_no does persist generally; sampled recent challans for other companies had vehicle_no=null i.e. left blank).

## Q3 — 4xx on POST /api/challans or /api/bills mentioning vehicle
- Last 24h: none. Only GET /api/challans (200) and GET /api/masters/vehicles (200, 15B empty list). No 400/422 validation errors referencing vehicle.
- Note: the live frontend still calling GET /api/masters/vehicles is consistent with either the Masters>Vehicles page, or clients running an older cached bundle (old dropdown-from-master UI). The new VehicleNoField is pure text and does not fetch the master.

## Conclusion / likely cause of owner's experience
1. The free-text vehicle field is present in the deployed bundle and renders unconditionally on the Challan form and on normal Bill creation. => Deploy/build is correct.
2. Most probable cause the owner sees the old UI: stale browser cache serving a pre-2026-11-21 bundle/index.html. Hard refresh / incognito should surface the free-text box.
3. Secondary: when creating a Bill FROM an existing challan, vehicle (and challan refs) are shown read-only by design (ChallanRefsTable); the editable free-text appears on direct bill creation (BillChallanLines) and on the Challan form. If the owner needs editable vehicle on challan-sourced bills, that is a product/code change for E1 — not a deploy fault.

## Not reproduced here
Could not run a full `yarn build` in the sandbox (OOM, exit 137) to diff hashes; relied instead on the active run's build log (which names main.073b94d4.js) + live asset-manifest scan, which together prove the live bundle is this run's output and contains the field.
