// Phase 33 pockets 7/10/16 (test-side): why a step takes its time. React commits + which components rendered (the
// DevTools hook: a fiber with PerformedWork rendered in that commit), long tasks, and the report request's timing.
// usage: MODE=dev|prod [CPU=4] node scripts/speed/why.mjs
import { createRequire } from "node:module";
const { open, toHome, mem, base } = await import("./measure.mjs");
const { expect } = createRequire("/usr/lib/node_modules/")("@playwright/test");

const HOOK = () => {
  const counts = new Map();
  window.__renders = { commits: 0, counts };
  window.__resetRenders = () => { window.__renders.commits = 0; counts.clear(); window.__roots?.clear(); };
  const PRIM = /^(View|Text|Stop|Path|Svg|Defs|G|Rect|Circle|Pressable|LocaleProvider|LinearGradient|NativeLinearGradient|memo\/forward|anon|Image|ScrollView|Animated.*|AnimatedComponent.*|Shape|Line|RadialGradient|Mask|ClipPath|Ellipse|Polyline|Polygon|TextInput|RNSVG.*|ExpoImage|BlurView|.*Provider|.*Context.*|Screen.*|Route|Suspense.*)$/;
  window.__topRenders = (n) => [...counts].filter(([k]) => !PRIM.test(k)).sort((a, b) => b[1] - a[1]).slice(0, n);
  const nameOf = (f) => { const t = f.type; return typeof t === "function" ? t.displayName || t.name || "anon" : t && typeof t === "object" ? (t.displayName || t.render?.displayName || t.render?.name || t.type?.displayName || t.type?.name || "memo/forward") : null; };
  const roots = new Map();
  window.__roots = roots;
  const isComp = (f) => f.tag === 0 || f.tag === 1 || f.tag === 11 || f.tag === 14 || f.tag === 15;
  const walk = (f, parentWorked = true) => {
    while (f) {
      const worked = isComp(f) ? !f.alternate || !!(f.flags & 1) : parentWorked;
      if (isComp(f) && worked && !parentWorked) { let n = nameOf(f), q = f.return, path = []; while (q && path.length < 4) { if (isComp(q)) path.push(nameOf(q)); q = q.return; } const k = n + " < " + path.join(" < "); roots.set(k, (roots.get(k) ?? 0) + 1); }
      if ((!f.alternate || f.flags & 1) && (f.tag === 0 || f.tag === 1 || f.tag === 11 || f.tag === 14 || f.tag === 15)) { const n = nameOf(f); if (n) counts.set(n, (counts.get(n) ?? 0) + 1); }
      // a bailed-out subtree keeps its old fibers (and old flags): only walk a child list that was rebuilt
      if (f.child && (!f.alternate || f.child !== f.alternate.child)) walk(f.child, isComp(f) ? worked : parentWorked);
      f = f.sibling;
    }
  };
  window.__REACT_DEVTOOLS_GLOBAL_HOOK__ = {
    renderers: new Map(), supportsFiber: true, isDisabled: false, checkDCE() {},
    inject(r) { const id = this.renderers.size + 1; this.renderers.set(id, r); return id; },
    onCommitFiberRoot(_id, root) {
      window.__renders.commits++;
      const before = new Map(counts);
      walk(root.current.child);
      if (window.__detail) window.__detail.push([Math.round(performance.now()), [...counts].filter(([k, v]) => v !== (before.get(k) ?? 0) && !PRIM.test(k)).map(([k, v]) => k + ":" + (v - (before.get(k) ?? 0))).slice(0, 8).join(" ")]);
    },
    onCommitFiberUnmount() {}, onPostCommitFiberRoot() {}, onScheduleFiberRoot() {},
  };
  window.__long = [];
  new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__long.push([Math.round(e.startTime), Math.round(e.duration)]))).observe({ type: "longtask", buffered: true });
};

const url = await base();
const s = await open(url, { init: HOOK });
const p = s.page;
const step = async (name, fn) => {
  await p.evaluate(() => { window.__resetRenders(); window.__long = []; });
  const t0 = await p.evaluate(() => performance.now());
  const r = await fn();
  const out = await p.evaluate((t0) => ({ commits: window.__renders.commits, top: window.__topRenders(Number(window.__N ?? 25)), roots: [...window.__roots].sort((a, b) => b[1] - a[1]).slice(0, 15), long: window.__long.filter(([t]) => t >= t0) }), t0);
  console.log(name, JSON.stringify({ r, ...out }));
};
await toHome(p);
await expect(p.getByTestId("home")).toBeVisible();
await step("home-idle-0-5s", () => p.waitForTimeout(5000));
await step("home-idle-5-10s", () => p.waitForTimeout(5000));
if (process.env.DETAIL) await p.evaluate(() => (window.__detail = []));
await step("home-to-report", async () => {
  await p.getByTestId("grid-current-status").click();
  const t = await p.evaluate(() => window.__when(`__vis('[data-testid^="block-"]') && !__vis('[data-testid="report-skeleton"]')`));
  const tap = await p.evaluate(() => window.__tap.t);
  const res = await p.evaluate(() => performance.getEntriesByType("resource").filter((e) => e.startTime > window.__tap.t - 5).map((e) => [e.name.split("/").pop().slice(0, 40), Math.round(e.startTime), Math.round(e.responseEnd)]));
  return { tap: Math.round(tap), ready: Math.round(t), ms: Math.round(t - tap), fetch: res };
});
await step("report-idle-3s", () => p.waitForTimeout(3000));
if (process.env.DETAIL) console.log((await p.evaluate(() => window.__detail)).map((d) => d.join(" ")).join("\n"));
console.log("mem", JSON.stringify(await mem(s.cdp)));
await s.browser.close();
process.exit(0);
