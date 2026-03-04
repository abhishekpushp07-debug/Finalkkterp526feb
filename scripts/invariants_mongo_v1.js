// INTENTION: Invariants check (FAIL if tenant isolation / referential integrity breaks).
// Run: TENANT_KEY=company_id mongosh "mongodb://localhost:27017/test_database" --file scripts/invariants_mongo_v1.js
//
// SCHEMA: FK pattern uses string "id" field (UUID), NOT ObjectId "_id".
// QUARANTINE: docs with status="LEGACY_QUARANTINED" are excluded from required field checks.

const TENANT_KEY = (typeof process !== "undefined" && process.env && process.env.TENANT_KEY) ? process.env.TENANT_KEY : "company_id";

const CFG = {
  required: {
    bills:    [TENANT_KEY, "id", "site_id", "party_id", "bill_date", "grand_total"],
    sites:    [TENANT_KEY, "id", "name", "status"],
    parties:  [TENANT_KEY, "id", "name", "party_type", "status"],
    items:    [TENANT_KEY, "id", "name", "status"],
    projects: [TENANT_KEY, "id", "name", "status"],
    challans: [TENANT_KEY, "id", "site_id", "party_id", "challan_date"],
    payments: [TENANT_KEY, "id", "site_id", "party_id", "amount"],
    expenses: [TENANT_KEY, "id", "site_id", "amount"],
  },
  fk: [
    { from: "bills",    local: "site_id",    to: "sites",    foreign: "id" },
    { from: "bills",    local: "party_id",   to: "parties",  foreign: "id" },
    { from: "bills",    local: "project_id", to: "projects", foreign: "id" },
    { from: "bills",    local: "company_id", to: "companies",foreign: "id" },
    { from: "sites",    local: "company_id", to: "companies",foreign: "id" },
    { from: "sites",    local: "project_id", to: "projects", foreign: "id" },
    { from: "parties",  local: "company_id", to: "companies",foreign: "id" },
    { from: "challans", local: "site_id",    to: "sites",    foreign: "id" },
    { from: "challans", local: "party_id",   to: "parties",  foreign: "id" },
    { from: "challans", local: "project_id", to: "projects", foreign: "id" },
    { from: "payments", local: "site_id",    to: "sites",    foreign: "id" },
    { from: "payments", local: "party_id",   to: "parties",  foreign: "id" },
    { from: "payments", local: "project_id", to: "projects", foreign: "id" },
    { from: "expenses", local: "site_id",    to: "sites",    foreign: "id" },
    { from: "expenses", local: "project_id", to: "projects", foreign: "id" },
  ],
  crossTenant: [
    { col: "bills",    fkField: "site_id",    refCol: "sites",    refKey: "id" },
    { col: "bills",    fkField: "party_id",   refCol: "parties",  refKey: "id" },
    { col: "bills",    fkField: "project_id", refCol: "projects", refKey: "id" },
    { col: "challans", fkField: "site_id",    refCol: "sites",    refKey: "id" },
    { col: "challans", fkField: "party_id",   refCol: "parties",  refKey: "id" },
    { col: "payments", fkField: "site_id",    refCol: "sites",    refKey: "id" },
    { col: "payments", fkField: "party_id",   refCol: "parties",  refKey: "id" },
    { col: "expenses", fkField: "site_id",    refCol: "sites",    refKey: "id" },
    { col: "sites",    fkField: "project_id", refCol: "projects", refKey: "id" },
  ],
};

// Exclude quarantined docs from required field checks
const QUARANTINE_FILTER = { status: { $ne: "LEGACY_QUARANTINED" } };

function coll(name) { return db.getCollection(name); }

let FAILS = 0;
let PASS_COUNT = 0;

function assertZero(label, n) {
  if (n !== 0) {
    print("FAIL: " + label + " => " + n);
    FAILS++;
  } else {
    print("PASS: " + label + " => 0");
    PASS_COUNT++;
  }
}

print("=".repeat(70));
print("INVARIANTS CHECK v2 | tenant_key=" + TENANT_KEY);
print("Database: " + db.getName());
print("Timestamp: " + new Date().toISOString());
print("=".repeat(70));

// ========== CHECK 1: Required fields (excludes quarantined) ==========
print("\n--- CHECK 1: Required fields ---");
for (const [c, fields] of Object.entries(CFG.required)) {
  if (!db.getCollectionNames().includes(c)) { print("SKIP: " + c + " (not found)"); continue; }
  if (coll(c).countDocuments() === 0) { print("SKIP: " + c + " (empty)"); continue; }
  const query = {
    $and: [
      QUARANTINE_FILTER,
      { $or: fields.map(f => ({ $or: [{ [f]: { $exists: false } }, { [f]: null }] })) }
    ]
  };
  const n = coll(c).countDocuments(query);
  assertZero("required_fields." + c, n);
}

// ========== CHECK 2: FK integrity (orphan detection) ==========
print("\n--- CHECK 2: FK integrity (orphans) ---");
for (const edge of CFG.fk) {
  if (!db.getCollectionNames().includes(edge.from) || !db.getCollectionNames().includes(edge.to)) continue;
  if (coll(edge.from).countDocuments() === 0) { print("SKIP: " + edge.from + " (empty)"); continue; }

  const pipeline = [
    { $match: { [edge.local]: { $exists: true, $ne: null, $ne: "" } } },
    { $lookup: { from: edge.to, localField: edge.local, foreignField: edge.foreign, as: "__ref" } },
    { $match: { "__ref.0": { $exists: false } } },
    { $count: "n" }
  ];
  const res = coll(edge.from).aggregate(pipeline).toArray();
  const n = res.length ? res[0].n : 0;
  assertZero("orphans." + edge.from + "." + edge.local + "->" + edge.to + "." + edge.foreign, n);
}

// ========== CHECK 3: Cross-tenant leak detection ==========
print("\n--- CHECK 3: Cross-tenant leaks ---");
for (const ct of CFG.crossTenant) {
  if (!db.getCollectionNames().includes(ct.col) || !db.getCollectionNames().includes(ct.refCol)) continue;
  if (coll(ct.col).countDocuments() === 0) { print("SKIP: " + ct.col + " (empty)"); continue; }

  const pipeline = [
    { $match: { [TENANT_KEY]: { $exists: true }, [ct.fkField]: { $exists: true, $ne: null, $ne: "" } } },
    { $lookup: { from: ct.refCol, localField: ct.fkField, foreignField: ct.refKey, as: "__ref" } },
    { $match: { "__ref.0": { $exists: true } } },
    { $match: { $expr: { $ne: ["$" + TENANT_KEY, { $arrayElemAt: ["$__ref." + TENANT_KEY, 0] }] } } },
    { $count: "n" }
  ];
  const res = coll(ct.col).aggregate(pipeline).toArray();
  const n = res.length ? res[0].n : 0;
  assertZero("cross_tenant." + ct.col + "." + ct.fkField + "->" + ct.refCol, n);
}

// ========== CHECK 4: Office uniqueness (exactly 1 per company) ==========
print("\n--- CHECK 4: Office site rules ---");
if (db.getCollectionNames().includes("sites")) {
  // 4a: Companies with != 1 office site (among non-quarantined sites)
  const officeAgg = db.sites.aggregate([
    { $match: { is_office: true, status: { $ne: "LEGACY_QUARANTINED" }, company_id: { $exists: true } } },
    { $group: { _id: "$company_id", office_count: { $sum: 1 } } },
    { $match: { office_count: { $ne: 1 } } }
  ]).toArray();
  assertZero("office_not_exactly_1_per_company", officeAgg.length);
  if (officeAgg.length > 0) {
    officeAgg.slice(0, 3).forEach(r => print("  detail: company=" + r._id + " offices=" + r.office_count));
  }

  // 4b: Companies with 0 office sites
  const companiesWithSites = db.sites.distinct("company_id", { status: { $ne: "LEGACY_QUARANTINED" }, company_id: { $exists: true } });
  const companiesWithOffice = db.sites.distinct("company_id", { is_office: true, status: { $ne: "LEGACY_QUARANTINED" }, company_id: { $exists: true } });
  const noOffice = companiesWithSites.filter(c => !companiesWithOffice.includes(c));
  assertZero("companies_with_0_office_sites", noOffice.length);
  if (noOffice.length > 0) {
    noOffice.slice(0, 3).forEach(c => print("  detail: company=" + c + " has sites but NO office"));
  }
}

// ========== CHECK 5: Duplicate IDs (excludes quarantined) ==========
print("\n--- CHECK 5: Duplicate id fields ---");
for (const c of Object.keys(CFG.required)) {
  if (!db.getCollectionNames().includes(c)) continue;
  if (coll(c).countDocuments() === 0) { print("SKIP: " + c + " (empty)"); continue; }
  const dupes = coll(c).aggregate([
    { $match: { id: { $exists: true }, status: { $ne: "LEGACY_QUARANTINED" } } },
    { $group: { _id: "$id", count: { $sum: 1 } } },
    { $match: { count: { $gt: 1 } } },
    { $limit: 5 }
  ]).toArray();
  assertZero("duplicate_ids." + c, dupes.length);
  if (dupes.length > 0) {
    dupes.forEach(d => print("  detail: id=" + d._id + " count=" + d.count));
  }
}

// ========== SUMMARY ==========
print("\n" + "=".repeat(70));
print("SUMMARY: " + PASS_COUNT + " PASS, " + FAILS + " FAIL");
print("=".repeat(70));

if (FAILS > 0) quit(1);
quit(0);
