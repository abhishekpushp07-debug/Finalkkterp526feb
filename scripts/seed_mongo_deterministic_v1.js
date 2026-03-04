// INTENTION: Deterministic, idempotent seed for MongoDB (NO RANDOM).
// Uses UUIDv5 for valid, reproducible UUIDs. Zero randomness.
// Run: mongosh "mongodb://localhost:27017/test_database" --eval "var SEED_SCALE='mini';" --file scripts/seed_mongo_deterministic_v1.js

const crypto = require("crypto");

// ============= UUIDv5 DETERMINISTIC GENERATOR =============
function uuidv5(name) {
  const NS = "6ba7b810-9dad-11d1-80b4-00c04fd430c8";
  const ns = Buffer.from(NS.replace(/-/g, ""), "hex");
  const hash = crypto.createHash("sha1").update(Buffer.concat([ns, Buffer.from(name, "utf8")])).digest();
  hash[6] = (hash[6] & 0x0f) | 0x50;
  hash[8] = (hash[8] & 0x3f) | 0x80;
  const b = hash.slice(0, 16).toString("hex");
  return b.slice(0,8)+"-"+b.slice(8,12)+"-"+b.slice(12,16)+"-"+b.slice(16,20)+"-"+b.slice(20);
}

// ============= SCALE CONFIG =============
const SCALE = (typeof SEED_SCALE !== "undefined") ? SEED_SCALE : "mini";

const SCALES = {
  mini: {
    tenants: 10, projectsPerTenant: 2, sitesPerTenant: 10,
    partiesPerTenant: 80, itemsPerTenant: 200,
    billsPerTenant: 2000, challansPerSite: 5,
    paymentsPerParty: 2, expensesPerSite: 5,
  },
  large: {
    tenants: 50, projectsPerTenant: 5, sitesPerTenant: 20,
    partiesPerTenant: 300, itemsPerTenant: 500,
    billsPerTenant: 20000, challansPerSite: 15,
    paymentsPerParty: 10, expensesPerSite: 20,
  },
};

const S = SCALES[SCALE] || SCALES.mini;
const BATCH_SIZE = 1000;
const BASE_TS = "2026-01-01T00:00:00.000Z";
const BASE_MS = Date.parse(BASE_TS);
const STATUSES = ["DRAFT", "APPROVED", "PAID", "CANCELLED"];
const PARTY_TYPES = ["supplier", "contractor", "customer", "transporter"];

function tsFromSeq(seq) { return new Date(BASE_MS + (seq * 1000)).toISOString(); }
function pick(arr, idx) { return arr[idx % arr.length]; }
function bulkUpsert(col, ops) { if (ops.length) db[col].bulkWrite(ops, { ordered: false }); }
function upsertOp(id, doc) {
  return { updateOne: { filter: { _id: id }, update: { $set: doc }, upsert: true } };
}

// ============= ID GENERATORS (all deterministic via UUIDv5) =============
function companyId(ti) { return uuidv5("company:" + ti); }
function projectId(cid, pi) { return uuidv5("project:" + cid + ":" + pi); }
function officeSiteId(cid) { return uuidv5("site:" + cid + ":office"); }
function siteId(cid, si) { return uuidv5("site:" + cid + ":" + si); }
function partyUuid(cid, pi) { return uuidv5("party:" + cid + ":" + pi); }
function itemId(cid, ii) { return uuidv5("item:" + cid + ":" + ii); }
function billId(cid, bi) { return uuidv5("bill:" + cid + ":" + bi); }
function challanId(cid, ci) { return uuidv5("challan:" + cid + ":" + ci); }
function paymentId(cid, pi) { return uuidv5("payment:" + cid + ":" + pi); }
function expenseId(cid, ei) { return uuidv5("expense:" + cid + ":" + ei); }

// ============= PRE-FLIGHT: Clean previous seed data =============
const SEED_TAG = { seed_version: "v2.0-uuidv5" };
const existingSeed = db.companies.countDocuments({ seed_version: { $exists: true } });
if (existingSeed > 0) {
  print("Cleaning previous seed data...");
  for (const c of ["companies","projects","sites","parties","items","bills","challans","payments","expenses"]) {
    const del = db[c].deleteMany({ seed_version: { $exists: true } });
    if (del.deletedCount > 0) print("  " + c + ": " + del.deletedCount + " removed");
  }
}

// ============= CALCULATE TOTALS =============
const totalBills = S.tenants * S.billsPerTenant;
const totalSites = S.tenants * (1 + S.sitesPerTenant); // +1 for office
print("=".repeat(70));
print("DETERMINISTIC SEEDER v2 (UUIDv5) | Scale: " + SCALE);
print("Expected: " + S.tenants + " tenants, " + totalSites + " sites (inc. offices), " + totalBills + " bills");
print("Database: " + db.getName());
print("=".repeat(70));

const stats = {};
function addStat(key, n) { stats[key] = (stats[key] || 0) + n; }

// ============= ENSURE INDEXES =============
db.sites.createIndex({ company_id: 1, id: 1 }, { name: "ix_seed_sites_cid" });
db.sites.createIndex(
  { company_id: 1, is_office: 1 },
  { unique: true, partialFilterExpression: { is_office: true }, name: "ux_one_office_per_company" }
);
db.bills.createIndex({ company_id: 1, site_id: 1, bill_date: -1 }, { name: "ix_seed_bills_cid_site" });
db.bills.createIndex({ company_id: 1, party_id: 1, bill_date: -1 }, { name: "ix_seed_bills_cid_party" });
db.parties.createIndex({ company_id: 1, name: 1 }, { name: "ix_seed_parties_cid_name" });
db.items.createIndex({ company_id: 1, name: 1 }, { name: "ix_seed_items_cid_name" });

// ============= 1. COMPANIES =============
print("\n1. Seeding companies...");
{
  let ops = [];
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    ops.push(upsertOp(cid, {
      _id: cid, id: cid, name: "Seed Company " + ti,
      code: "SC" + String(ti).padStart(4, "0"),
      company_code: String(ti).padStart(4, "0"),
      phone: "90000" + String(ti).padStart(5, "0"),
      email: "seed" + ti + "@test.com",
      status: "active", created_at: BASE_TS, updated_at: BASE_TS, ...SEED_TAG,
    }));
  }
  bulkUpsert("companies", ops);
  addStat("companies", S.tenants);
  print("   " + S.tenants + " companies");
}

// ============= 2. PROJECTS =============
print("2. Seeding projects...");
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let pi = 1; pi <= S.projectsPerTenant; pi++) {
      seq++;
      const pid = projectId(cid, pi);
      ops.push(upsertOp(pid, {
        _id: pid, id: pid, company_id: cid,
        name: "Seed Project " + pi, code: "SP" + String(seq).padStart(4, "0"),
        description: "Deterministic project " + pi + " for tenant " + ti,
        status: "active", created_by: "seed-system",
        created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq), ...SEED_TAG,
      }));
      if (ops.length >= BATCH_SIZE) { bulkUpsert("projects", ops); ops = []; }
    }
  }
  bulkUpsert("projects", ops);
  const n = S.tenants * S.projectsPerTenant;
  addStat("projects", n);
  print("   " + n + " projects");
}

// ============= 3. SITES (1 office + N regular per tenant) =============
print("3. Seeding sites (office + regular)...");
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    const defaultProjId = projectId(cid, 1);

    // OFFICE site — exactly 1 per company (is_office: true)
    seq++;
    const oid = officeSiteId(cid);
    ops.push(upsertOp(oid, {
      _id: oid, id: oid, company_id: cid, project_id: defaultProjId,
      name: "OFFICE", code: "OFFICE-" + String(ti).padStart(4, "0"),
      is_office: true, status: "active", created_by: "seed-system",
      created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq), ...SEED_TAG,
    }));

    // Regular sites
    for (let si = 1; si <= S.sitesPerTenant; si++) {
      seq++;
      const sid = siteId(cid, si);
      const projIdx = ((si - 1) % S.projectsPerTenant) + 1;
      ops.push(upsertOp(sid, {
        _id: sid, id: sid, company_id: cid, project_id: projectId(cid, projIdx),
        name: "Site " + si, code: "S" + String(seq).padStart(4, "0"),
        is_office: false, status: "active", created_by: "seed-system",
        created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq), ...SEED_TAG,
      }));
      if (ops.length >= BATCH_SIZE) { bulkUpsert("sites", ops); ops = []; }
    }
  }
  bulkUpsert("sites", ops);
  addStat("sites", totalSites);
  print("   " + totalSites + " sites (" + S.tenants + " offices + " + (S.tenants * S.sitesPerTenant) + " regular)");
}

// ============= 4. PARTIES =============
print("4. Seeding parties...");
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let pi = 1; pi <= S.partiesPerTenant; pi++) {
      seq++;
      const pid = partyUuid(cid, pi);
      ops.push(upsertOp(pid, {
        _id: pid, id: pid, company_id: cid,
        party_type: pick(PARTY_TYPES, pi), name: "Party " + pi,
        code: "PA" + String(seq).padStart(5, "0"),
        phone: "80000" + String(seq).padStart(5, "0"),
        email: "party" + seq + "@test.com", address: "Address " + seq,
        gstin: "", pan: "", bank_name: "", bank_account_no: "", bank_ifsc: "",
        opening_balance: 0, opening_balance_type: "credit",
        assigned_site_id: null, status: "active",
        name_lower: ("party " + pi).toLowerCase(),
        created_by: "seed-system",
        created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq), ...SEED_TAG,
      }));
      if (ops.length >= BATCH_SIZE) { bulkUpsert("parties", ops); ops = []; }
    }
  }
  bulkUpsert("parties", ops);
  const n = S.tenants * S.partiesPerTenant;
  addStat("parties", n);
  print("   " + n + " parties");
}

// ============= 5. ITEMS =============
print("5. Seeding items...");
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let ii = 1; ii <= S.itemsPerTenant; ii++) {
      seq++;
      const iid = itemId(cid, ii);
      ops.push(upsertOp(iid, {
        _id: iid, id: iid, company_id: cid,
        name: "Item " + ii, code: "SI" + String(seq).padStart(5, "0"),
        unit: "nos", hsn_code: "", category: pick(["CEMENT","STEEL","SAND","BRICKS"], ii),
        status: "active", created_by: "seed-system",
        created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq), ...SEED_TAG,
      }));
      if (ops.length >= BATCH_SIZE) { bulkUpsert("items", ops); ops = []; }
    }
  }
  bulkUpsert("items", ops);
  const n = S.tenants * S.itemsPerTenant;
  addStat("items", n);
  print("   " + n + " items");
}

// ============= 6. BILLS =============
print("6. Seeding bills...");
{
  let ops = [], seq = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let bi = 1; bi <= S.billsPerTenant; bi++) {
      seq++;
      const bid = billId(cid, bi);
      // Rotate: every 25th bill goes to office, rest to regular sites
      const sid = (bi % 25 === 0) ? officeSiteId(cid) : siteId(cid, (bi % S.sitesPerTenant) + 1);
      const pid = partyUuid(cid, (bi % S.partiesPerTenant) + 1);
      const iid = itemId(cid, (bi % S.itemsPerTenant) + 1);
      const projIdx = ((bi - 1) % S.projectsPerTenant) + 1;
      const base = 1000 + (bi % 9000);
      const qty = 1 + (bi % 20);
      const amt = base * qty;
      const gst = Math.round(amt * 0.18 * 100) / 100;

      ops.push(upsertOp(bid, {
        _id: bid, id: bid, company_id: cid,
        bill_no: "INV-" + String(seq).padStart(7, "0"),
        bill_date: tsFromSeq(seq), bill_type: "purchase",
        site_id: sid, project_id: projectId(cid, projIdx), party_id: pid,
        party_type: pick(PARTY_TYPES, bi),
        source_challan_id: null,
        line_items: [{ item_id: iid, item_name: "Item " + ((bi % S.itemsPerTenant) + 1), quantity: qty, rate: base, unit: "nos", amount: amt }],
        subtotal: amt, discount_type: "none", discount_value: 0, discount_amount: 0,
        transport_charge: 0, labour_charge: 0, other_charge: 0,
        gst_percent: 18, gst_amount: gst, tax_amount: gst,
        total_amount: amt + gst, grand_total: amt + gst,
        due_date: tsFromSeq(seq + 2592000), remarks: "", attachments: [],
        status: pick(STATUSES, bi), checked_status: "unchecked",
        created_by: "seed-system",
        created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq),
        open_count: 0, retention_amount: 0, ...SEED_TAG,
      }));

      if (ops.length >= BATCH_SIZE) { bulkUpsert("bills", ops); ops = []; }
    }
    print("   bills: tenant " + ti + "/" + S.tenants + " done");
  }
  bulkUpsert("bills", ops);
  addStat("bills", totalBills);
  print("   " + totalBills + " bills total");
}

// ============= 7. CHALLANS =============
print("7. Seeding challans...");
{
  let ops = [], seq = 0, total = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let si = 1; si <= S.sitesPerTenant; si++) {
      const sid = siteId(cid, si);
      const projIdx = ((si - 1) % S.projectsPerTenant) + 1;
      for (let ci = 1; ci <= S.challansPerSite; ci++) {
        seq++; total++;
        const chid = challanId(cid, seq);
        const pid = partyUuid(cid, (ci % S.partiesPerTenant) + 1);
        const amt = 500 + (seq % 5000);
        ops.push(upsertOp(chid, {
          _id: chid, id: chid, company_id: cid,
          challan_no: "CH-" + String(seq).padStart(7, "0"),
          challan_date: tsFromSeq(seq),
          site_id: sid, project_id: projectId(cid, projIdx), party_id: pid,
          party_type: pick(PARTY_TYPES, ci), vehicle_no: "MH01XX" + String(seq % 9999).padStart(4, "0"),
          line_items: [{ item_name: "Challan Item " + ci, quantity: 1 + (ci % 50), rate: 50 + (ci % 200), unit: "nos", amount: amt }],
          total_amount: amt, discount_type: "none", discount_value: 0, discount_amount: 0,
          transport_charge: 0, labour_charge: 0, other_charge: 0,
          gst_percent: 0, gst_amount: 0, grand_total: amt,
          remarks: "", attachments: [], status: "pending", checked_status: "unchecked",
          created_by: "seed-system",
          created_at: tsFromSeq(seq), updated_at: tsFromSeq(seq), open_count: 0, ...SEED_TAG,
        }));
        if (ops.length >= BATCH_SIZE) { bulkUpsert("challans", ops); ops = []; }
      }
    }
  }
  bulkUpsert("challans", ops);
  addStat("challans", total);
  print("   " + total + " challans");
}

// ============= 8. PAYMENTS =============
print("8. Seeding payments...");
{
  let ops = [], seq = 0, total = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let pi = 1; pi <= S.partiesPerTenant; pi++) {
      const pid = partyUuid(cid, pi);
      const sid = siteId(cid, (pi % S.sitesPerTenant) + 1);
      const projIdx = ((pi - 1) % S.projectsPerTenant) + 1;
      for (let pm = 1; pm <= S.paymentsPerParty; pm++) {
        seq++; total++;
        const payid = paymentId(cid, seq);
        ops.push(upsertOp(payid, {
          _id: payid, id: payid, company_id: cid,
          payment_no: "PAY-" + String(seq).padStart(7, "0"),
          payment_date: tsFromSeq(seq * 7), payment_type: "payment",
          site_id: sid, project_id: projectId(cid, projIdx), party_id: pid,
          party_type: pick(PARTY_TYPES, pi),
          bank_account_id: null, is_cash: pm % 2 === 0,
          amount: 1000 + (seq % 10000),
          reference_no: "REF" + String(seq).padStart(7, "0"),
          bill_references: [], remarks: "", attachments: [],
          checked_status: "unchecked", created_by: "seed-system",
          created_at: tsFromSeq(seq * 7), updated_at: tsFromSeq(seq * 7),
          open_count: 0, ...SEED_TAG,
        }));
        if (ops.length >= BATCH_SIZE) { bulkUpsert("payments", ops); ops = []; }
      }
    }
  }
  bulkUpsert("payments", ops);
  addStat("payments", total);
  print("   " + total + " payments");
}

// ============= 9. EXPENSES =============
print("9. Seeding expenses...");
{
  let ops = [], seq = 0, total = 0;
  for (let ti = 1; ti <= S.tenants; ti++) {
    const cid = companyId(ti);
    for (let si = 1; si <= S.sitesPerTenant; si++) {
      const sid = siteId(cid, si);
      const projIdx = ((si - 1) % S.projectsPerTenant) + 1;
      for (let ei = 1; ei <= S.expensesPerSite; ei++) {
        seq++; total++;
        const eid = expenseId(cid, seq);
        ops.push(upsertOp(eid, {
          _id: eid, id: eid, company_id: cid,
          expense_no: "EXP-" + String(seq).padStart(7, "0"),
          expense_date: tsFromSeq(seq * 3), expense_type: "general",
          site_id: sid, project_id: projectId(cid, projIdx), party_id: null,
          category: "construction", description: "Seed expense " + seq,
          amount: 500 + (seq % 5000), is_cash: seq % 3 === 0,
          bank_account_id: null, remarks: "", attachments: [],
          checked_status: "unchecked", created_by: "seed-system",
          created_at: tsFromSeq(seq * 3), updated_at: tsFromSeq(seq * 3), ...SEED_TAG,
        }));
        if (ops.length >= BATCH_SIZE) { bulkUpsert("expenses", ops); ops = []; }
      }
    }
  }
  bulkUpsert("expenses", ops);
  addStat("expenses", total);
  print("   " + total + " expenses");
}

// ============= MANIFEST =============
print("\n" + "=".repeat(70));
print("SEED COMPLETE — Scale: " + SCALE);
const totalDocs = Object.values(stats).reduce((a, b) => a + b, 0);
for (const [k, v] of Object.entries(stats)) print("  " + k.padEnd(12) + ": " + v);
print("  TOTAL       : " + totalDocs);
print("Cleanup: for c of ['companies','projects','sites','parties','items','bills','challans','payments','expenses'] db[c].deleteMany({seed_version:{$exists:true}})");
print("=".repeat(70));
