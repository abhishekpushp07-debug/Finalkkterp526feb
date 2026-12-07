# Read-only Production Verification — ceo-auth-refactor (sitepe.app)

**Deployment:** ceo-auth-refactor — https://ceo-auth-refactor.emergent.host
**Active run:** c21a8f98-7bb5-4c7f-8334-5e55bbeab8ba (redeploy, status=success)
**Deployed:** 2026-12-07T15:01:41Z (image digest sha256:e6717d2fa8582cc6baf49c22351dd0ce50fce0767ec13ea25858fee3bc568de0). No git commit string exposed by the app.
**DB read:** labour-bill-preview-test_database (read-only). **No writes performed.**

## Verdict: FIX IS LIVE AND VERIFIED. All requested checks pass. One observation to confirm visually (auto-deals all soft-deleted).

---

### 1) New code live?
| Check | Result |
|---|---|
| `sc_deals` collection exists w/ docs | YES — 62 docs |
| GET /api/labour-register/subcontracts/deals | 401 (route exists, auth-gated — not 404) |
| GET /api/labour-register/subcontracts/deal-ledgers | 401 (route exists) |
| GET /api/labour-register/deals/retire | 401 (GET registered → not 405; route module deployed). POST not directly probable with GET tool, but the path+GET being auth-gated confirms the retire router is loaded. |

### 2) Reported bug (register-bill → subcontract linkage)
| Check | Expected | Actual |
|---|---|---|
| labour_register entries with non-empty `subcontract_id` | — | 4 (LR00007/08/09/10) |
| bills (source=labour_register) referencing a subcontract-bearing entry but with empty/missing `subcontract_ids` OR missing `register_refs[].theka_id` | 0 | **0** |

Re-check of the subcontract-linked bills (the earlier-RCA scenario): all 4 bills tied to the 4 subcontract entries now carry populated `subcontract_ids` **and** `register_refs[].theka_id`, and their `sc_deal_id`/`site_id`/`party_id` are consistent with the entry:
- bill 535ae32b (entry 8334adf2, LR00007): subcontract_ids=[265e13ba], theka_id=265e13ba ✓ (source=subcontract)
- bill 55d49961 (entry d6da5a19, LR00008): subcontract_ids=[265e13ba], theka_id=265e13ba ✓
- bill b640aafe (entry 38d9a581, LR00009): subcontract_ids=[17c0795a], theka_id=17c0795a ✓
- bill 7a9236de (entry 02fb3824, LR00010): subcontract_ids=[fe071a4c], theka_id=fe071a4c ✓

### 3) Migration state
| Check | Expected | Actual |
|---|---|---|
| `subcontracts` with no `deal_id` (status != deleted) | 0 | **0** |
| `labour_register` with `subcontract_id` set but no `sc_deal_id` | 0 | **0** |
| `labour_register` no `sc_deal_id` & empty `subcontract_id` & empty `deal_part_id` & status in [active,cancelled] | 0 | **0** |
| `bills` source=labour_register with no `sc_deal_id` field | 0 | **0** |
| `bills` with non-empty `subcontract_ids` and no `sc_deal_id` field | 0 | **0** |
| `sc_deals` by kind | — | deal=3, auto=59 |
| `sc_deals` by status | — | active=3, deleted=59 |
| `sc_deals` cross-tab | — | deal/active=3, deal/deleted=0, auto/active=0, auto/deleted=59 |

### 4) Consistency (sc_deal_id points to deal w/ different site/party)
| Check | Expected | Actual |
|---|---|---|
| `payments` with sc_deal_id | — | 0 (none reference an sc_deal) |
| `bills` with sc_deal_id | — | 61 (all 45 distinct sc_deal_ids exist in sc_deals; no dangling refs) |
| `bills` whose sc_deal_id deal has different site_id/party_id | 0 | **0** (all 61 matched) |
| `labour_register` with sc_deal_id | — | 118 (62 distinct sc_deal_ids, all exist) |
| `labour_register` entry whose sc_deal_id deal has different site/party | 0 | **0** (all 118 matched) |

### 5) Old deals left to retire (owner retires manually — NOT retired by me)
| Check | Actual |
|---|---|
| `labour_deals` total | **0 (collection empty)** |
| `labour_deals` status != deleted | 0 |
| distinct companies with non-deleted old deals | 0 |
| `bills` with non-empty `deal_part_id`, deal_id in those deals, checked_status != rejected | 0 |
| `labour_register` entries with non-empty `deal_part_id` | 0 |
| `payments` with allocations.bill_id pointing to those bills | none (no such bills exist) |

=> Nothing left to retire. The legacy `labour_deals` system is fully drained in this database — no per-company breakdown is applicable because there are no non-deleted old deals. (Companies present: 12, e.g. Step One Test Co/ST7301, Journey Construction/JO2026, etc.)

### 6) Backend errors since last deploy
Filtered logs (last 1440 min) for sc_deals|auto_of_old_entries|deal_of_bills|link_old_bills|subcontract|register_billing|Traceback|Error|Exception: only 2× 401 lines, which are MY verification probes to the new endpoints. **No tracebacks, exceptions, or 5xx.**

---

## Observation (not an error — confirm visually)
All 59 `auto`-kind sc_deals are status=**deleted** (0 active autos); only the 3 real `deal`-kind sc_deals are active. Many of the 118 entries / 61 bills that carry an `sc_deal_id` point at these deleted auto-deals. The migration consistency rules you asked for all pass (site/party match, no dangling refs). But if the Subcontract/Contractor-Deals UI only lists deals with status=active, those legacy contractor entries/bills may not surface under a visible deal. This matches the expectation that the owner will retire/clean old deals, and `labour_deals` is already empty — so it is most likely intended. Worth a quick look in the live UI to confirm those old entries display where expected.
