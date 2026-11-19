// Injected into page: compares the rendered register view with the captured API payload. Usage: window.__b15check(payload, alertKeys)
window.__b15check = (data, alertMap) => {
  const q = s => document.querySelector(`[data-testid="${s}"]`);
  const num = t => { if (t == null) return null; t = t.replace(/[₹,%\s]/g, '').replace('−', '-'); if (t === '—' || t === '') return null; return Number(t); };
  const out = { tiles: [], tables: [], totals: [], alerts: [], problems: [] };
  const sum = data.sections.summary || {};
  document.querySelectorAll('[data-testid^="register-tile-"]').forEach(el => {
    const key = el.dataset.testid.replace('register-tile-', ''); const ui = el.textContent.trim(); const api = sum[key];
    const n = num(ui); const ok = (api == null && (ui === '—' || n === 0 || n === null)) || (typeof api === 'number' && n != null && Math.abs(n - api) < 0.006) || String(api) === ui;
    if (!ok) out.problems.push(`tile ${key} UI=${ui} API=${api}`);
    out.tiles.push(key);
    const box = q(`register-tilebox-${key}`); const da = box && box.getAttribute('data-alert');
    const want = alertMap[key] && Number(api) > 0 ? alertMap[key] : null;
    if ((da || null) !== want) out.problems.push(`tile alert ${key} attr=${da} want=${want} val=${api}`);
    if (da) out.alerts.push(`${key}:${da}`);
  });
  document.querySelectorAll('[data-testid^="register-table-"][data-testid$="-count"]').forEach(el => {
    const name = el.dataset.testid.replace('register-table-', '').replace(/-count$/, '');
    const ui = Number(el.textContent.replace(/[()]/g, '')); const api = (data.sections[name] || []).length;
    const rows = document.querySelectorAll(`[data-testid^="register-row-${name}-"]:not([data-testid$="-source"])`).length || document.querySelectorAll(`[data-testid^="register-mcard-${name}-"][data-testid]`).length;
    out.tables.push(`${name}:${ui}/${api}/rows${rows}`);
    if (ui !== api) out.problems.push(`table ${name} count UI=${ui} API=${api}`);
    document.querySelectorAll(`[data-testid^="register-total-${name}-"]`).forEach(td => {
      const key = td.dataset.testid.replace(`register-total-${name}-`, ''); const t = td.textContent.trim();
      if (!t || t === 'Total') return;
      let s = 0; document.querySelectorAll(`[data-testid^="register-cell-${name}-"][data-testid$="-${key}"]`).forEach(c => { if (c.dataset.testid === `register-cell-${name}-${c.dataset.testid.split('-').slice(-2,-1)}-${key}`) {} s += Math.round((num(c.textContent) || 0) * 1000); });
      const apiSum = (data.sections[name] || []).reduce((a, r) => a + Math.round((Number(r[key]) || 0) * 1000), 0) / 1000;
      s = s / 1000; const n = num(t);
      if (Math.abs(n - s) > 0.011 || Math.abs(n - apiSum) > 0.011) out.problems.push(`total ${name}.${key} UI=${t} rowsum=${s} apisum=${apiSum}`);
      if (t.includes('₹') && !/\.\d\d$/.test(t)) out.problems.push(`money no paise ${name}.${key} ${t}`);
      out.totals.push(`${name}.${key}=${t}`);
    });
  });
  const view = q('register-report-view'); out.view = !!view; out.raw = view ? /\{\s*"/.test(view.textContent) : null;
  out.overflow = [document.documentElement.scrollWidth, window.innerWidth];
  return out;
};
