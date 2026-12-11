import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { ChevronDown, Check, Loader2 } from 'lucide-react';
import { installBusyReadRetry } from '../../services/busyReadRetry';
import { remember, remembered, visitKey } from '../../services/visitMemo';

export const reportApi = installBusyReadRetry(axios.create());
reportApi.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

export const periodQuery = (from, to) => (from && to ? `date_from=${from}&date_to=${to}` : '');

// Latest-request-wins GET: a slower earlier response can never overwrite newer filters.
// Seen in this visit = shown at once; old figures stay while new ones load (updating = true).
export const useReport = url => {
  const [state, setState] = useState(() => ({ data: remembered(visitKey(url)) ?? null, loading: true }));
  useEffect(() => {
    let live = true;
    const key = visitKey(url);
    setState(s => ({ data: remembered(key) ?? s.data, loading: true }));
    reportApi.get(url)
      .then(r => { remember(key, r.data); if (live) setState({ data: r.data, loading: false }); })
      .catch(() => live && setState({ data: null, loading: false }));
    return () => { live = false; };
  }, [url]);
  return { ...state, updating: state.loading && state.data != null };
};

// One Company Insights KPI for another period, from the same endpoint the page uses.
export const usePeriodKpi = (pick, from, to, skip) => {
  const key = skip ? '' : `${from}:${to}`;
  const [state, setState] = useState({ key: '', kpi: null, loading: false });
  useEffect(() => {
    if (!key) return undefined;
    let live = true;
    const memo = visitKey('detailed-analysis', from, to);
    const hit = remembered(memo);
    setState(s => ({ key, kpi: hit ? (hit.kpis || []).find(pick) || null : s.kpi, loading: true }));
    reportApi.get('/api/simple-reports/company/detailed-analysis', { params: { date_from: from, date_to: to } })
      .then(res => { remember(memo, res.data); if (live) setState({ key, kpi: (res.data.kpis || []).find(pick) || null, loading: false }); })
      .catch(() => live && setState({ key, kpi: null, loading: false }));
    return () => { live = false; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps
  // While a new period loads, the last figures stay on screen with the thin updating line.
  return state.key === key ? state : { key, kpi: state.kpi, loading: Boolean(key) };
};

export const Spinner = ({ color, testId }) => (
  <div data-testid={testId} style={{ display: 'flex', justifyContent: 'center', padding: 48 }}>
    <Loader2 style={{ width: 30, height: 30, color, animation: 'spin 1s linear infinite' }} />
  </div>
);

export const BodyNote = ({ testId, color = '#94a3b8', children }) => (
  <p data-testid={testId} style={{ textAlign: 'center', color, fontSize: 15, fontWeight: 600, padding: '40px 16px', margin: 0 }}>{children}</p>
);

const PickRow = ({ on, color, strong, children, ...rest }) => (
  <button type="button" role="option" aria-selected={on} {...rest}
    style={{ width: '100%', padding: '10px 14px', border: 'none', borderBottom: strong ? '1px solid #f1f5f9' : 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 10, background: on ? `color-mix(in srgb, ${color} 8%, #fff)` : '#fff', textAlign: 'left' }}>
    <span style={{ width: 18, height: 18, borderRadius: 5, border: `2px solid ${on ? color : '#cbd5e1'}`, background: on ? color : '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
      {on && <Check size={12} color="#fff" strokeWidth={3} />}
    </span>
    <span style={{ fontSize: 14, fontWeight: strong ? 800 : 600, color: strong ? color : '#374151' }}>{children}</span>
  </button>
);

// Multi-select filter in a popup header. Nothing selected = all.
export const PickList = ({ noun, options, selected, onToggle, onClear, open, onOpen, color, testId }) => (
  <div style={{ position: 'relative' }}>
    <button type="button" data-testid={testId} aria-expanded={open} onClick={onOpen}
      style={{ fontSize: 13, fontWeight: 700, padding: '9px 14px', borderRadius: 10, border: '1px solid rgba(255,255,255,0.3)', background: selected.length ? 'rgba(255,255,255,0.26)' : 'rgba(255,255,255,0.12)', color: '#fff', cursor: 'pointer', whiteSpace: 'nowrap', display: 'flex', alignItems: 'center', gap: 6 }}>
      {selected.length ? `${selected.length} ${noun}` : `All ${noun}`} <ChevronDown size={14} />
    </button>
    {open && (
      <div role="listbox" data-testid={`${testId}-list`} style={{ position: 'absolute', top: '100%', right: 0, marginTop: 6, background: '#fff', borderRadius: 12, boxShadow: '0 12px 32px rgba(0,0,0,0.22)', border: '1px solid #e2e8f0', zIndex: 20, minWidth: 240, maxHeight: 320, overflowY: 'auto' }}>
        <PickRow on={!selected.length} color={color} strong onClick={onClear}>All {noun}</PickRow>
        {options.map(o => <PickRow key={String(o.id)} on={selected.includes(o.id)} color={color} onClick={() => onToggle(o.id)}>{o.name}</PickRow>)}
      </div>
    )}
  </div>
);
