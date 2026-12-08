# Active campaign handoff — 2026-10-24

## User direction / approvals
User wants genuinely linked 12-person (or24 where useful) journeys, no random bulk seeds masquerading as business proof. Approved wiping business records/masters in ALL PREVIEW companies while preserving company/user access. Production untouched. Additional goal: millions of documents and 2,000 concurrent users. Astra refers to the coding model, not the database; no migration. Respond Hinglish. Continue this approved work without re-asking scope.

## What happened and why earlier tests are not final evidence
First testing agent created/restored backups, reset preview six times while debugging, and generated basic cement/receipt/loan anchors. It falsely treated owner actions labeled with actor names as distinct-role workflows, made all staff SuperAdmin, and generated very little numeric report proof. Main inspected/rejected these claims. Destructive `test_connected_journeys_campaign_real_flow` disabled; legacy tests/conftest auto seeding now opt-in (DO NOT enable).

Iteration90 corrected staff designations using real APIs and tested actual permission/site/cursor boundaries,10tests passed. It also created three ₹100 Suresh payments plus various other probes, contaminating the story.

Iteration91 created dated services/subcontractor/payroll/FD/BG/P2/scrap scenarios. Source is a bulky1291line script with setup in fixture; do not blindly re-run. Defects: item first-match fallback, duplicate item names, broad remarks prefix, forced COMPLETE after weak assertions, wrong stock item probes. Most financial module reports remain unasserted. It also correctly reproduced wrong-positive-grand-total bill edit. `iteration_91.json` and `business/coverage.json` are partial/overstated, not approval.

Read-only RCA determined Suresh18080 vs18380 = three probe payments, and stock0/0 was wrong-item-ID selection; repeat Farida450→450 was a no-op, not stock failure. Never fix those by changing production formulas or combining unrelated same-name item IDs.

Iteration92 tested main's actual arithmetic/source-stock fixes. It added a zero-total bill and a stock-sync bill using Suresh's original cement item, polluting the story again; main diagnosed ₹21,080 ledger as ₹18,380 original +₹3,000 test bill −₹300 probes. Main repaired test to explicitly assert exact probe identities/amounts and fixed test to restore before-state in pytest finalizer. **11/11 focused regression tests now pass**, no skips. This proves current limited checks, not full journey completion.

## Current stable IDs / login
URL MUST read frontend.env; at checkpoint `https://kkt-construction-erp--0j3lwram.preview.emergentagent.com`.
GC0001 owner9000000001; staff9000000102..108, true roles in `/app/memory/test_credentials.md`; XX0000 owner1 for tenant control. Phone/company code only, no password. Pace auth, reuse sessions; never bypass limits.

GC company `d584ffa5-3c0f-5558-9f95-eda8944789ae`
SiteA `14603a2b-a620-4700-a858-2c0bece7c668`; SiteB `bffcc701-751e-450d-98af-238d9f50addd`
Suresh `322fae9e-30b3-41de-a646-a4aaebf9b46e`
Anchor bill `6186dd9b-ff86-49fb-9ad1-7f50569db718`, grand48380
Source challan `4ea1aac7-d579-4bc3-9cbf-9b882bb1de4e`
Originalpayments `3c235b4b-6eb6-4525-9ff4-35e5d20baafd`(10000advance), `dfc53379-ddf7-4f4e-951a-11ed9be02c37`(20000).
CJ90 ₹100 payment probes: `700f10bc-11db-4e5a-8bd3-234eec332bd6`, `5d83fc5f-e39f-407f-815a-9a5da1ebcf5c`, `59b873d0-637c-4446-95a0-35bccebcb6b3`.
CJ92 zerobill `d6e14754-cc38-4479-84f7-bc0309a9a50e`(adds5bags, ₹0dues), stockbill `0699c4c9-088e-4e8b-bb79-e2bd81b1fa86`(60bags×50=₹3000). These also affect physical stock; original50A15B is historical story-only, not current aggregate after probes. CURATE rather than falsely asserting65companytotal now.
Many item names are duplicated; take exact item IDs from their source transaction, not array[0]/name alone.

## Main app changes
- `transaction_validation.py`: NonNegativeAmounts, Decimal ROUND_HALF_UP per-line/total arithmetic validator used by bills/challans create/edit. Explicit tax jurisdiction/basis not inferred; supplied GST component consistency summed. Payment/expense amount>0; retention/due dates guarded onbill edit.
- `transaction_queries.py`: 200max bounded page, cursor BSONObjectId stable date/_id order, fetchlimit+1, optionalinclude_total=false, half/invalidcursors rejected, >10000offset rejected; five main transactionlists. Site scopes detail/create/edit/checking too. `transaction_indexes.py` registers13indexes inserverstartup.
- Auth approval/designation/member changes invalidate cache. CEO phone/code nowenvironment. Auth playbook alreadyobtained; don'treplaceauthentication.
- `stock_receipts.py`: edit upserts source stock_transactions items/site/date totals and resetscheckstatus. Called onlydirectbills (notconverted)andchallans. `stock_service.py` stillreadmodifywrite and stockclamping; concurrency/weightedvaluation/multi-documentatomicity ARENOT certified.
- `inventory.py`: scopedstockreads/multiledger; duplicate-name matching onlywhenlegacylinehasnoID; rejects >20000reportrows explicitly rather than silentlytruncating. Single-item wrapper has no decorator (previousagentflag); currentfrontendusesstock-ledger-multi. Avoid claimingdeadwrapperisimplementedroute.
- `object_storage.py`, rewrittenuploads: managedprivatepersistentuploads, dbuploaded_filesmetadata, tenant/entitypermissions,10MBextensions/emptyguard, softdelete, authlegacyread. No newdiskwrites. Integration playbook obtained; init POST `{emergent_key}`; object PUT/GET, X-Storage-Key.
- `privateFiles.js` authenticatedblobdownload; PrivateAttachmentTile; manager/viewer/checking links fixed; PreSubmitAttachmentsusesbackendenv. API keysneverbrowser.
- BillForm total_amount nowbase subtotal; BillDetail mobilecards (`BillLineItems`) versusdesktoptable, zerograndpreserved,nullishfallback, wrapperoverflowfixed. Login decorativeoverflowfixed.
- Backend core lint issues fixed (missingtimezone,duplicateimports,bareexcept). Many legacytestweakcatchpatternsstillexist; don'tcountold100%claims.

## Verified latest
Command `pytest -v /app/backend/tests/connected_journeys/test_iteration92_patch_regression.py --tb=short --junitxml=/app/test_reports/pytest/iteration92_verified.xml`:11passed,3.51s. Testaddsno newrecordsbydefault (`CJ92_ALLOW_SETUP` OFF); stocktestchanges60→100andrestores60withfinalizer. DoNOTenable setup orrerunolderseed suites.
`ruff check backend --select E721,F821,F811,E722`:pass.
`yarn build`:pass (ESLintWebpackPluginwarning preexisting). Appuses node scripts/static_server.mjs --dirbuild; sourceNOT hotserved, rebuild needed. No restart needed.
Desktop1920x800 actualbill₹48380 andmobile390x844 actual100bags/₹400/₹40000 screenshot verified; OVERFLOW=[] both. Finalmobile evidence `/root/.emergent/automation_output/20261024_220647_a58c51279aef/`; desktop `/root/.emergent/automation_output/20261024_220625_a49ec56b94bf/`. First resize screenshotshowedsidebar duringtransition; finalmobilefreshlogin confirmedproperview.

## Immediate credential boundary
Manageduploads currently503because EMERGENT_LLM_KEY absent in backend.env/process. INTEGRATION_PROXY_URL existsinprocess. Integrationsmanagerreturned universalkey, but persecurekeyrule main DIDNOTwrite/hardcodeit; never exposeit. Next user will be asked via `secrets__secrets_request` securecard to configure EMERGENT_LLM_KEY. Only then restartbackend (.envchangeallowed)andtestREAL upload→attach→downloadbytes→permissions→delete. No successfulupload is mocked or claimed.

## Remaining approved work
1. RealfileintegrationE2Eafterkeysetup.
2. Curate reviewable24-personstory, separateallregressionprobes andduplicates with explicit safeAPIoperations/manifest. No anotherglobalwipe; preservebackupsandoriginalexpectedmath. Addcleanindependentbefore/aftermonthledger expectations for allactorsandrealreports/export, notPOST echoes/counts.
3. Complete missingtrueNisha/Mohan workflows andallactorchecks; payrollJan/Feb, interest dateconventions, bank/cash, FD/BG, P2economics, timefilters/opening balances, budgets/workprogressandtax/retention semantics. Existingfixturesrepresentpartialstoriesonly.
4. Thenisolateddeterministic2m-docworkload, pagination/queryplans, realistic2000sessionramp/soak, achievedconcurrency+p95+p99+errors+CPU/RSS; no unsupportedguarantee. **NOTSTARTEDyet**. Preview2CPU/8GiB/disk~6GiBconstraint, monitor/stopgates. Report capacitylimits honestly, productionuntouched.
5. Existingproductionfactoryreset/deployandSiteLifecycle/CEOperformancebacklog are notactiveuntilrequested.