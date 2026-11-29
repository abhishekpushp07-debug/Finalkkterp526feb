() => {
  const pm = window.__pm || {};
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const res = performance.getEntriesByType('resource');
  const kind = r => r.name.includes('/api/') ? 'api' : /\.js(\?|$)/.test(r.name) ? 'js' : /\.css(\?|$)|fonts\.googleapis/.test(r.name) ? 'css' : /fonts\.gstatic|\.woff2?/.test(r.name) ? 'font' : /\.(webp|png|jpe?g|svg|gif)(\?|$)/.test(r.name) ? 'img' : 'other';
  const by = {};
  res.forEach(r => { const k = kind(r); by[k] = by[k] || { n: 0, xfer: 0, body: 0 }; by[k].n++; by[k].xfer += r.transferSize || 0; by[k].body += r.decodedBodySize || 0; });
  const api = res.filter(r => kind(r) === 'api').map(r => ({ u: r.name.replace(location.origin, '').replace(/[0-9a-f]{8}-[0-9a-f-]{27}/g, '{id}').slice(0, 110), s: Math.round(r.startTime), d: Math.round(r.duration), srv: (r.serverTiming || []).map(t => Math.round(t.duration))[0], kb: Math.round((r.decodedBodySize || 0) / 1024) }));
  const counts = {}; api.forEach(a => { const k = a.u.split('?')[0]; counts[k] = (counts[k] || 0) + 1; });
  const big = res.filter(r => kind(r) !== 'api').sort((a, b) => (b.transferSize || b.decodedBodySize) - (a.transferSize || a.decodedBodySize)).slice(0, 8)
    .map(r => ({ u: r.name.replace(location.origin, '').slice(-60), xferKB: Math.round((r.transferSize || 0) / 1024), bodyKB: Math.round((r.decodedBodySize || 0) / 1024), s: Math.round(r.startTime), d: Math.round(r.duration) }));
  return {
    ttfb: Math.round(nav.responseStart || 0), dcl: Math.round(nav.domContentLoadedEventEnd || 0), load: Math.round(nav.loadEventEnd || 0),
    fcp: Math.round(pm.fcp || 0), lcp: Math.round(pm.lcp || 0), lcpEl: pm.lcpEl, lcpUrl: pm.lcpUrl, cls: +(pm.cls || 0).toFixed(4), shifts: (pm.shifts || []).slice(0, 8),
    longTasks: (pm.long || []).length, longTotal: (pm.long || []).reduce((s, l) => s + l[1], 0), longMax: Math.max(0, ...(pm.long || []).map(l => l[1])),
    tbtApprox: (pm.long || []).reduce((s, l) => s + Math.max(0, l[1] - 50), 0), events: (pm.events || []).sort((a, b) => b.d - a.d).slice(0, 5),
    byKind: by, apiCount: api.length, dupApi: Object.entries(counts).filter(([, n]) => n > 1), apiList: api.slice(0, 40), big, domNodes: document.getElementsByTagName('*').length,
    jsHeapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null,
  };
}
