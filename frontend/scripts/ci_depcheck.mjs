// INTENTION: Fail build if unused dependencies exist (world-best dependency hygiene).
// Uses depcheck JSON output. Supports WARN mode via DEPCHECK_MODE=warn.

import { execSync } from "node:child_process";

const MODE = (process.env.DEPCHECK_MODE || "fail").toLowerCase(); // "fail" | "warn"

// Allowlist for known false-positives (edit if needed)
const ALLOW_UNUSED = new Set([
  // CRA/craco internal deps — used by build toolchain, not directly imported in src/
  "@babel/plugin-proposal-private-property-in-object",
  "@eslint/js",
  "autoprefixer",
  "eslint",
  "eslint-plugin-import",
  "eslint-plugin-jsx-a11y",
  "eslint-plugin-react",
  "eslint-plugin-react-hooks",
  "globals",
  "postcss",
  "source-map-explorer",
]);

function failOrWarn(msg) {
  if (MODE === "warn") {
    console.warn(`WARN: ${msg}`);
    return;
  }
  console.error(`FAIL: ${msg}`);
  process.exit(1);
}

let raw = "";
try {
  raw = execSync("npx depcheck --json", { stdio: ["ignore", "pipe", "pipe"], timeout: 60000 }).toString();
} catch (e) {
  // depcheck exits non-zero sometimes; still parse output if present
  raw = (e.stdout || "").toString();
  if (!raw) failOrWarn("depcheck failed to run and produced no output.");
}

let data;
try {
  data = JSON.parse(raw);
} catch {
  failOrWarn("depcheck did not return valid JSON. Run `npx depcheck` manually to inspect.");
}

const unusedDeps = (data.dependencies || []).filter((x) => !ALLOW_UNUSED.has(x));
const unusedDevDeps = (data.devDependencies || []).filter((x) => !ALLOW_UNUSED.has(x));

if (unusedDeps.length || unusedDevDeps.length) {
  console.log("== DEPCHECK REPORT ==");
  if (unusedDeps.length) console.log("Unused dependencies:", unusedDeps.join(", "));
  if (unusedDevDeps.length) console.log("Unused devDependencies:", unusedDevDeps.join(", "));
  failOrWarn("Unused packages detected. Remove them or add to ALLOW_UNUSED with proof.");
}

console.log("PASS: depcheck clean ✅");
