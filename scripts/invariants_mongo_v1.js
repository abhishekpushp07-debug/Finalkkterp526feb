// INTENTION: Invariants check (FAIL if tenant isolation / referential integrity breaks).
// Run: TENANT_KEY=company_id mongosh "$MONGO_URI" scripts/invariants_mongo_v1.js
//
// SCHEMA NOTE: FK pattern uses string "id" field as logical PK, NOT ObjectId "_id".
//   bills.site_id  -> sites.id   (UUID string)
//   bills.party_id -> parties.id (UUID string)
//   Seed data also populates "id" field for compatibility.

const TENANT_KEY = (typeof process !== "undefined" && process.env && process.env.TENANT_KEY) ? process.env.TENANT_KEY : "company_id";

const CFG = {
  required: {
    bills:   [TENANT_KEY, "site_id", "party_id", "bill_date"],
    sites:   [TENANT_KEY],
    parties: [TENANT_KEY],
    items:   [TENANT_KEY],
  },
  fk: [
    { from: "bills", local: "site_id",  to: "sites",   foreign: "id" },
    { from: "bills", local: "party_id", to: "parties",  foreign: "id" },
  ],
};

function coll(name) { return db.getCollection(name); }
function missingFieldQuery(fields) {
  return { $or: fields.map(f => ({ [f]: { $exists: false } })) };
}

let FAILS = 0;

function assertZero(label, n) {
  if (n !== 0) {
    print("FAIL: " + label + " => " + n);
    FAILS++;
  } else {
    print("PASS: " + label + " => 0");
  }
}

print("INVARIANTS START | tenant_key=" + TENANT_KEY);

// 1) Required fields
for (const [c, fields] of Object.entries(CFG.required)) {
  if (!db.getCollectionNames().includes(c)) continue;
  const n = coll(c).countDocuments(missingFieldQuery(fields));
  assertZero("missing_required_fields." + c, n);
}

// 2) Orphans (FK existence)
for (const edge of CFG.fk) {
  if (!db.getCollectionNames().includes(edge.from) || !db.getCollectionNames().includes(edge.to)) continue;

  const pipeline = [
    { $match: { [edge.local]: { $exists: true, $ne: null } } },
    { $lookup: { from: edge.to, localField: edge.local, foreignField: edge.foreign, as: "__ref" } },
    { $match: { "__ref.0": { $exists: false } } },
    { $count: "n" }
  ];
  const res = coll(edge.from).aggregate(pipeline).toArray();
  const n = res.length ? res[0].n : 0;
  assertZero("orphans." + edge.from + "." + edge.local + "->" + edge.to + "." + edge.foreign, n);
}

// 3) Cross-tenant leak: bill tenant must match site tenant + party tenant
if (db.getCollectionNames().includes("bills") && db.getCollectionNames().includes("sites")) {
  const pipeline = [
    { $match: { [TENANT_KEY]: { $exists: true }, site_id: { $exists: true } } },
    { $lookup: { from: "sites", localField: "site_id", foreignField: "id", as: "__s" } },
    { $match: { "__s.0": { $exists: true } } },
    { $match: { $expr: { $ne: ["$" + TENANT_KEY, { $arrayElemAt: ["$__s." + TENANT_KEY, 0] }] } } },
    { $count: "n" }
  ];
  const res = coll("bills").aggregate(pipeline).toArray();
  const n = res.length ? res[0].n : 0;
  assertZero("cross_tenant.bills_vs_sites", n);
}

if (db.getCollectionNames().includes("bills") && db.getCollectionNames().includes("parties")) {
  const pipeline = [
    { $match: { [TENANT_KEY]: { $exists: true }, party_id: { $exists: true } } },
    { $lookup: { from: "parties", localField: "party_id", foreignField: "id", as: "__p" } },
    { $match: { "__p.0": { $exists: true } } },
    { $match: { $expr: { $ne: ["$" + TENANT_KEY, { $arrayElemAt: ["$__p." + TENANT_KEY, 0] }] } } },
    { $count: "n" }
  ];
  const res = coll("bills").aggregate(pipeline).toArray();
  const n = res.length ? res[0].n : 0;
  assertZero("cross_tenant.bills_vs_parties", n);
}

print("INVARIANTS DONE | fails=" + FAILS);
if (FAILS > 0) quit(1);
quit(0);
