// Test-side only (never shipped): the guide's sample answers (/app/docs/owner-app/samples, read only) for the app's calls,
// so the saved checks can run while the preview test website is down. Nothing here is sent anywhere.
import fs from "node:fs";

const SAMPLES = "/app/docs/owner-app/samples/";
// Answers recorded from the preview test website earlier (Step One Test Co, fictional data; no token, phone or PIN in them).
const RECORDED = new URL("./recorded/", import.meta.url).pathname;
const recorded = (name) => (fs.existsSync(RECORDED + name) ? JSON.parse(fs.readFileSync(RECORDED + name, "utf8")) : null);
const MASTERS = "/app/docs/owner-app/guide-5/data/masters.json";

// The sample files are cut short for reading: a list ends in a "... N more" string. A real answer never has that,
// and the app reads such a string as an object (e.g. "...".sub is String.prototype.sub, a function), so drop them (O-1).
const PLACEHOLDER = /^\.\.\. \d+ more$/;
export function scrub(o) {
  if (Array.isArray(o)) return o.filter((x) => !(typeof x === "string" && PLACEHOLDER.test(x))).map(scrub);
  if (o && typeof o === "object") return Object.fromEntries(Object.entries(o).map(([k, v]) => [k, scrub(v)]));
  return o;
}

// Phase 29: the recording of the preview test website's READ answers (/app/mobile/.snapshot, gitignored; see SNAPSHOT.md).
// Looked up first, by the exact address the app asks (path + query), per company and role; the guide samples are the fallback.
const SNAP = new URL("../../.snapshot/", import.meta.url).pathname;
const manifests = new Map();
export function fromSnapshot(company, role, pathQuery) {
  const key = `${company}/${role}`;
  if (!manifests.has(key)) {
    const f = `${SNAP}${key}/manifest.json`;
    manifests.set(key, fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")).answers : null);
  }
  const answers = manifests.get(key);
  if (!answers) return null;
  const hit = answers[pathQuery] ?? (pathQuery.startsWith("/reports/") || pathQuery.startsWith("/check/") ? null : answers[pathQuery.split("?")[0]]);
  if (!hit) return null;
  const r = JSON.parse(fs.readFileSync(`${SNAP}${key}/${hit.file}`, "utf8"));
  return { status: r.status, body: r.body, headers: r.headers ?? {} };
}
export const hasSnapshot = () => fs.existsSync(SNAP);

const load = (name) => {
  const p = SAMPLES + name;
  return fs.existsSync(p) ? scrub(JSON.parse(fs.readFileSync(p, "utf8"))) : null;
};

// The tabs the app always shows (Bill / Payment); the cut-short sample catalog lost some of them.
const TAB_REPORTS = [
  ["register.bills", "Bills Register"],
  ["register.challans", "Supplier Challans"],
  ["register.kiraya", "Kiraya"],
  ["register.trip", "Trip"],
  ["register.fee", "Fee"],
  ["outstanding.payables", "Outstanding Payables"],
];

export function pick(path, persona = "owner") {
  const seg = path.split("/").filter(Boolean);
  if (!seg.length) return null;
  const cat = persona === "owner" ? "owner" : "supervisor"; // no checker catalog was recorded: a checker gets the supervisor's
  if (seg[0] === "catalog" && recorded(`catalog.${cat}.json`)) return recorded(`catalog.${cat}.json`);
  if (seg.join("/") === "universal/options") return recorded("universal-options.json");
  if (seg[0] === "universal" && seg.at(-1) === "outline") return recorded("universal-outline.json");
  if (seg[0] === "reports" && seg.length === 2 && recorded(`${seg[1]}.json`)) return recorded(`${seg[1]}.json`);
  if (seg[0] === "version") {
    const v = load("version.json") ?? {};
    v.guide_version = "5.0.1";
    v.person = persona === "owner" ? { name: "Step1 Owner", owner: true, super_admin: true } : { name: "Sample Person", owner: false, super_admin: false };
    return v;
  }
  if (seg[0] === "catalog") {
    const d = load("catalog.json");
    d.groups = d.groups.filter((g) => g && typeof g === "object");
    for (const g of d.groups) {
      g.reports = (g.reports ?? []).filter((r) => r && typeof r === "object");
      for (const r of g.reports) {
        r.available ??= true;
        r.filters ??= [];
        r.files ??= [];
        r.level_of ??= null;
      }
    }
    const have = new Set(d.groups.flatMap((g) => g.reports.map((r) => r.id)));
    const missing = TAB_REPORTS.filter(([id]) => !have.has(id));
    if (missing.length) d.groups.push({ key: "registers", name: "Registers", reports: missing.map(([id, name]) => ({ id, name, available: true, filters: [], files: [], level_of: null })) });
    d.home ??= [];
    d.more ??= [];
    return d;
  }
  const M = JSON.parse(fs.readFileSync(MASTERS, "utf8"));
  if (seg.join("/") === "masters") {
    const def = scrub(M.owner);
    // A checker's rights (guide data "limited": Step Checker) on the same masters.
    if (persona === "checker") for (const m of def.masters) m.can = M.limited.can[m.key] ?? Object.fromEntries(Object.keys(m.can).map((k) => [k, false]));
    return def;
  }
  if (seg[0] === "masters" && M.sample[seg[1]]) {
    const got = M.sample[seg[1]];
    if (seg.length === 2) return { rows: got.rows, next: null, total: got.total };
    return got.rows.find((r) => r.id === seg[2]) ?? null;
  }
  if (seg[0] === "alive") return { pipeline: "owner-app/v1", guide_version: "5.0.1", ok: true };
  if (seg[0] === "entries" && load(`entry.${seg[1]}.json`)) return load(`entry.${seg[1]}.json`);
  if (seg[0] === "checking" && seg.at(-1) === "photos") return recorded("checking-photos.json") ?? load("photos.owner.json");
  if (seg[0] === "checking" && seg.at(-1) === "open") {
    // A recorded decidable /open answer, made the card's own: someone else's entry can be decided, one's own cannot (website rule).
    const base = recorded("checking-open.json") ?? load("checking-entry.json");
    const list = load("checking-list.json");
    const card = (list?.entries ?? list?.items ?? []).find((e) => e.id === seg[2]);
    const own = Boolean(card?.own);
    return { ...base, module: seg[1], id: seg[2], own, can_decide: !own };
  }
  if (seg[0] === "checking" && seg.length >= 3) return load("checking-entry.json");
  if (seg[0] === "checking") return load("checking-list.json");
  if (seg[0] === "reports" && seg.length > 1) {
    const rid = seg[1];
    for (const n of [`${rid}.json`, seg.length > 2 ? `${rid}.${seg[2]}.json` : "", `${rid.replaceAll("_", "-")}.json`]) {
      const d = n && load(n);
      if (d) return d;
    }
    // A register tab with no sample of its own: the Bills Register shape (sample fill, labelled as such).
    if (rid.startsWith("register.") || rid === "outstanding.payables") return load("register.bills.json");
    return null;
  }
  let cands = [seg.join(".") + ".json", seg.join("-") + ".json", seg.at(-1) + ".json", seg[0] + ".json"];
  if (seg[0] === "registers" || seg[0] === "register") cands.unshift("register." + seg.slice(1).join(".") + ".json");
  if (seg[0] === "universal" && seg.length > 2) cands = [seg.at(-1) === "outline" ? "universal-outline.json" : seg.includes("chapters") ? "universal-chapter-summary.json" : "universal-book.json"];
  else if (seg[0] === "universal") cands = ["universal-" + (seg[1] ?? "book") + ".json", "universal-book.json", ...cands];
  if (seg[0] === "lists") cands.unshift("list-" + seg[1] + ".json");
  for (const n of cands) {
    const d = load(n);
    if (d) return d;
  }
  return null;
}
