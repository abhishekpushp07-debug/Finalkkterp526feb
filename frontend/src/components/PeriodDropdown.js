/**
 * PeriodDropdown — A single dropdown for all date/period filtering.
 * Options: Quick presets + Month picker + Year picker + Custom date range.
 * Used across all Detailed Reports (and reusable everywhere).
 */
import React, { useState, useRef, useEffect } from 'react';
import { CalendarDays, ChevronDown, ChevronLeft, ChevronRight, X } from 'lucide-react';

// ── Date helpers ─────────────────────────────────────────────────────────────
const pad = n => String(n).padStart(2, '0');
const todayStr = () => {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
};
const fmtDate = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;

const MONTHS_SHORT = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const MONTHS_FULL  = ['January','February','March','April','May','June','July','August','September','October','November','December'];

// ── Preset definitions ───────────────────────────────────────────────────────
const PRESETS = [
  {
    key: 'this_fy',
    label: 'This FY',
    group: 'Quick',
    getRange: () => {
      const n = new Date();
      const fyStart = new Date(n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear()-1, 3, 1);
      return { from: fmtDate(fyStart), to: todayStr() };
    },
    display: () => {
      const n = new Date();
      const yr = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear()-1;
      return `This FY (Apr ${yr} – Today)`;
    },
  },
  {
    key: 'this_cy',
    label: 'This Year (CY)',
    group: 'Quick',
    getRange: () => ({ from: `${new Date().getFullYear()}-01-01`, to: todayStr() }),
    display: () => `This Year (Jan ${new Date().getFullYear()} – Today)`,
  },
  {
    key: 'last_1m',
    label: 'Last 1 Month',
    group: 'Quick',
    getRange: () => { const d = new Date(); d.setMonth(d.getMonth()-1); return { from: fmtDate(d), to: todayStr() }; },
    display: () => 'Last 1 Month',
  },
  {
    key: 'last_3m',
    label: 'Last 3 Months',
    group: 'Quick',
    getRange: () => { const d = new Date(); d.setMonth(d.getMonth()-3); return { from: fmtDate(d), to: todayStr() }; },
    display: () => 'Last 3 Months',
  },
  {
    key: 'last_6m',
    label: 'Last 6 Months',
    group: 'Quick',
    getRange: () => { const d = new Date(); d.setMonth(d.getMonth()-6); return { from: fmtDate(d), to: todayStr() }; },
    display: () => 'Last 6 Months',
  },
  {
    key: 'last_1y',
    label: 'Last 1 Year',
    group: 'Quick',
    getRange: () => { const d = new Date(); d.setFullYear(d.getFullYear()-1); return { from: fmtDate(d), to: todayStr() }; },
    display: () => 'Last 1 Year',
  },
  {
    key: 'last_2y',
    label: 'Last 2 Years',
    group: 'Quick',
    getRange: () => { const d = new Date(); d.setFullYear(d.getFullYear()-2); return { from: fmtDate(d), to: todayStr() }; },
    display: () => 'Last 2 Years',
  },
  {
    key: 'last_3y',
    label: 'Last 3 Years',
    group: 'Quick',
    getRange: () => { const d = new Date(); d.setFullYear(d.getFullYear()-3); return { from: fmtDate(d), to: todayStr() }; },
    display: () => 'Last 3 Years',
  },
  {
    key: 'all',
    label: 'All Time',
    group: 'Quick',
    getRange: () => ({ from: '', to: '' }),
    display: () => 'All Time',
  },
  { key: 'pick_month', label: 'Pick a Month',  group: 'Advanced', getRange: null, display: () => 'Pick Month' },
  { key: 'pick_year',  label: 'Pick a Year',   group: 'Advanced', getRange: null, display: () => 'Pick Year'  },
  { key: 'custom',     label: 'Custom Range',  group: 'Advanced', getRange: null, display: () => 'Custom'     },
];

const QUICK = PRESETS.filter(p => p.group === 'Quick');
const ADVANCED = PRESETS.filter(p => p.group === 'Advanced');

// ── MonthGrid ────────────────────────────────────────────────────────────────
const MonthGrid = ({ onSelect }) => {
  const [year, setYear] = useState(new Date().getFullYear());
  return (
    <div style={{ padding: '12px 14px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
        <button onClick={() => setYear(y => y-1)} style={{ padding: '4px 10px', borderRadius: 6, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', fontSize: 12 }}>
          <ChevronLeft style={{ width: 12, height: 12 }} />
        </button>
        <span style={{ fontSize: 13, fontWeight: 800, color: '#0f172a' }}>{year}</span>
        <button onClick={() => setYear(y => y+1)} style={{ padding: '4px 10px', borderRadius: 6, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', fontSize: 12 }}>
          <ChevronRight style={{ width: 12, height: 12 }} />
        </button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 6 }}>
        {MONTHS_SHORT.map((m, i) => {
          const from = `${year}-${pad(i+1)}-01`;
          const lastDay = new Date(year, i+1, 0).getDate();
          const to = `${year}-${pad(i+1)}-${pad(lastDay)}`;
          return (
            <button key={m} onClick={() => onSelect({ from, to, label: `${m} ${year}` })}
              style={{ padding: '7px 0', fontSize: 12, fontWeight: 700, borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', color: '#334155',
                transition: 'all 0.12s' }}
              onMouseEnter={e => { e.currentTarget.style.background='#0d9488'; e.currentTarget.style.color='#fff'; e.currentTarget.style.borderColor='#0d9488'; }}
              onMouseLeave={e => { e.currentTarget.style.background='#f8fafc'; e.currentTarget.style.color='#334155'; e.currentTarget.style.borderColor='#e2e8f0'; }}>
              {m}
            </button>
          );
        })}
      </div>
    </div>
  );
};

// ── YearGrid ─────────────────────────────────────────────────────────────────
const YearGrid = ({ onSelect }) => {
  const currentYear = new Date().getFullYear();
  const [page, setPage] = useState(0); // each page = 12 years
  const startYear = currentYear - page * 12;
  const years = Array.from({ length: 12 }, (_, i) => startYear - i);
  return (
    <div style={{ padding: '12px 14px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
        <button onClick={() => setPage(p => p+1)} style={{ padding: '4px 10px', borderRadius: 6, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', fontSize: 12 }}>
          <ChevronLeft style={{ width: 12, height: 12 }} />
        </button>
        <span style={{ fontSize: 12, color: '#64748b' }}>{startYear-11} – {startYear}</span>
        <button onClick={() => setPage(p => Math.max(0, p-1))} style={{ padding: '4px 10px', borderRadius: 6, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', fontSize: 12 }}>
          <ChevronRight style={{ width: 12, height: 12 }} />
        </button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 6 }}>
        {years.map(yr => (
          <button key={yr} onClick={() => onSelect({ from: `${yr}-01-01`, to: `${yr}-12-31`, label: String(yr) })}
            style={{ padding: '7px 0', fontSize: 12, fontWeight: 700, borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', cursor: 'pointer', color: '#334155',
              transition: 'all 0.12s' }}
            onMouseEnter={e => { e.currentTarget.style.background='#0d9488'; e.currentTarget.style.color='#fff'; e.currentTarget.style.borderColor='#0d9488'; }}
            onMouseLeave={e => { e.currentTarget.style.background='#f8fafc'; e.currentTarget.style.color='#334155'; e.currentTarget.style.borderColor='#e2e8f0'; }}>
            {yr}
          </button>
        ))}
      </div>
    </div>
  );
};

// ── CustomRange ───────────────────────────────────────────────────────────────
const CustomRange = ({ onSelect }) => {
  const [from, setFrom] = useState('');
  const [to,   setTo]   = useState('');
  return (
    <div style={{ padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
        <div>
          <label style={{ fontSize: 9, color: '#94a3b8', display: 'block', marginBottom: 4, fontWeight: 700 }}>FROM</label>
          <input type="date" data-testid="period-custom-from" value={from} onChange={e => setFrom(e.target.value)}
            style={{ width: '100%', height: 34, padding: '0 8px', fontSize: 11, border: '1.5px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
        </div>
        <div>
          <label style={{ fontSize: 9, color: '#94a3b8', display: 'block', marginBottom: 4, fontWeight: 700 }}>TO</label>
          <input type="date" data-testid="period-custom-to" value={to} onChange={e => setTo(e.target.value)}
            style={{ width: '100%', height: 34, padding: '0 8px', fontSize: 11, border: '1.5px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
        </div>
      </div>
      <button data-testid="period-custom-apply" onClick={() => { if (from || to) onSelect({ from, to, label: `${from||'Start'} → ${to||'Today'}` }); }}
        style={{ height: 34, borderRadius: 8, fontSize: 12, fontWeight: 700, color: '#fff', background: 'linear-gradient(135deg,#0d9488,#0891b2)', border: 'none', cursor: 'pointer' }}>
        Apply Range
      </button>
    </div>
  );
};

// ── MAIN PeriodDropdown ───────────────────────────────────────────────────────
/**
 * Props:
 *   value: { from, to, label, key } — current selection
 *   onChange: ({ from, to, label, key }) => void
 *   accent: CSS color string (default '#0d9488')
 *   shadow: RGB string (default '13,148,136')
 *   placeholder: string
 */
const PeriodDropdown = ({
  value,
  onChange,
  accent = '#0d9488',
  shadow = '13,148,136',
  placeholder = 'Select Period',
}) => {
  const [open, setOpen]       = useState(false);
  const [subMode, setSubMode] = useState(null); // 'pick_month' | 'pick_year' | 'custom'
  const ref = useRef(null);

  useEffect(() => {
    const h = e => { if (ref.current && !ref.current.contains(e.target)) { setOpen(false); setSubMode(null); } };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, []);

  const selectPreset = (preset) => {
    if (preset.getRange) {
      const r = preset.getRange();
      onChange({ ...r, label: preset.display(), key: preset.key });
      setOpen(false);
      setSubMode(null);
    } else {
      setSubMode(preset.key);
    }
  };

  const selectCustom = (r) => {
    onChange({ ...r, key: subMode });
    setOpen(false);
    setSubMode(null);
  };

  const clear = (e) => {
    e.stopPropagation();
    onChange({ from: '', to: '', label: '', key: 'all' });
  };

  const displayLabel = value?.label || placeholder;
  const hasValue = value?.key && value.key !== 'all';

  return (
    <div ref={ref} style={{ position: 'relative', userSelect: 'none' }}>
      {/* Trigger button */}
      <button type="button" onClick={() => { setOpen(!open); setSubMode(null); }}
        style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8,
          width: '100%', minWidth: 200, height: 38, padding: '0 12px',
          fontSize: 12, fontWeight: 700, color: hasValue ? accent : '#64748b',
          background: hasValue ? `rgba(${shadow},0.06)` : '#f8fafc',
          border: `1.5px solid ${hasValue ? `rgba(${shadow},0.3)` : '#e2e8f0'}`,
          borderRadius: 10, cursor: 'pointer', outline: 'none',
          boxShadow: open ? `0 0 0 3px rgba(${shadow},0.12)` : 'none',
          transition: 'all 0.15s',
        }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 7, overflow: 'hidden' }}>
          <CalendarDays style={{ width: 14, height: 14, color: hasValue ? accent : '#94a3b8', flexShrink: 0 }} />
          <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{displayLabel}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexShrink: 0 }}>
          {hasValue && (
            <span onClick={clear} style={{ display: 'flex', padding: 2, borderRadius: 4, cursor: 'pointer' }}>
              <X style={{ width: 12, height: 12, color: '#94a3b8' }} />
            </span>
          )}
          <ChevronDown style={{ width: 13, height: 13, color: '#94a3b8', transform: open ? 'rotate(180deg)' : 'none', transition: 'transform 0.15s' }} />
        </div>
      </button>

      {/* Dropdown */}
      {open && (
        <div style={{
          position: 'absolute', top: 'calc(100% + 6px)', left: 0, zIndex: 9999,
          minWidth: 260, background: '#fff', borderRadius: 14,
          border: '1px solid #e2e8f0',
          boxShadow: '0 4px 6px rgba(0,0,0,0.05), 0 16px 36px rgba(0,0,0,0.12)',
          overflow: 'hidden',
        }}>
          {/* Sub-mode: month picker / year picker / custom */}
          {subMode ? (
            <div>
              <button onClick={() => setSubMode(null)}
                style={{ display: 'flex', alignItems: 'center', gap: 6, width: '100%', padding: '10px 14px', fontSize: 11, fontWeight: 700, color: accent, background: `rgba(${shadow},0.05)`, border: 'none', cursor: 'pointer', borderBottom: '1px solid #f1f5f9' }}>
                <ChevronLeft style={{ width: 12, height: 12 }} /> Back
              </button>
              {subMode === 'pick_month' && <MonthGrid onSelect={selectCustom} />}
              {subMode === 'pick_year'  && <YearGrid  onSelect={selectCustom} />}
              {subMode === 'custom'     && <CustomRange onSelect={selectCustom} />}
            </div>
          ) : (
            <div>
              {/* Quick presets */}
              <div style={{ padding: '8px 0', borderBottom: '1px solid #f1f5f9' }}>
                <p style={{ fontSize: 9, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '0 14px 4px' }}>Quick Presets</p>
                {QUICK.map(p => (
                  <button key={p.key} data-testid={`period-preset-${p.key}`} onClick={() => selectPreset(p)}
                    style={{
                      display: 'block', width: '100%', textAlign: 'left', padding: '8px 14px',
                      fontSize: 12, fontWeight: value?.key === p.key ? 800 : 600,
                      color: value?.key === p.key ? accent : '#334155',
                      background: value?.key === p.key ? `rgba(${shadow},0.06)` : 'transparent',
                      border: 'none', cursor: 'pointer', transition: 'background 0.1s',
                    }}
                    onMouseEnter={e => { if (value?.key !== p.key) e.currentTarget.style.background = `rgba(${shadow},0.04)`; }}
                    onMouseLeave={e => { if (value?.key !== p.key) e.currentTarget.style.background = 'transparent'; }}>
                    {p.label}
                    {value?.key === p.key && <span style={{ fontSize: 9, marginLeft: 6, padding: '1px 6px', borderRadius: 10, background: accent, color: '#fff' }}>✓</span>}
                  </button>
                ))}
              </div>

              {/* Advanced options */}
              <div style={{ padding: '8px 0' }}>
                <p style={{ fontSize: 9, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '0 14px 4px' }}>Advanced</p>
                {ADVANCED.map(p => (
                  <button key={p.key} data-testid={`period-preset-${p.key}`} onClick={() => selectPreset(p)}
                    style={{
                      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                      width: '100%', textAlign: 'left', padding: '8px 14px',
                      fontSize: 12, fontWeight: 600, color: '#334155',
                      background: 'transparent', border: 'none', cursor: 'pointer',
                    }}
                    onMouseEnter={e => e.currentTarget.style.background = `rgba(${shadow},0.04)`}
                    onMouseLeave={e => e.currentTarget.style.background = 'transparent'}>
                    <span>{p.label}</span>
                    <ChevronRight style={{ width: 12, height: 12, color: '#94a3b8' }} />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default PeriodDropdown;
export { PRESETS };
