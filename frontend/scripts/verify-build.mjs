// INTENTION: Fail build if any forbidden backend domain string is baked into output JS.
// This prevents stale REACT_APP_BACKEND_URL from reaching production.
import fs from "fs";
import path from "path";

const BUILD_DIR = path.resolve("build");
const FORBIDDEN = [
  "erp-corruption-fix.preview.emergentagent.com",
  "db-invariants-check.preview.emergentagent.com",
  "zero-hallucination.preview.emergentagent.com",
];

function walk(dir, out = []) {
  for (const name of fs.readdirSync(dir)) {
    const p = path.join(dir, name);
    const st = fs.statSync(p);
    if (st.isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
}

const jsFiles = walk(BUILD_DIR).filter(p => p.endsWith(".js"));
let hits = [];

for (const f of jsFiles) {
  const txt = fs.readFileSync(f, "utf8");
  for (const bad of FORBIDDEN) {
    if (txt.includes(bad)) hits.push({ file: path.relative(BUILD_DIR, f), domain: bad });
  }
}

if (hits.length) {
  console.error("FORBIDDEN DOMAIN FOUND IN BUILD:");
  hits.forEach(h => console.error(`  ${h.domain} in ${h.file}`));
  process.exit(1);
}
console.log("OK: No forbidden domains baked into build.");
