// INTENTION: Deterministic, idempotent seed for MongoDB (NO RANDOM).
// Run: TENANT_KEY=company_id mongosh "$MONGO_URI" scripts/seed_mongo_deterministic_v1.js
//
// SCHEMA NOTE: Existing data uses ObjectId _id + string "id" as logical PK.
// Seed data uses string _id AND also sets "id" = same value for FK compatibility.
// FK pattern: bills.site_id -> sites.id (UUID/string), NOT sites._id (ObjectId).

const TENANT_KEY = (typeof process !== "undefined" && process.env && process.env.TENANT_KEY) ? process.env.TENANT_KEY : "company_id";

const CFG = {
  tenants: 50,
  sitesPerTenant: 20,
  partiesPerTenant: 300,
  itemsPerTenant: 500,
  billsPerTenant: 20000,
  attachmentsTotal: 100000,
  batchSize: 1000,
  baseEpochMs: Date.parse("2026-01-01T00:00:00.000Z"),
  statuses: ["DRAFT", "APPROVED", "PAID", "CANCELLED"],
};

function makeTenantId(ti) { return "T" + String(ti).padStart(3, "0"); }
function makeSiteId(tid, si) { return "SITE_" + tid + "_" + String(si).padStart(3, "0"); }
function makePartyId(tid, pi) { return "PTY_" + tid + "_" + String(pi).padStart(4, "0"); }
function makeItemId(tid, ii) { return "ITM_" + tid + "_" + String(ii).padStart(4, "0"); }
function makeBillId(tid, bi) { return "BILL_" + tid + "_" + String(bi).padStart(7, "0"); }
function tsFromSeq(seq) { return new Date(CFG.baseEpochMs + (seq * 1000)); }
function pick(arr, idx) { return arr[idx % arr.length]; }

function bulkUpsert(coll, ops) {
  if (!ops.length) return;
  coll.bulkWrite(ops, { ordered: false });
}

const COL = {
  companies: db.companies,
  sites: db.sites,
  parties: db.parties,
  items: db.items,
  bills: db.bills,
  attachments: db.getCollectionNames().includes("attachments") ? db.attachments : null,
};

function ensureIndexes() {
  COL.sites.createIndex({ [TENANT_KEY]: 1, id: 1 }, { name: "ix_sites_tenant_id" });
  COL.bills.createIndex({ [TENANT_KEY]: 1, site_id: 1, bill_date: -1 }, { name: "ix_bills_tenant_site_date" });
  COL.bills.createIndex({ [TENANT_KEY]: 1, party_id: 1, bill_date: -1 }, { name: "ix_bills_tenant_party_date" });
  COL.bills.createIndex({ [TENANT_KEY]: 1, status: 1, bill_date: -1 }, { name: "ix_bills_tenant_status_date" });
  COL.parties.createIndex({ [TENANT_KEY]: 1, name: 1 }, { name: "ix_parties_tenant_name" });
  COL.items.createIndex({ [TENANT_KEY]: 1, name: 1 }, { name: "ix_items_tenant_name" });
  if (COL.attachments) {
    COL.attachments.createIndex({ [TENANT_KEY]: 1, entity_type: 1, entity_id: 1, created_at: -1 }, { name: "ix_att_tenant_entity" });
    COL.attachments.createIndex({ sha256: 1 }, { name: "ix_att_sha256" });
  }
}

print("SEED START | tenant_key=" + TENANT_KEY);
ensureIndexes();

// 1) Companies
{
  let ops = [];
  for (let ti = 1; ti <= CFG.tenants; ti++) {
    const tid = makeTenantId(ti);
    ops.push({
      updateOne: {
        filter: { _id: tid },
        update: { $set: { _id: tid, id: tid, [TENANT_KEY]: tid, name: "Company " + ti, status: "ACTIVE", created_at: tsFromSeq(ti) } },
        upsert: true
      }
    });
    if (ops.length >= CFG.batchSize) { bulkUpsert(COL.companies, ops); ops = []; }
  }
  bulkUpsert(COL.companies, ops);
  print("PASS: companies upserted");
}

// 2) Sites + 1 OFFICE site per tenant
{
  let ops = [];
  let seq = 0;
  for (let ti = 1; ti <= CFG.tenants; ti++) {
    const tid = makeTenantId(ti);

    // Office site
    seq++;
    const officeId = "OFFICE_" + tid;
    ops.push({
      updateOne: {
        filter: { _id: officeId },
        update: { $set: { _id: officeId, id: officeId, [TENANT_KEY]: tid, site_id: officeId, name: "Office (" + tid + ")", site_type: "OFFICE", status: "ACTIVE", created_at: tsFromSeq(seq) } },
        upsert: true
      }
    });

    for (let si = 1; si <= CFG.sitesPerTenant; si++) {
      seq++;
      const siteId = makeSiteId(tid, si);
      ops.push({
        updateOne: {
          filter: { _id: siteId },
          update: { $set: { _id: siteId, id: siteId, [TENANT_KEY]: tid, site_id: siteId, name: "Site " + si + " (" + tid + ")", site_type: "SITE", status: "ACTIVE", created_at: tsFromSeq(seq) } },
          upsert: true
        }
      });
      if (ops.length >= CFG.batchSize) { bulkUpsert(COL.sites, ops); ops = []; }
    }
  }
  bulkUpsert(COL.sites, ops);
  print("PASS: sites upserted (office included)");
}

// 3) Parties
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= CFG.tenants; ti++) {
    const tid = makeTenantId(ti);
    for (let pi = 1; pi <= CFG.partiesPerTenant; pi++) {
      seq++;
      const pid = makePartyId(tid, pi);
      ops.push({
        updateOne: {
          filter: { _id: pid },
          update: { $set: { _id: pid, id: pid, [TENANT_KEY]: tid, party_id: pid, name: "Party " + pi + " (" + tid + ")", type: pick(["SUPPLIER", "SUBCONTRACTOR", "STAFF", "LENDER"], pi), status: "ACTIVE", created_at: tsFromSeq(seq) } },
          upsert: true
        }
      });
      if (ops.length >= CFG.batchSize) { bulkUpsert(COL.parties, ops); ops = []; }
    }
  }
  bulkUpsert(COL.parties, ops);
  print("PASS: parties upserted");
}

// 4) Items
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= CFG.tenants; ti++) {
    const tid = makeTenantId(ti);
    for (let ii = 1; ii <= CFG.itemsPerTenant; ii++) {
      seq++;
      const iid = makeItemId(tid, ii);
      ops.push({
        updateOne: {
          filter: { _id: iid },
          update: { $set: { _id: iid, id: iid, [TENANT_KEY]: tid, item_id: iid, name: "Item " + ii + " (" + tid + ")", category: pick(["CEMENT", "STEEL", "SAND", "BRICKS"], ii), status: "ACTIVE", created_at: tsFromSeq(seq) } },
          upsert: true
        }
      });
      if (ops.length >= CFG.batchSize) { bulkUpsert(COL.items, ops); ops = []; }
    }
  }
  bulkUpsert(COL.items, ops);
  print("PASS: items upserted");
}

// 5) Bills (target: 1M)
{
  let ops = [];
  let seq = 0;
  for (let ti = 1; ti <= CFG.tenants; ti++) {
    const tid = makeTenantId(ti);
    for (let bi = 1; bi <= CFG.billsPerTenant; bi++) {
      seq++;
      const billId = makeBillId(tid, bi);
      const siteId = (bi % 25 === 0) ? ("OFFICE_" + tid) : makeSiteId(tid, (bi % CFG.sitesPerTenant) + 1);
      const partyId = makePartyId(tid, (bi % CFG.partiesPerTenant) + 1);

      const base = 1000 + (bi % 9000);
      const qty = 1 + (bi % 20);
      const amount = base * qty;

      ops.push({
        updateOne: {
          filter: { _id: billId },
          update: {
            $set: {
              _id: billId,
              id: billId,
              [TENANT_KEY]: tid,
              bill_id: billId,
              bill_no: "INV-" + tid + "-" + String(bi).padStart(7, "0"),
              site_id: siteId,
              party_id: partyId,
              status: pick(CFG.statuses, bi),
              bill_date: tsFromSeq(seq),
              grand_total: amount,
              created_at: tsFromSeq(seq),
              updated_at: tsFromSeq(seq),
            }
          },
          upsert: true
        }
      });

      if (ops.length >= CFG.batchSize) { bulkUpsert(COL.bills, ops); ops = []; }
    }
    print("PASS: bills upserted for " + tid);
  }
  bulkUpsert(COL.bills, ops);
  print("PASS: all bills upserted");
}

// 6) Attachments metadata (100k) optional
if (COL.attachments) {
  let ops = [], seq = 0;
  for (let i = 1; i <= CFG.attachmentsTotal; i++) {
    seq++;
    const tid = makeTenantId((i % CFG.tenants) + 1);
    const billId = makeBillId(tid, ((i % CFG.billsPerTenant) + 1));
    const attId = "ATT_" + tid + "_" + String(i).padStart(7, "0");

    ops.push({
      updateOne: {
        filter: { _id: attId },
        update: {
          $set: {
            _id: attId,
            id: attId,
            [TENANT_KEY]: tid,
            entity_type: "BILL",
            entity_id: billId,
            url: "https://cdn.example.com/" + tid + "/bills/" + billId + "/" + attId + ".jpg",
            sha256: "sha_" + tid + "_" + String(i).padStart(7, "0"),
            size_bytes: 150000 + (i % 50000),
            created_at: tsFromSeq(seq),
          }
        },
        upsert: true
      }
    });

    if (ops.length >= CFG.batchSize) { bulkUpsert(COL.attachments, ops); ops = []; }
  }
  bulkUpsert(COL.attachments, ops);
  print("PASS: attachments metadata upserted");
}

// Manifest proof
const manifest = {
  companies: COL.companies.countDocuments({}),
  sites: COL.sites.countDocuments({}),
  parties: COL.parties.countDocuments({}),
  items: COL.items.countDocuments({}),
  bills: COL.bills.countDocuments({}),
  attachments: COL.attachments ? COL.attachments.countDocuments({}) : 0,
};
print("== SEED MANIFEST (PROOF) ==");
printjson(manifest);
print("SEED DONE");
