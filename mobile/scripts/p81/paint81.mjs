// Phase 81 (test-side): Home first paint, 10 cold opens on the snapshot answers (dev preview). usage: TAG=before node scripts/p81/paint81.mjs
process.env.MODE = process.env.MODE ?? "dev";
const { base, open, toHome } = await import("../speed/measure.mjs");
const N = Number(process.env.TRIALS ?? 10);
const med = (a) => { const b = [...a].sort((x, y) => x - y); return b[Math.floor((b.length - 1) / 2)]; };
const url = await base();
const own = [], shell = [];
for (let i = 0; i < N; i++) {
  const s = await open(url);
  try { const h = await toHome(s.page); own.push(h.pinToReady - h.pinWait); shell.push(h.pinToShell); } catch (e) { console.log("run", i, String(e).slice(0, 120)); }
  await s.browser.close();
}
console.log(process.env.TAG ?? "", JSON.stringify({ ownMs: { runs: own.map(Math.round), median: Math.round(med(own)) }, shellMs: { runs: shell.map(Math.round), median: Math.round(med(shell)) } }));
process.exit(0);
