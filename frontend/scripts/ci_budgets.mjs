// INTENTION: Enforce strict bundle + build budgets for world-best ERP.
// Works with CRA build output in /build. Fails CI if budgets exceeded.
// Supports WARN mode via BUDGET_MODE=warn (exits 0 but prints warnings).

import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const BUILD_DIR = process.env.BUILD_DIR || "build";
const MODE = (process.env.BUDGET_MODE || "fail").toLowerCase(); // "fail" | "warn"

const KB = 1024;
const MB = 1024 * 1024;

const BUDGET_MAIN_GZIP_KB = Number(process.env.BUDGET_MAIN_GZIP_KB || 300);
const BUDGET_TOTAL_JS_GZIP_KB = Number(process.env.BUDGET_TOTAL_JS_GZIP_KB || 2000);
const BUDGET_BUILD_OUTPUT_MB = Number(process.env.BUDGET_BUILD_OUTPUT_MB || 10);
const BUDGET_MAX_LAZY_CHUNK_GZIP_KB = Number(process.env.BUDGET_MAX_LAZY_CHUNK_GZIP_KB || 350);

function walk(dir) {
  const out = [];
  for (const name of fs.readdirSync(dir)) {
    const p = path.join(dir, name);
    const st = fs.statSync(p);
    if (st.isDirectory()) out.push(...walk(p));
    else out.push(p);
  }
  return out;
}

function gzipSize(buf) {
  return zlib.gzipSync(buf, { level: 9 }).byteLength;
}

function fmtKB(bytes) {
  return `${(bytes / KB).toFixed(1)} KB`;
}
function fmtMB(bytes) {
  return `${(bytes / MB).toFixed(2)} MB`;
}

function failOrWarn(msg) {
  if (MODE === "warn") {
    console.warn(`WARN: ${msg}`);
    return;
  }
  console.error(`FAIL: ${msg}`);
  process.exitCode = 1;
}

function assertFileExists(p) {
  if (!fs.existsSync(p)) {
    failOrWarn(`Missing required file: ${p}`);
  }
}

const buildPath = path.resolve(BUILD_DIR);
assertFileExists(buildPath);
assertFileExists(path.join(buildPath, "index.html"));

// Collect build output size (exclude source maps if present)
const allFiles = walk(buildPath).filter((p) => !p.endsWith(".map"));
let buildBytes = 0;
for (const f of allFiles) buildBytes += fs.statSync(f).size;

// Collect JS files
const jsFiles = allFiles.filter((p) => p.endsWith(".js"));
const jsStats = jsFiles.map((f) => {
  const buf = fs.readFileSync(f);
  const raw = buf.byteLength;
  const gz = gzipSize(buf);
  return { file: f, raw, gz };
});

// Find main chunk(s): CRA usually has build/static/js/main.*.js
const mainCandidates = jsStats.filter((x) => /\/static\/js\/main\..+\.js$/.test(x.file.replaceAll("\\", "/")));
const main = mainCandidates.sort((a, b) => b.gz - a.gz)[0];

const totalJsGz = jsStats.reduce((s, x) => s + x.gz, 0);

// Lazy chunk max (exclude main.*.js)
const lazyChunks = jsStats.filter((x) => !/\/static\/js\/main\..+\.js$/.test(x.file.replaceAll("\\", "/")));
const maxLazy = lazyChunks.sort((a, b) => b.gz - a.gz)[0];

// Report (top 12)
const top = [...jsStats].sort((a, b) => b.gz - a.gz).slice(0, 12);

console.log("== CI BUDGET REPORT ==");
console.log(`BUILD_DIR: ${buildPath}`);
console.log(`MODE: ${MODE}`);
console.log(`Build output (no .map): ${fmtMB(buildBytes)} (budget <= ${BUDGET_BUILD_OUTPUT_MB} MB)`);
console.log(`Total JS gzip: ${fmtKB(totalJsGz)} (budget <= ${BUDGET_TOTAL_JS_GZIP_KB} KB)`);
if (main) console.log(`Main gzip: ${fmtKB(main.gz)} (budget <= ${BUDGET_MAIN_GZIP_KB} KB)`);
else console.log("Main chunk not found (expected static/js/main.*.js)");
if (maxLazy) console.log(`Max lazy chunk gzip: ${fmtKB(maxLazy.gz)} (budget <= ${BUDGET_MAX_LAZY_CHUNK_GZIP_KB} KB)`);
console.log("\nTop chunks by gzip:");
for (const x of top) {
  const rel = path.relative(buildPath, x.file).replaceAll("\\", "/");
  console.log(`- ${fmtKB(x.gz)}  (raw ${fmtKB(x.raw)})  ${rel}`);
}
console.log("");

// Gates
if (buildBytes > BUDGET_BUILD_OUTPUT_MB * MB) {
  failOrWarn(`Build output too large: ${fmtMB(buildBytes)} > ${BUDGET_BUILD_OUTPUT_MB} MB`);
}
if (totalJsGz > BUDGET_TOTAL_JS_GZIP_KB * KB) {
  failOrWarn(`Total JS gzip too large: ${fmtKB(totalJsGz)} > ${BUDGET_TOTAL_JS_GZIP_KB} KB`);
}
if (!main) {
  failOrWarn(`Main chunk not detected. Verify CRA output path static/js/main.*.js`);
} else if (main.gz > BUDGET_MAIN_GZIP_KB * KB) {
  failOrWarn(`Main gzip too large: ${fmtKB(main.gz)} > ${BUDGET_MAIN_GZIP_KB} KB`);
}
if (maxLazy && maxLazy.gz > BUDGET_MAX_LAZY_CHUNK_GZIP_KB * KB) {
  failOrWarn(`Largest lazy chunk too large: ${fmtKB(maxLazy.gz)} > ${BUDGET_MAX_LAZY_CHUNK_GZIP_KB} KB`);
}

if (process.exitCode === 1) {
  console.error("\nACTION: Reduce bundle via lazy-load, icon registry, or remove heavy deps. Budgets are strict by design.");
} else {
  console.log("PASS: All budgets within limits ✅");
}
