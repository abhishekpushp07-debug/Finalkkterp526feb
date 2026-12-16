// Phase 33 pocket 2 (test-side): which sources fill the release JS bundle. Metro writes one source-map section per
// module; a module's size is the generated text between its section offset and the next one.
// usage: node scripts/speed/bundle-map.mjs <bundle.js>   (TOP=40, FILES=<substring> for single files)
import { Buffer } from "node:buffer";
import fs from "node:fs";

const js = process.argv[2];
const lines = fs.readFileSync(js, "utf8").split("\n");
const { sections } = JSON.parse(fs.readFileSync(js + ".map", "utf8"));
const lineStart = [0];
for (const l of lines) lineStart.push(lineStart[lineStart.length - 1] + Buffer.byteLength(l) + 1);
const at = (o) => lineStart[o.line] + o.column;
const bySource = new Map();
sections.forEach((s, i) => {
  const end = i + 1 < sections.length ? at(sections[i + 1].offset) : lineStart[lines.length];
  const src = s.map.sources?.[0] ?? "(unmapped)";
  bySource.set(src, (bySource.get(src) ?? 0) + end - at(s.offset));
});
const pkg = (s) => {
  const i = s.lastIndexOf("node_modules/");
  if (i < 0) return "app: " + s.replace(/^.*?\/mobile\//, "").split("/").slice(0, 2).join("/");
  const p = s.slice(i + 13).split("/");
  return p[0].startsWith("@") ? p[0] + "/" + p[1] : p[0];
};
const byPkg = new Map();
for (const [s, n] of bySource) byPkg.set(pkg(s), (byPkg.get(pkg(s)) ?? 0) + n);
const total = [...byPkg.values()].reduce((a, b) => a + b, 0);
console.log("modules", sections.length, "bytes", total, "file", fs.statSync(js).size);
for (const [k, n] of [...byPkg].sort((a, b) => b[1] - a[1]).slice(0, Number(process.env.TOP ?? 30))) console.log(String(n).padStart(9), ((100 * n) / total).toFixed(1).padStart(5) + "%", k);
if (process.env.FILES) for (const [k, n] of [...bySource].filter(([s]) => s.includes(process.env.FILES)).sort((a, b) => b[1] - a[1]).slice(0, 25)) console.log(String(n).padStart(9), k.replace(/^.*node_modules\//, ""));
