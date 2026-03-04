// INTENTION: C2 Mini deterministic seed (UUIDv5, no random, idempotent upserts).
// - Seeds companies, projects, sites (incl exactly 1 office per company), parties, items, bills.
// - All FK references use UUID string field `id`.
// - Safe: uses updateOne(upsert) with deterministic IDs.
// - Configurable: SEED_SCALE=mini|large (default mini)
//
// RUN:
//   TENANT_KEY=company_id SEED_SCALE=mini mongosh "$MONGO_URI" --file scripts/seed_mongo_deterministic_v2.js

const crypto = require("crypto");

const TENANT_KEY = (typeof process !== "undefined" && process.env && process.env.TENANT_KEY) ? process.env.TENANT_KEY : "company_id";
const SEED_SCALE = (typeof process !== "undefined" && process.env && process.env.SEED_SCALE) ? process.env.SEED_SCALE : "mini";

const SCALES = {
  mini:   { tenants: 10, sitesPerTenant: 20, partiesPerTenant: 80,  itemsPerTenant: 200, billsPerTenant: 2000,  batchSize: 1000 },
  medium: { tenants: 10, sitesPerTenant: 20, partiesPerTenant: 200, itemsPerTenant: 400, billsPerTenant: 20000, batchSize: 1000 },
  large:  { tenants: 50, sitesPerTenant: 20, partiesPerTenant: 300, itemsPerTenant: 500, billsPerTenant: 20000, batchSize: 1000 },
};

if (!SCALES[SEED_SCALE]) {
  print("FAIL: unknown SEED_SCALE=" + SEED_SCALE + ". Use mini|medium|large");
  quit(1);
}

const CFG = {
  ...SCALES[SEED_SCALE],
  baseEpochMs: Date.parse("2026-01-01T00:00:00.000Z"),
  statuses: ["DRAFT", "APPROVED", "PAID", "CANCELLED"],
};

function uuidv5(name) {
  const NS = "6ba7b810-9dad-11d1-80b4-00c04fd430c8";
  const ns = Buffer.from(NS.replace(/-/g, ""), "hex");
  const hash = crypto.createHash("sha1").update(Buffer.concat([ns, Buffer.from(name, "utf8")])).digest();
  hash[6] = (hash[6] & 0x0f) | 0x50;
  hash[8] = (hash[8] & 0x3f) | 0x80;
  const b = hash.slice(0, 16).toString("hex");
  return b.slice(0,8)+"-"+b.slice(8,12)+"-"+b.slice(12,16)+"-"+b.slice(16,20)+"-"+b.slice(20);
}

function isoFromSeq(seq) {
  return new Date(CFG.baseEpochMs + (seq * 1000)).toISOString();
}

function pick(arr, idx) { return arr[idx % arr.length]; }

function bulkUpsert(coll, ops) {
  if (!ops.length) return;
  coll.bulkWrite(ops, { ordered: false });
}

function ensureIndexes() {
  if (db.getCollectionNames().includes("bills")) {
    db.bills.createIndex({ [TENANT_KEY]: 1, site_id: 1, bill_date: -1 }, { name: "ix_bills_tenant_site_date" });
    db.bills.createIndex({ [TENANT_KEY]: 1, party_id: 1, bill_date: -1 }, { name: "ix_bills_tenant_party_date" });
    db.bills.createIndex({ [TENANT_KEY]: 1, status: 1, bill_date: -1 }, { name: "ix_bills_tenant_status_date" });
  }
  if (db.getCollectionNames().includes("sites")) {
    db.sites.createIndex(
      { [TENANT_KEY]: 1, is_office: 1 },
      { unique: true, partialFilterExpression: { is_office: true, [TENANT_KEY]: { $type: "string" } }, name: "ux_one_office_per_company" }
    );
    db.sites.createIndex({ [TENANT_KEY]: 1, id: 1 }, { name: "ix_sites_tenant_id" });
  }
  if (db.getCollectionNames().includes("parties")) db.parties.createIndex({ [TENANT_KEY]: 1, id: 1 }, { name: "ix_parties_tenant_id" });
  if (db.getCollectionNames().includes("items")) db.items.createIndex({ [TENANT_KEY]: 1, id: 1 }, { name: "ix_items_tenant_id" });
  if (db.getCollectionNames().includes("projects")) db.projects.createIndex({ [TENANT_KEY]: 1, id: 1 }, { name: "ix_projects_tenant_id" });
  // companies.id index already exists (companies_id_idx)
}

function mustColl(name) {
  if (!db.getCollectionNames().includes(name)) {
    print("FAIL: missing collection '" + name + "'. Create it or adjust script.");
    quit(1);
  }
  return db.getCollection(name);
}

const companiesColl = mustColl("companies");
const projectsColl  = mustColl("projects");
const sitesColl     = mustColl("sites");
const partiesColl   = mustColl("parties");
const itemsColl     = mustColl("items");
const billsColl     = mustColl("bills");

print("C2 SEED START | scale=" + SEED_SCALE + " | tenant_key=" + TENANT_KEY);
print("Database: " + db.getName());
print("Expected: " + CFG.tenants + " tenants, " + (CFG.tenants * CFG.billsPerTenant) + " bills");
ensureIndexes();

// --- Seed companies + projects + sites (incl office) ---
{
  let opsC = [], opsP = [], opsS = [];
  let seq = 0;

  for (let t = 1; t <= CFG.tenants; t++) {
    const cid = uuidv5("company:" + t);
    const created_at = isoFromSeq(++seq);

    opsC.push({
      updateOne: {
        filter: { id: cid },
        update: { $set: { id: cid, name: "Company " + t, status: "ACTIVE", created_at: created_at, updated_at: created_at } },
        upsert: true,
      }
    });

    const pid = uuidv5("project:" + cid + ":default");
    opsP.push({
      updateOne: {
        filter: { id: pid },
        update: { $set: { id: pid, [TENANT_KEY]: cid, company_id: cid, name: "Default Project (" + t + ")", status: "active", created_at: created_at, updated_at: created_at } },
        upsert: true,
      }
    });

    const oid = uuidv5("site:" + cid + ":office");
    opsS.push({
      updateOne: {
        filter: { id: oid },
        update: { $set: {
          id: oid, [TENANT_KEY]: cid, company_id: cid, project_id: pid,
          name: "Office (Company " + t + ")", code: "OFFICE-" + t,
          is_office: true, status: "active",
          created_at: created_at, updated_at: created_at
        }},
        upsert: true
      }
    });

    for (let s = 1; s <= CFG.sitesPerTenant; s++) {
      const sid = uuidv5("site:" + cid + ":" + s);
      opsS.push({
        updateOne: {
          filter: { id: sid },
          update: { $set: {
            id: sid, [TENANT_KEY]: cid, company_id: cid, project_id: pid,
            name: "Site " + s + " (Company " + t + ")", code: "SITE-" + t + "-" + s,
            is_office: false, status: "active",
            created_at: isoFromSeq(++seq), updated_at: isoFromSeq(seq)
          }},
          upsert: true
        }
      });
      if (opsS.length >= CFG.batchSize) { bulkUpsert(sitesColl, opsS); opsS = []; }
    }
    if (opsC.length >= CFG.batchSize) { bulkUpsert(companiesColl, opsC); opsC = []; }
    if (opsP.length >= CFG.batchSize) { bulkUpsert(projectsColl, opsP); opsP = []; }
  }

  bulkUpsert(companiesColl, opsC);
  bulkUpsert(projectsColl, opsP);
  bulkUpsert(sitesColl, opsS);
  print("PASS: companies + projects + sites (office included) upserted");
}

// --- Seed parties ---
{
  let ops = [];
  let seq = 0;

  for (let t = 1; t <= CFG.tenants; t++) {
    const cid = uuidv5("company:" + t);
    const pid = uuidv5("project:" + cid + ":default");
    const oid = uuidv5("site:" + cid + ":office");

    for (let p = 1; p <= CFG.partiesPerTenant; p++) {
      const partyId = uuidv5("party:" + cid + ":" + p);
      const assignedSite = (p % 5 === 0) ? null : oid;
      const created_at = isoFromSeq(++seq);

      ops.push({
        updateOne: {
          filter: { id: partyId },
          update: { $set: {
            id: partyId, [TENANT_KEY]: cid, company_id: cid,
            party_type: pick(["supplier", "contractor", "customer", "transporter"], p),
            name: "Party " + p + " (Company " + t + ")",
            code: "PTY-" + t + "-" + p,
            opening_balance: 0, opening_balance_type: "credit",
            assigned_site_id: assignedSite,
            status: "active", created_by: "seed",
            created_at: created_at, updated_at: created_at
          }},
          upsert: true
        }
      });
      if (ops.length >= CFG.batchSize) { bulkUpsert(partiesColl, ops); ops = []; }
    }
  }
  bulkUpsert(partiesColl, ops);
  print("PASS: parties upserted");
}

// --- Seed items ---
{
  let ops = [];
  let seq = 0;

  for (let t = 1; t <= CFG.tenants; t++) {
    const cid = uuidv5("company:" + t);
    for (let i = 1; i <= CFG.itemsPerTenant; i++) {
      const iid = uuidv5("item:" + cid + ":" + i);
      const created_at = isoFromSeq(++seq);

      ops.push({
        updateOne: {
          filter: { id: iid },
          update: { $set: {
            id: iid, [TENANT_KEY]: cid, company_id: cid,
            name: "Item " + i + " (Company " + t + ")",
            code: "ITM-" + t + "-" + i,
            category: pick(["CEMENT", "STEEL", "SAND", "BRICKS"], i),
            unit: "nos", hsn_code: "",
            status: "active", created_by: "seed",
            created_at: created_at, updated_at: created_at
          }},
          upsert: true
        }
      });
      if (ops.length >= CFG.batchSize) { bulkUpsert(itemsColl, ops); ops = []; }
    }
  }
  bulkUpsert(itemsColl, ops);
  print("PASS: items upserted");
}

// --- Seed bills ---
{
  let ops = [];
  let seq = 0;

  for (let t = 1; t <= CFG.tenants; t++) {
    const cid = uuidv5("company:" + t);
    const pid = uuidv5("project:" + cid + ":default");
    const oid = uuidv5("site:" + cid + ":office");

    for (let b = 1; b <= CFG.billsPerTenant; b++) {
      const bid = uuidv5("bill:" + cid + ":" + b);
      const siteIdx = (b % CFG.sitesPerTenant) + 1;
      const sid = (b % 25 === 0) ? oid : uuidv5("site:" + cid + ":" + siteIdx);
      const partyIdx = (b % CFG.partiesPerTenant) + 1;
      const partyId = uuidv5("party:" + cid + ":" + partyIdx);

      const base = 1000 + (b % 9000);
      const qty = 1 + (b % 20);
      const subtotal = base * qty;
      const discount_total = (b % 10 === 0) ? 100 : 0;
      const other_charge = (b % 13 === 0) ? 50 : 0;
      const grand_total = subtotal - discount_total + other_charge;
      const created_at = isoFromSeq(++seq);

      ops.push({
        updateOne: {
          filter: { id: bid },
          update: { $set: {
            id: bid, [TENANT_KEY]: cid, company_id: cid,
            bill_no: "INV-" + t + "-" + String(b).padStart(6, "0"),
            bill_date: created_at, bill_type: pick(["purchase", "service", "material"], b),
            site_id: sid, project_id: pid, party_id: partyId,
            party_type: "supplier", source_challan_id: null,
            line_items: [],
            subtotal: subtotal, discount_total: discount_total,
            other_charge: other_charge, grand_total: grand_total,
            checked_status: "unchecked",
            due_date: created_at, remarks: "seed", attachments: [],
            created_by: "seed", created_at: created_at,
            updated_at: created_at, updated_by: "seed",
            retention_amount: 0,
            status: pick(CFG.statuses, b),
          }},
          upsert: true
        }
      });
      if (ops.length >= CFG.batchSize) { bulkUpsert(billsColl, ops); ops = []; }
    }
    print("PASS: bills upserted for tenant " + t);
  }
  bulkUpsert(billsColl, ops);
  print("PASS: all bills upserted");
}

// --- Manifest proof ---
const manifest = {
  scale: SEED_SCALE,
  companies: companiesColl.countDocuments({}),
  projects: projectsColl.countDocuments({}),
  sites: sitesColl.countDocuments({}),
  parties: partiesColl.countDocuments({}),
  items: itemsColl.countDocuments({}),
  bills: billsColl.countDocuments({}),
};
print("== C2 SEED MANIFEST (PROOF) ==");
printjson(manifest);
print("C2 SEED DONE");
quit(0);
