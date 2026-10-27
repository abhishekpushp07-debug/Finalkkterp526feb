#159 — Restore ordinary work; keep evidence review separate (2026-10-27)

User: “Unvlock kro kaam kaise krenge bhai aise me hadd hai . Aur aise bevakufiyan kahi kiye ho ? Ye hai world bedt ki kaam hi na krne de ?”

The blanket P2block was introduced by the previous implementation, not requested
by the user. Restore legitimate commercial-deal bookkeeping and actual collection;
document/evidence pending is a NON-BLOCKING review state, never false certification.
No fictitious invoice generation, GST-credit creation or unsupported automatic cash.
Original20000−15000=5000, Officecommission and actualcollection-onlycash retained.

## Recent-change usability review (not a claim to audit every ERP workflow)
- P2: unconditional409 +disabledNewDeal/CreateDeal +hiddenAddReceipt: REMOVE.
- P2 bank/UPI receipt had no bankselector despite loadingaccounts: expose it; validate
  tenant's bank;cash doesnotalsohitbank. Keep dates/finiteamounts/remainingdues/roles.
- P2 UIroundedpercentagecommission towhole rupees: match2decimal financialvalues.
- FD normalClose prefilled ORIGINALprincipal afterpartialrelease, or100forrecordonly:
  prefill remainingfundedprincipal /0recordonly. Do not weakenfinancialcloseequation.
- BG requiresactualpledgedcollateral afterpartialrelease but UIcouldnotsupplyit:
  expose optionalactual lienamount;blank retainslegacyfullprincipal rule, neverguessratio.
- Equipment arbitrary one-assignment-per-day and charge-based reassignmentblock:
  allow same-day changes, preserve eachsavedexpense's immutableassignmentreference.
- Equipment historiccharges without an assignment, or overhead/differentcostsite,
  must not becomeunrecordable: retain explicitlyenteredauthorizedexpense site,
  record assignmentcontextwhenavailable, warnnon-blockingwhereevidenceunknown/different.
  This is not inventedutilization orautomatic costredistribution.
- KEEP actualtenant/sitepermissionchecks, duplicatecash/reversalguards, net-due
  limits, FDliencoverage, finiteamounts, loan principal timeline checks, and unsafe
  history rewrites protections. Futurecurrent-state assignment is not a scheduler.

## Proof before completion
Real public newdeal→partialcollections→closed withsource/bank/cost invariance and
retry.20000gross/15000commission/5000collected;bankopening1000→6000, commissioncost
15000Office, no15000cashoutflow or20000bankcredit. Recordedevidence pending doesNOT
block saving. Separatecash/UPI modes andinvalid overcollection/foreignbank guards.
Use dedicated taggedtrialmanifest, one-time setup, readonly reruns. Test browser
actualsubmission at1920x800/390x844. Confirmsame-dayequipment/note-edit snapshots,
historicchargewarning,FDprefill/BGlienfield. Update old tests enforcingwrongblanket
block or wrongsite-assignmentassumptions; doNOT turntheirpreviousdeniedrequests into
newwrites againstfrozen156sources. Fullregression aftertargetedfixes.