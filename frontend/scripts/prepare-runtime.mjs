// Prepare a clean checkout before the zero-dependency static server starts.
// Only this public config value is emitted; never copy backend secrets.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const BUILD = path.join(ROOT, "build");
const ENV_FILE = path.join(ROOT, ".env");

function publicBackendUrl() {
  let value = process.env.REACT_APP_BACKEND_URL;
  if (!value && fs.existsSync(ENV_FILE)) {
    const match = fs.readFileSync(ENV_FILE, "utf8").match(/^\s*(?:export\s+)?REACT_APP_BACKEND_URL\s*=\s*(.*?)\s*$/m);
    value = match?.[1];
    if (value?.startsWith('"') || value?.startsWith("'")) {
      if (value.at(-1) !== value[0]) throw new Error("Malformed public backend URL configuration");
      value = value.slice(1, -1);
    } else {
      value = value?.replace(/\s+#.*$/, "");
    }
  }
  if (!value?.trim()) throw new Error("REACT_APP_BACKEND_URL is required in the runtime environment or frontend/.env");
  const parsed = new URL(value.trim());
  if (!["http:", "https:"].includes(parsed.protocol) || parsed.username || parsed.password) {
    throw new Error("REACT_APP_BACKEND_URL must be a public HTTP(S) URL without credentials");
  }
  return value.trim().replace(/\/$/, "");
}

function buildComplete() {
  try {
    const manifest = JSON.parse(fs.readFileSync(path.join(BUILD, "asset-manifest.json"), "utf8"));
    return fs.existsSync(path.join(BUILD, "index.html")) && Array.isArray(manifest.entrypoints)
      && manifest.entrypoints.length > 0 && manifest.entrypoints.every(name => fs.existsSync(path.join(BUILD, name)));
  } catch {
    return false;
  }
}

const backendUrl = publicBackendUrl();
if (!buildComplete()) {
  console.log("[runtime] Missing/incomplete frontend build; creating production assets.");
  execFileSync("yarn", ["build"], {
    cwd: ROOT, stdio: "inherit",
    env: { ...process.env, REACT_APP_BACKEND_URL: backendUrl },
  });
  if (!buildComplete()) throw new Error("Frontend build did not produce a complete asset manifest");
}

// Preserve legacy direct build-time URL call sites after preview forks. Do not
// run shell substitutions against config values, and do not touch binary assets.
function refreshPreviewUrls(directory) {
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const file = path.join(directory, entry.name);
    if (entry.isDirectory()) refreshPreviewUrls(file);
    else if (/\.(?:js|map|html)$/.test(entry.name)) {
      const before = fs.readFileSync(file, "utf8");
      const after = before.replace(/https:\/\/[a-z0-9-]+\.preview\.emergentagent\.com/g, () => backendUrl);
      if (before !== after) fs.writeFileSync(file, after);
    }
  }
}
refreshPreviewUrls(BUILD);
fs.writeFileSync(path.join(BUILD, "env-config.js"),
  `window.__RUNTIME_CONFIG__ = ${JSON.stringify({ REACT_APP_BACKEND_URL: backendUrl })};\n`);
console.log("[runtime] Frontend assets and public runtime configuration ready.");