// INTENTION: Audit tenant/site key presence across collections (no guessing).
// Run: mongosh "$MONGO_URI" scripts/tenant_audit_mongo.js

const SAMPLE = 300;

const TENANT_KEYS = ["company_id", "tenant_id", "org_id", "companyCode", "company_code", "company"];
const SITE_KEYS = ["site_id", "siteId", "site", "site_code", "siteCode"];

function hasAnyKey(doc, keys) {
  return keys.find(k => doc && Object.prototype.hasOwnProperty.call(doc, k));
}

const cols = db.getCollectionNames().filter(n => !n.startsWith("system."));
print("AUDIT START | sample=" + SAMPLE);
print("");

const report = [];
for (const c of cols) {
  const coll = db.getCollection(c);
  const total = coll.estimatedDocumentCount();

  const proj = { _id: 1 };
  TENANT_KEYS.forEach(k => { proj[k] = 1; });
  SITE_KEYS.forEach(k => { proj[k] = 1; });

  const cur = coll.find({}, proj).limit(SAMPLE);

  let seen = 0, tenantPresent = 0, sitePresent = 0;
  let tenantKeyName = null, siteKeyName = null;

  while (cur.hasNext()) {
    const d = cur.next(); seen++;
    const tk = hasAnyKey(d, TENANT_KEYS);
    if (tk) { tenantPresent++; if (!tenantKeyName) tenantKeyName = tk; }
    const sk = hasAnyKey(d, SITE_KEYS);
    if (sk) { sitePresent++; if (!siteKeyName) siteKeyName = sk; }
  }

  report.push({
    collection: c,
    total_docs: total,
    sample: seen,
    tenant_field_detected: tenantKeyName || "-",
    tenant_coverage_pct: seen ? Math.round((tenantPresent / seen) * 100) : 0,
    site_field_detected: siteKeyName || "-",
    site_coverage_pct: seen ? Math.round((sitePresent / seen) * 100) : 0,
  });
}

report.sort((a, b) => (b.total_docs - a.total_docs));

print("== TENANT/SITE COVERAGE REPORT ==");
for (const r of report) printjson(r);

print("\nNEXT ACTION:");
print("- Identify the real tenant key (common across transactional collections).");
print("- If tenant_coverage_pct < 95% for bills/challans/payments/expenses => must enforce & backfill via sites map.");
print("AUDIT DONE");
