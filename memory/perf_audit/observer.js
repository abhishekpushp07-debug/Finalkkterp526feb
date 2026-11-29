(() => {
  const pm = window.__pm = { lcp: 0, lcpEl: '', lcpSize: 0, cls: 0, shifts: [], long: [], events: [], fcp: 0 };
  const name = n => !n ? '?' : `${n.nodeName}${n.getAttribute && n.getAttribute('data-testid') ? '#' + n.getAttribute('data-testid') : ''}${n.className && typeof n.className === 'string' ? '.' + n.className.split(' ').slice(0, 3).join('.') : ''}`;
  const obs = (type, fn, extra = {}) => { try { new PerformanceObserver(l => l.getEntries().forEach(fn)).observe({ type, buffered: true, ...extra }); } catch (e) {} };
  obs('largest-contentful-paint', e => { pm.lcp = e.startTime; pm.lcpEl = e.element ? name(e.element).slice(0, 90) : (e.url || ''); pm.lcpSize = e.size; pm.lcpUrl = e.url || ''; });
  obs('layout-shift', e => { if (!e.hadRecentInput) { pm.cls += e.value; pm.shifts.push({ v: +e.value.toFixed(4), t: Math.round(e.startTime), src: (e.sources || []).slice(0, 3).map(s => name(s.node).slice(0, 70)) }); } });
  obs('longtask', e => pm.long.push([Math.round(e.startTime), Math.round(e.duration)]));
  obs('event', e => { if (e.interactionId) pm.events.push({ n: e.name, d: Math.round(e.duration), t: Math.round(e.startTime), tgt: name(e.target).slice(0, 60) }); }, { durationThreshold: 16 });
  obs('paint', e => { if (e.name === 'first-contentful-paint') pm.fcp = e.startTime; });
})();
