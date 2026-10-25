# Capacity measurement protocol — preview only, not a production guarantee

## Safety and scope
User explicitly requested millions of documents and2,000concurrentusers. This protocol measures authenticated API/data capacity, NOTsignup/loginthroughput. Existing24personstoryJO2026 mustremainuntouched. Storageintegrationstillblockedbyplatform-managedcredential; nevermockit.

Use one disposable company createdthroughnormalAPI: **Load Capacity Laboratory (SYNTHETIC TEMPORARY)**, ownerphone9000999000, owner_digits_4=2600 → **LO2600**. Reuse only ifmanifestmatchesitsidentity. NeveruseJO/GC/XXorproduction. RealAPI-createdowner isprovisioningonly, NOTsharedloadidentity.

Verify externalURLiscurrentfrontend.envpreview URL andMongo hostislocalpreview. FullpreloadbackupandJOtransaction/masterfingerprints. RecordbaselineCPU/RAM/disk/DB/indexes. Podobserved2CPU/8GiB; generatorandapplicationco-located, a limitation toreport.

## Dataset (exact business-document count ≥2,000,000)
Use deterministically linked, explicitly tagged synthetic templates basedonvalidAPIshapes; this is BULK SYNTHETIC capacitydata, NOTevidenceofbusinesswritecorrectness. Everydocumenthascompany_id,fixture_run_id,is_load_fixture.

| Collection | Count | Values and linkage |
|---|---:|---|
| bills | 600000 | each10materialunits×10=100; validparty/site/item/user; first400000paid100 |
| stock_transactions | 600000 | exactlyonebill_receive linkedtoeachbill; same10units/value100 |
| payments | 400000 | 100bankpayment, one validbillrefeach; supplierparty matchesbill |
| govt_receipts | 200000 | gross200−deductions20=net180, sameoperatingbank |
| expenses | 200000 | cash-only10, no bank ID; validsite/category/user |

Use1000parties,1000materialitems,6sites acrossvalidprojects,1bankopening10000000. Eachpartyhas600bills/400paymentsbybalancedindexpartition → independentdue20000. Globalbilled60000000,paid40000000,supplierdues20000000; stockquantity6000000/value60000000; bank10000000+36000000−40000000=**6000000**. Cash-onlyexpenses2000000mustNOTreducebank. Additionalderivedstock/master/userrecordsarenotcountedaspartof2millionclaim.

Streamboundedbatches(≤1000), preserveindexes, no2millionobjectPythonlist. SeedvalidFKs and sourceidentities. Recordexactcounts,bytes,indexsizes,andqueryexecutionStats; estimatedcounts alone insufficient. Guarddiskfree≥1GiBandmemory<85%limit; stopcleanlyifbreached. Keepfixtureforbaseline→fix→retest, thenremoveONLYthiscampaignrecordsattheend. Neverdropwholecollections/indexes/DB.

## 2,000 identities
2,000 distinct approved, NONadmin loadusers, ownuserIDs, onelegitloadcompany, realdesignations/permissions. SyntheticbulkidentityprovisionisallowedONLYforthisisolatedcapacityfixture. Useexistingappcreate_access_token helperandexactclaims/signingkeyfromenvironment; realmiddlewaremustloadthem. Noauthoverride,newkey,algorithmchange,rate-limitdisable,fakeIPorowner-tokenreuse. Do notlog/committokens; keepinmemory (iftoolrequiresfile,outsidegit0600,deleteafter). Atleastget/auth/meproveappropriateidentity/tenant; randomsampleplusall2000distinctusercountinmanifest. Signinghelperfixtureissuance is NOTloginthroughput. Documenttestcredentialpatternwithouttokens.

## Workloads and proof
- Preflightnewbankledger,reversalidempotency/immutability,Dev403andcross-company404; do notgenerateextrafinancialprobesinJO.
- Bank/party/dataassertions onseededdatasetbeforeload. AnywrongnumberisFAIL, notperformancesuccess.
- Useexistingrealapplicationroutes, neverlightweightfakeprobeendpoint. Discoveractualdashboardroutefromfrontend/OpenAPI/source.
- Intendedmix:70%boundedtransactionlists(include_total=false),10%billdetails,10%dashboard/KPI,5%bankbook,4%partyledger,1%valid₹1cash-expensewrites. Keepwriteidentitiesauthorizedandseparatelycountcreatedrecords; novalidationbypass. Trackgeneratedwritesincrementallyandcheckduplicates/noorphans.
- Deterministicthinktime1–3sec, prewarm, ramp10→50→100→250→500→1000→2000VU. RealactivevirtualusersandACHIEVEDmaxinflightrequestsareseparatemetrics. A2000taskqueueisnot2000servedusers. RecorddistinctuserIDsobservedperstagewithouttokens.
- Atleast30sperstage, target2000VUholdup to180sifresourcespermit. Ashorttestisnotsoakcertification; recorddurationexactly. Everyforegroundexecution≤300s; separateexplicitstagesifneeded, don'tclaimunbrokenlongsoakfromseparateprocesses.
- Reportper-routep50/p95/p99,throughput,HTTPstatus/errorbreakdown,clientqueuevsserverlatency,CPU/RSS/DBpool(ifobservable),healthrecovery,resourceabortreason. ProposedSLOinteractivep95<2s,writes<3s,unexpectedfailure<1%,ZEROwrongmoney/leaks/duplicatewrites. Analyticalroutesreportedseparately,NOTaveragedaway.
- Stoponunreachablehealth,>85%memory,freeDisk<1GiB,sustained>5%unexpectederrors,orobviousresourcecollapse. Ifastagecannotberun,markNOTREACHEDratherthanpass/failat2000.
- Afterperformance,verifyJOsemanticfingerprintunchangedandstrictPhaseBbank/salary/stockassertionsstillpass. CleanupfixtureONLYaftermainreview/fix/retest; revoke/cache-invalidateidentityaccessandremoveanytokenfiles. Capturepostcleanupcounts.

## Evidence rules
PersistentuniqueRUN-IDartifacts in`test_reports/capacity/`. PreserveBASELINEandPOSTFIXseparately. Verification-onlyrunsMUSTNOToverwritebursttimingswithzeros (iteration95mistake). Includeexactcommands,hardware,configuredVSachievedconcurrency,datasetcounts,measuredintervalandknownlimits. No claimworld-best/productionready/2000-usercapacityunlessactuallysupportedbymeasurements. Nootherprovider/productionloadorcostlyexternalAPIcalls.