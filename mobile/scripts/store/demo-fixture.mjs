// Phase 41 (Play Console pack) pocket 1, TEST-SIDE ONLY: the demo company `fixture` for store screenshots.
// Copies the recorded ST7301 Owner answers the store screens read (Home, catalog, 10 reports, Checking list, one entry)
// into .snapshot/demo/owner/ (gitignored, never in the bundle) and swaps every person, party, site, item, bank, loan and
// company name for a neutral demo name through ONE mapping (written next to it as mapping.json). Phone numbers are
// scrambled. Figures are not touched (amounts, counts, dates, refs stay exactly as recorded).
// usage: node scripts/store/demo-fixture.mjs
import fs from "node:fs";

const SRC = new URL("../../.snapshot/ST7301/owner/", import.meta.url).pathname;
const OUT = new URL("../../.snapshot/demo/owner/", import.meta.url).pathname;
const ENTRY = "/checking/other_income/b88eb044-5717-4621-bc7a-d4a2291c0694";
const WANT = [
  "/version", "/catalog", "/home", "/universal/options", "/check",
  "/checking?limit=1", "/checking?page=1&limit=25&status=unchecked", "/checking?page=1&limit=25&status=flagged",
  ENTRY, `${ENTRY}/photos`,
  ...["expense.summary", "expense.by-site", "expense.by-category", "register.payments", "current-status", "register.challans", "real-stock-status", "loan-interest", "company-insights", "total-party-dues", "checking"].map((r) => `/reports/${r}`),
];
const src = JSON.parse(fs.readFileSync(SRC + "manifest.json", "utf8"));
const take = WANT.map((pq) => [pq, src.answers[pq]]).filter(([, h]) => h);
const bodies = take.map(([pq, h]) => [pq, h, JSON.parse(fs.readFileSync(SRC + h.file, "utf8"))]);

// ---- 1. collect the names, by the field they sit in -------------------------------------------------------------
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-/;
const GENERIC = new Set(["", "Cash", "OFFICE", "Office", "OFFICE (Office)", "all", "Sab", "Site", "Government", "GST", "Internal transfer", "Total"]);
const FIELD = { party: "party", vendor: "party", supplier: "party", customer: "party", lender: "party", subcontractor: "party", item: "item", loan_name: "loan", site: "site", site_name: "site", card: "site", bank_account: "bank", bank: "bank", by: "person", maker: "person", checker: "person", staff: "person", person: "person", officer: "person", employee: "person" };
const found = new Map(); // name → kind
// a name that carries a figure ("FD S4T19358-FD (7.0% p.a.)") is not swapped whole: only its test tag is (below)
const add = (v, kind) => { if (typeof v === "string" && !GENERIC.has(v) && !UUID.test(v) && !found.has(v) && /[A-Za-z]/.test(v) && !/Total|[%₹]|p\.a\./.test(v)) found.set(v, kind); };
function collect(o, key) {
  if (Array.isArray(o)) return o.forEach((x) => collect(x, key));
  if (o && typeof o === "object") {
    // a row of a master-like list ({id, name, type: "site" | "party" …})
    if (typeof o.name === "string" && typeof o.kind === "string" && FIELD[o.kind]) add(o.name, FIELD[o.kind]);
    for (const [k, v] of Object.entries(o)) {
      if (k === "company" && v && typeof v === "object") { add(v.name, "company"); continue; }
      if (k === "person" && v && typeof v === "object") { add(v.name, "person"); continue; }
      collect(v, k);
    }
    return;
  }
  if (typeof o === "string" && FIELD[key]) add(o, FIELD[key]);
  // a site row's own title ("TEST P13 Photo Site", "S1 Site 230741") or a party-ish category
  if (typeof o === "string" && (key === "category" || key === "title" || key === "id" || key === "value") && /^(TEST|S\d|S4T|L47|T2T)/.test(o)) add(o, /site/i.test(o) ? "site" : /bank/i.test(o) ? "bank" : /loan/i.test(o) ? "loan" : /item|count|t2t\d|race/i.test(o) && key !== "category" ? "item" : "party");
}
for (const [, , r] of bodies) collect(r.body);
for (const n of ["Step One Test Co"]) found.set(n, "company");
for (const n of ["Step1 Owner", "S1 Site Supervisor", "Step Checker"]) found.set(n, "person");

// ---- 2. one mapping ------------------------------------------------------------------------------------------------
const POOL = {
  company: ["Demo Builders Pvt Ltd"],
  person: ["Demo Owner", "Ravi Kumar (Supervisor)", "Anita Rao (Checker)", "Suresh Patil", "Meena Joshi", "Arjun Nair"],
  party: ["Sharma Traders", "Gupta Cement Co", "Verma Steel House", "Patel Hardware", "Singh Transport", "Kumar Electricals", "Mehta Sand Supply", "Joshi Tiles", "Rao Plumbing Works", "Iyer Paints", "Khan Brick Kiln", "Desai Timber", "Bose Glass Co", "Reddy Earthmovers", "Malhotra Pipes", "Chawla Aggregates", "Saxena Labour Contract", "Pillai Fabricators", "Agarwal Ply", "Thakur Scaffolding"],
  site: ["Site A – Ring Road", "Site B – Station Road", "Site C – Lake View", "Site D – Civil Lines", "Site E – MIDC Phase 2", "Site F – Airport Road", "Site G – Old City", "Site H – Nehru Nagar"],
  item: ["Cement OPC 53", "TMT Bar 12 mm", "River Sand", "Red Bricks", "Aggregate 20 mm", "Binding Wire", "Tiles 2×2", "PVC Pipe 4 in", "Paint (Exterior)", "Plywood 18 mm", "Ready Mix M25", "Shuttering Ply"],
  bank: ["Demo Bank – 1001", "Demo Bank – 1002", "City Co-op Bank – 2001", "City Co-op Bank – 2002", "Salary Bank – 3001", "Salary Bank – 3002"],
  loan: ["Machinery Loan 1", "Working Capital Loan", "Vehicle Loan 1", "Vehicle Loan 2", "Short Term Loan 1", "Short Term Loan 2"],
};
// more parties than the hand-picked list: surname × trade, still one fixed order
const SUR = ["Sharma", "Gupta", "Verma", "Patel", "Singh", "Kumar", "Mehta", "Joshi", "Rao", "Iyer", "Khan", "Desai", "Bose", "Reddy", "Malhotra", "Chawla", "Saxena", "Pillai", "Agarwal", "Thakur", "Kapoor", "Bhatt", "Naidu", "Ghosh", "Menon"];
const TRADE = ["Traders", "Suppliers", "Constructions", "Enterprises", "& Sons", "Infra", "Agencies", "Works"];
for (const t of TRADE) for (const n of SUR) { const v = `${n} ${t}`; if (!POOL.party.includes(v)) POOL.party.push(v); }
const NUMBERED = { company: "Demo Company", person: "Team Member", party: "Party", site: "Site", item: "Item", bank: "Bank", loan: "Loan" };
const used = Object.fromEntries(Object.keys(POOL).map((k) => [k, 0]));
const map = {};
for (const [name, kind] of [...found].sort((a, b) => a[0].localeCompare(b[0]))) {
  const i = used[kind]++;
  map[name] = POOL[kind][i] ?? `${NUMBERED[kind]} ${i + 1}`;
}
// longer names first, so "TEST T2T24B21 PayBank - 5954" is swapped before "TEST T2T24B21"
const order = Object.keys(map).sort((a, b) => b.length - a.length);
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const swap = new RegExp(order.filter((n) => n.length >= 4).map(esc).join("|"), "g");

// ---- 3. phones, company code, the remaining test tags inside free text --------------------------------------------
const phones = new Map();
const phone = (p) => { if (!phones.has(p)) phones.set(p, `90000${String(10000 + phones.size).slice(-5)}`); return phones.get(p); };
const tags = new Map();
const tag = (m, p) => { if (!tags.has(m)) tags.set(m, `${p}${1001 + [...tags.keys()].filter((k) => tags.get(k).startsWith(p)).length}`); return tags.get(m); };
const FREE = new Set(["remarks", "note", "notes", "narration", "description", "reason", "comment"]);
function clean(s, key) {
  if (map[s] !== undefined) return map[s];
  let t = s.replace(swap, (m) => map[m]);
  t = t.replace(/(?<![\d₹,.])(?:\+91[- ]?)?[6-9]\d{9}(?!\d)/g, (m) => phone(m));
  t = t.replace(/ST7301/g, "DEMO01").replace(/Step One Test Co/g, "Demo Builders Pvt Ltd").replace(/Step1 Owner/g, "Demo Owner");
  // test tags left inside other text: one tag = one demo tag, everywhere
  t = t.replace(/\bS4T(\d+)/g, (m) => tag(m, "DM")).replace(/\bL47\d+/g, (m) => tag(m, "LN")).replace(/\bT2T\w+/g, (m) => tag(m, "TX")).replace(/\bTEST_?P?\d*\s*/g, "");
  // a free-text note that still carries a test tag ("S4T53963 oi", "L4786713 lock test") becomes a plain demo note
  if (FREE.has(key) && /\b(TEST|S4T\d+|L47\d+|T2T\w+|S\d+T\d+)/i.test(t)) t = "Demo note";
  return t;
}
function walk(o, key) {
  if (Array.isArray(o)) return o.map((x) => walk(x, key));
  if (o && typeof o === "object") return Object.fromEntries(Object.entries(o).map(([k, v]) => [k, walk(v, k)]));
  return typeof o === "string" ? clean(o, key) : o;
}

// ---- 4. write ------------------------------------------------------------------------------------------------------
fs.rmSync(new URL("../../.snapshot/demo/", import.meta.url).pathname, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const answers = {};
for (const [pq, h, r] of bodies) {
  const out = { ...r, path: r.path, body: walk(r.body), _fixture: "Phase 41 store demo company: a recorded test-company Owner answer, names swapped (mapping.json), figures as recorded" };
  fs.writeFileSync(OUT + h.file, JSON.stringify(out));
  answers[pq] = { ...h, fixture: true };
}
fs.writeFileSync(OUT + "manifest.json", JSON.stringify({ company: "demo", role: "owner", fixture: true, from: "the recorded test-company Owner answers", updated: new Date().toISOString(), answers }, null, 1));
fs.writeFileSync(new URL("../../.snapshot/demo/", import.meta.url).pathname + "mapping.json", JSON.stringify({ fixture: true, names: map, tags: Object.fromEntries(tags), phones: Object.fromEntries(phones) }, null, 1));
console.log(`demo fixture: ${Object.keys(answers).length} answers, ${Object.keys(map).length} names mapped, ${phones.size} phones scrambled → .snapshot/demo/`);
const missing = WANT.filter((pq) => !answers[pq]);
if (missing.length) console.log("not recorded (left to the runner's samples):", missing.join(", "));
