import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Wallet, Plus, RefreshCw, ChevronLeft, ChevronRight,
  Edit3, Check, X, RotateCcw, AlertCircle, TrendingUp, TrendingDown,
  Loader2, IndianRupee, CalendarDays, Info
} from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';
import './BudgetResponsive.css';
import { useAuth } from '../context/AuthContext';
import { ProvideBudgetDialog } from '../components/budget/ProvideBudgetDialog';
import { SpecialExpensePanel } from '../components/budget/SpecialExpensePanel';
import { BudgetRangePanel } from '../components/budget/BudgetRangePanel';
import { BudgetTabs } from '../components/budget/BudgetTabs';
import { BudgetAsOfBar, monthColumns } from '../components/budget/BudgetAsOfBar';
import { FullscreenToggle } from '../components/ui/fullscreen-toggle';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

const fmt = v => {
  if (v === null || v === undefined) return '—';
  const abs = Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return v < 0 ? `-₹${abs}` : `₹${abs}`;
};

// ── Month navigation helper ───────────────────────────────────────────────
const monthLabel = (m) => {
  const d = new Date(m + 'T00:00:00');
  return d.toLocaleDateString('en-IN', { month: 'short', year: 'numeric' });
};
const addMonth = (m, delta) => {
  const d = new Date(m + 'T00:00:00');
  d.setMonth(d.getMonth() + delta);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-01`;
};
const currentMonth = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-01`;
};

// ── Inline Editable Cell ──────────────────────────────────────────────────
const EditableCell = ({ value, autoValue, hasOverride, hasAutoSupport, special = false, onSave, onReset, accent, testId, readOnly = false }) => {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const inputRef = useRef(null);

  const start = () => {
    setDraft(value !== null && value !== undefined ? String(value) : '');
    setEditing(true);
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  const commit = async () => {
    const num = parseFloat(draft);
    if (isNaN(num) || num < 0) { toast.error('Enter a valid number ≥ 0'); return; }
    setEditing(false);
    await onSave(num);
  };

  const cancel = () => { setEditing(false); };

  const displayValue = value !== null && value !== undefined ? value : 0;
  const isAuto = hasAutoSupport && !hasOverride;
  const isManual = hasOverride;
  const isAutoNA = !hasAutoSupport && !special;
  const isSpecial = special && !hasOverride;

  return (
    <div style={{ minWidth: 110 }}>
      {editing ? (
        <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          <input
            ref={inputRef} data-testid={`${testId}-input`} data-access-permission="operations.budget.edit"
            type="number"
            min="0"
            value={draft}
            onChange={e => setDraft(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') commit(); if (e.key === 'Escape') cancel(); }}
            style={{ width: 90, height: 28, padding: '0 6px', fontSize: 11, border: `1.5px solid ${accent}`, borderRadius: 6, outline: 'none' }}
          />
          <button className="tap-32 justify-center" onClick={commit} data-testid={`${testId}-save`} data-access-permission="operations.budget.edit" aria-label="Save override" style={{ padding: 4, background: accent, border: 'none', borderRadius: 4, cursor: 'pointer' }}>
            <Check style={{ width: 10, height: 10, color: '#fff' }} />
          </button>
          <button className="tap-32 justify-center" onClick={cancel} style={{ padding: 4, background: '#f1f5f9', border: 'none', borderRadius: 4, cursor: 'pointer' }}>
            <X style={{ width: 10, height: 10, color: '#64748b' }} />
          </button>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: '#0f172a' }} data-testid={`${testId}-value`}>{fmt(displayValue)}</span>
            {!readOnly && <button className="tap-32 justify-center" onClick={start} data-testid={`${testId}-edit`} data-access-permission="operations.budget.edit" aria-label="Edit override" style={{ padding: 2, background: 'rgba(0,0,0,0.04)', border: 'none', borderRadius: 4, cursor: 'pointer', opacity: 0.6 }}>
              <Edit3 style={{ width: 10, height: 10, color: '#64748b' }} />
            </button>}
            {!readOnly && isManual && onReset && (
              <button className="tap-32 justify-center" onClick={onReset} title="Reset to auto" style={{ padding: 2, background: 'rgba(0,0,0,0.04)', border: 'none', borderRadius: 4, cursor: 'pointer', opacity: 0.6 }}>
                <RotateCcw style={{ width: 10, height: 10, color: '#d97706' }} />
              </button>
            )}
          </div>
          <div style={{ display: 'flex', gap: 3, alignItems: 'center' }}>
            {isAuto && (
              <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(13,148,136,0.1)', color: '#0d9488' }}>AUTO</span>
            )}
            {isManual && (
              <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(217,119,6,0.12)', color: '#d97706' }}>MANUAL</span>
            )}
            {isSpecial && (
              <span title="Special Expense entries se" style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(217,119,6,0.15)', color: '#b45309' }}>SPECIAL</span>
            )}
            {isAutoNA && (
              <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(148,163,184,0.15)', color: '#94a3b8' }}>ENTER</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// ── Budget Cell (simple editable) ────────────────────────────────────────
const BudgetCell = ({ value, onSave, accent, testId, readOnly = false }) => {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const inputRef = useRef(null);

  const start = () => {
    setDraft(String(value || 0));
    setEditing(true);
    setTimeout(() => inputRef.current?.focus(), 50);
  };
  const commit = async () => {
    const num = parseFloat(draft);
    if (isNaN(num) || num < 0) { toast.error('Enter valid budget ≥ 0'); return; }
    setEditing(false);
    await onSave(num);
  };

  if (readOnly) return <span style={{ fontSize: 12, fontWeight: 800, color: '#0f172a' }} data-testid={`${testId}-value`}>{fmt(value)}</span>;
  return editing ? (
    <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
      <input ref={inputRef} type="number" min="0" value={draft} data-testid={`${testId}-input`} data-access-permission="operations.budget.edit"
        onChange={e => setDraft(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter') commit(); if (e.key === 'Escape') setEditing(false); }}
        style={{ width: 100, height: 28, padding: '0 6px', fontSize: 11, border: `1.5px solid ${accent}`, borderRadius: 6, outline: 'none' }}
      />
      <button className="tap-32 justify-center" onClick={commit} data-testid={`${testId}-save`} data-access-permission="operations.budget.edit" aria-label="Save budget" style={{ padding: 4, background: accent, border: 'none', borderRadius: 4, cursor: 'pointer' }}>
        <Check style={{ width: 10, height: 10, color: '#fff' }} />
      </button>
      <button className="tap-32 justify-center" onClick={() => setEditing(false)} style={{ padding: 4, background: '#f1f5f9', border: 'none', borderRadius: 4, cursor: 'pointer' }}>
        <X style={{ width: 10, height: 10, color: '#64748b' }} />
      </button>
    </div>
  ) : (
    <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
      <span style={{ fontSize: 12, fontWeight: 800, color: '#0f172a' }}>{fmt(value)}</span>
      <button className="tap-32 justify-center" onClick={start} data-testid={`${testId}-edit`} data-access-permission="operations.budget.edit" aria-label="Edit budget" style={{ padding: 2, background: 'rgba(0,0,0,0.04)', border: 'none', borderRadius: 4, cursor: 'pointer', opacity: 0.6 }}>
        <Edit3 style={{ width: 10, height: 10, color: '#64748b' }} />
      </button>
    </div>
  );
};

// ── Add Category Modal ────────────────────────────────────────────────────
const AddCategoryModal = ({ onClose, onAdded }) => {
  const [name, setName] = useState('');
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    if (!name.trim()) { toast.error('Category name required'); return; }
    setLoading(true);
    try {
      const r = await api.post('/api/budget/categories', { name: name.trim(), note: note.trim() || null });
      toast.success(`Category "${name}" added`);
      onAdded(r.data);
      onClose();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to add category');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 9999, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
      data-testid="budget-add-category-overlay">
      <div data-fs-panel="" onClick={e => e.stopPropagation()}
        style={{ width: '90%', maxWidth: 400, background: '#fff', borderRadius: 20, overflow: 'hidden', boxShadow: '0 -8px 48px rgba(0,0,0,0.2)' }}>
        <div style={{ background: 'linear-gradient(135deg,#0d9488,#0891b2)', padding: '18px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Plus style={{ width: 18, height: 18, color: '#fff' }} />
            <p style={{ fontSize: 15, fontWeight: 900, color: '#fff', margin: 0 }}>Add Custom Category</p>
          </div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="light" testId="budget-popup-fullscreen-1" /><button onClick={onClose} style={{ padding: 6, borderRadius: 8, background: 'rgba(255,255,255,0.15)', border: 'none', cursor: 'pointer' }}>
            <X style={{ width: 14, height: 14, color: '#fff' }} />
          </button></div>
        </div>
        <div style={{ padding: '20px' }}>
          <div style={{ marginBottom: 14 }}>
            <label style={{ fontSize: 10, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: 6 }}>
              Category Name *
            </label>
            <input value={name} onChange={e => setName(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && submit()}
              placeholder="e.g. Marketing, Transport, Equipment"
              style={{ width: '100%', height: 40, padding: '0 12px', fontSize: 13, border: '1.5px solid #e2e8f0', borderRadius: 10, outline: 'none', boxSizing: 'border-box' }}
              onFocus={e => e.target.style.borderColor = '#0d9488'}
              onBlur={e => e.target.style.borderColor = '#e2e8f0'}
            />
          </div>
          <div style={{ marginBottom: 20 }}>
            <label style={{ fontSize: 10, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', display: 'block', marginBottom: 6 }}>
              Note (optional)
            </label>
            <input value={note} onChange={e => setNote(e.target.value)}
              placeholder="Optional description"
              style={{ width: '100%', height: 36, padding: '0 12px', fontSize: 12, border: '1.5px solid #e2e8f0', borderRadius: 10, outline: 'none', boxSizing: 'border-box' }}
              onFocus={e => e.target.style.borderColor = '#0d9488'}
              onBlur={e => e.target.style.borderColor = '#e2e8f0'}
            />
          </div>
          <div style={{ display: 'flex', gap: 10 }}>
            <button onClick={onClose}
              style={{ flex: 1, height: 38, borderRadius: 10, fontSize: 12, fontWeight: 700, color: '#64748b', background: '#f1f5f9', border: 'none', cursor: 'pointer' }}>
              Cancel
            </button>
            <button onClick={submit} disabled={loading}
              style={{ flex: 1, height: 38, borderRadius: 10, fontSize: 12, fontWeight: 700, color: '#fff', background: 'linear-gradient(135deg,#0d9488,#0891b2)', border: 'none', cursor: 'pointer', opacity: loading ? 0.7 : 1 }}>
              {loading ? 'Adding…' : 'Add Category'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};


// ── MAIN PAGE ─────────────────────────────────────────────────────────────
const BudgetPage = () => {
  const { user } = useAuth();
  const companyWide = user?.is_owner || user?.is_admin || !user?.assigned_site_ids?.length;
  const [month, setMonthRaw] = useState(currentMonth());
  const [asOf, setAsOf] = useState('');  // '' = live view of today; a past day = read-only view of that day
  const setMonth = useCallback(m => { setAsOf(''); setMonthRaw(m); }, []);
  const pickDay = useCallback(d => { setAsOf(d); if (d) setMonthRaw(`${d.slice(0, 8)}01`); }, []);
  const latestLoad = useRef(0);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [recalcLoading, setRecalcLoading] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [siteFilter, setSiteFilter] = useState('');  // client-side filter by site
  const [view, setView] = useState('month');
  const [showProvide, setShowProvide] = useState(false);

  const loadBudget = useCallback(async () => {
    const ticket = ++latestLoad.current;
    setLoading(true);
    try {
      const r = await api.get('/api/budget/monthly', { params: { month, ...(asOf ? { as_of: asOf } : {}) } });
      if (ticket === latestLoad.current) setData(r.data);
    } catch (e) {
      if (ticket === latestLoad.current) toast.error(e.response?.data?.detail || 'Failed to load budget');
    } finally {
      if (ticket === latestLoad.current) setLoading(false);
    }
  }, [month, asOf]);

  useEffect(() => { if (view === 'month') loadBudget(); }, [view, loadBudget]);  // coming back from Special Expense re-reads the month

  const handleRecalculate = async () => {
    setRecalcLoading(true);
    try {
      const r = await api.post('/api/budget/recalculate', null, { params: { month } });
      toast.success(`Recalculated — ${r.data.updated_rows} rows updated`);
      await loadBudget();
    } catch { toast.error('Recalculate failed'); }
    finally { setRecalcLoading(false); }
  };

  const updateRow = async (id, payload) => {
    try {
      await api.patch(`/api/budget/monthly/${id}`, payload);
      await loadBudget();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Update failed');
    }
  };

  const totals = data?.totals || {};
  const rows = data?.rows || [];
  const readOnly = !!data?.read_only;
  const cols = monthColumns(readOnly);
  const today = data?.actuals_through || 'No elapsed dates in selected month';
  // Client-side site filter (budget rows are per-site)
  const filteredRows = siteFilter ? rows.filter(r => r.category_name?.toLowerCase().includes(siteFilter.toLowerCase()) || r.site_id === siteFilter) : rows;

  const totalLeft = totals.total_budget_left || 0;
  const leftColor = totalLeft >= 0 ? '#059669' : '#dc2626';
  const leftBg = totalLeft >= 0 ? 'linear-gradient(145deg,#f0fdf4,#dcfce7)' : 'linear-gradient(145deg,#fff1f2,#ffe4e6)';
  const leftShadow = totalLeft >= 0 ? '5,150,105' : '225,29,72';

  return (
    <div className="min-h-screen w-full min-w-0" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="budget-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-5">

        {/* ── HEADER ── */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#0d9488,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(13,148,136,0.35)' }}>
                <IndianRupee style={{ width: 20, height: 20, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }}>Budget Planner</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>Monthly budget · Auto-fetch expenditure · Editable override</p>
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
              {/* Month Navigation */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 2, background: 'rgba(13,148,136,0.06)', borderRadius: 10, padding: '4px 6px', border: '1px solid rgba(13,148,136,0.15)' }}>
                <button className="tap-32 justify-center" onClick={() => setMonth(m => addMonth(m, -1))}
                  style={{ padding: '4px 8px', borderRadius: 7, border: 'none', background: 'none', cursor: 'pointer', color: '#0d9488', fontWeight: 700 }}>
                  <ChevronLeft style={{ width: 14, height: 14 }} />
                </button>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '0 6px' }}>
                  <CalendarDays style={{ width: 13, height: 13, color: '#0d9488' }} />
                  <span style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', minWidth: 80, textAlign: 'center' }}>{monthLabel(month)}</span>
                </div>
                <button className="tap-32 justify-center" onClick={() => setMonth(m => addMonth(m, 1))}
                  style={{ padding: '4px 8px', borderRadius: 7, border: 'none', background: 'none', cursor: 'pointer', color: '#0d9488', fontWeight: 700 }}>
                  <ChevronRight style={{ width: 14, height: 14 }} />
                </button>
              </div>

              <button onClick={() => setMonth(currentMonth())}
                style={{ fontSize: 10, fontWeight: 700, padding: '6px 12px', borderRadius: 8, cursor: 'pointer', background: month === currentMonth() ? 'rgba(13,148,136,0.1)' : '#f1f5f9', color: month === currentMonth() ? '#0d9488' : '#64748b', border: `1px solid ${month === currentMonth() ? 'rgba(13,148,136,0.2)' : '#e2e8f0'}` }}>
                Today
              </button>

              {!readOnly && <button onClick={handleRecalculate} disabled={recalcLoading}
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '6px 13px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 10, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.2)', opacity: recalcLoading ? 0.7 : 1 }}>
                <RefreshCw style={{ width: 12, height: 12, animation: recalcLoading ? 'spin 1s linear infinite' : 'none' }} />
                {recalcLoading ? 'Recalculating…' : 'Recalculate'}
              </button>}

              <button data-access-permission="operations.budget.edit" data-testid="budget-provide-btn" onClick={() => setShowProvide(true)}
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '6px 13px', fontSize: 11, fontWeight: 800, color: '#fff', borderRadius: 10, cursor: 'pointer', background: '#0f172a', border: 'none', boxShadow: '0 4px 12px rgba(15,23,42,0.25)' }}>
                <CalendarDays style={{ width: 12, height: 12 }} />
                Provide Budget
              </button>

              {companyWide && <button data-access-permission="operations.budget.create" data-testid="budget-add-category" onClick={() => setShowAddModal(true)}
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '6px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#0d9488,#0891b2)', border: 'none', boxShadow: '0 4px 12px rgba(13,148,136,0.3)' }}>
                <Plus style={{ width: 12, height: 12 }} />
                Add Category
              </button>}
            </div>
          </div>
        </FloatCard>

        <BudgetTabs view={view} onView={setView} />
        {view === 'range' && <BudgetRangePanel />}
        {view === 'special' && <SpecialExpensePanel companyWide={companyWide} />}
        {view === 'month' && <>
        <BudgetAsOfBar asOf={asOf} onAsOf={pickDay} data={data} />
        {/* Site filter (client-side — budget is site-specific) */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '10px 16px', display: 'flex', gap: 10, alignItems: 'center' }}>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, flexShrink: 0 }}>Filter Site:</label>
            <input
              value={siteFilter}
              onChange={e => setSiteFilter(e.target.value)}
              placeholder="Search by site name..."
              data-testid="budget-site-filter"
              style={{ flex: 1, maxWidth: 300, height: 32, paddingLeft: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }}
            />
            {siteFilter && (
              <button onClick={() => setSiteFilter('')} style={{ fontSize: 10, color: '#94a3b8', background: 'none', border: 'none', cursor: 'pointer' }}>
                Clear
              </button>
            )}
            <span style={{ fontSize: 10, color: '#94a3b8' }}>
              {filteredRows.length}/{rows.length} categories
            </span>
          </div>
        </FloatCard>

        {/* ── SUMMARY CARDS ── */}
        {data && (
          <>
            <SectionLabel text={`Month Summary · ${monthLabel(month)} · Auto-fetched till ${today}`} />
            <p className="text-sm text-amber-900 bg-amber-50 border-l-2 border-amber-500 p-3 break-words" role="note" data-testid="budget-reconciliation-note">{data.reconciliation_note}</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 12 }}>
              <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent="#0d9488" shadow="13,148,136">
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>Total Budget</p>
                  <p style={{ fontSize: 20, fontWeight: 900, color: '#0d9488', margin: 0, letterSpacing: '-0.02em' }}>{fmt(totals.total_budget)}</p>
                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0' }}>{rows.length} categories</p>
                </div>
              </FloatCard>

              <FloatCard bg="linear-gradient(145deg,#fff7ed,#fed7aa)" accent="#d97706" shadow="217,119,6">
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{cols.till}</p>
                  <p data-testid="budget-total-till-tile" style={{ fontSize: 20, fontWeight: 900, color: '#d97706', margin: 0, letterSpacing: '-0.02em' }}>{fmt(totals.total_spent_till_yesterday)}</p>
                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0' }}>{readOnly ? 'Mahine ki shuruaat → us din se pehle' : 'Month start → yesterday'}</p>
                </div>
              </FloatCard>

              <FloatCard bg="linear-gradient(145deg,#eef2ff,#e0e7ff)" accent="#4f46e5" shadow="79,70,229">
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{cols.today}</p>
                  <p data-testid="budget-total-today-tile" style={{ fontSize: 20, fontWeight: 900, color: '#4f46e5', margin: 0, letterSpacing: '-0.02em' }}>{fmt(totals.total_spent_today)}</p>
                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0' }}>{readOnly ? 'Sirf us din' : 'Today only'}</p>
                </div>
              </FloatCard>

              <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>Planning Row Total</p>
                  <p data-testid="budget-planning-row-total" style={{ fontSize: 20, fontWeight: 900, color: '#7c3aed', margin: 0, letterSpacing: '-0.02em' }}>{fmt(totals.total_spent)}</p>
                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0' }}>{cols.till} + {cols.today.toLowerCase()}</p>
                </div>
              </FloatCard>

              <FloatCard bg="linear-gradient(145deg,#fffbeb,#fef3c7)" accent="#b45309" shadow="180,83,9">
                <div style={{ padding: '14px 16px' }} data-testid="budget-special-tile">
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{readOnly ? cols.special : 'Special Expense'}</p>
                  <p style={{ fontSize: 20, fontWeight: 900, color: '#b45309', margin: 0, letterSpacing: '-0.02em' }}>{fmt(totals.total_special_expense || 0)}</p>
                  <p style={{ fontSize: 9, color: '#94a3b8', margin: '3px 0 0' }}>Alag column · haath se dala</p>
                </div>
              </FloatCard>

              <FloatCard bg={leftBg} accent={leftColor} shadow={leftShadow}>
                <div style={{ padding: '14px 16px' }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 4px', fontWeight: 700 }}>{cols.left}</p>
                  <p data-testid="budget-total-left-tile" style={{ fontSize: 20, fontWeight: 900, color: leftColor, margin: 0, letterSpacing: '-0.02em' }}>{fmt(totalLeft)}</p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginTop: 3 }}>
                    {totalLeft >= 0
                      ? <TrendingUp style={{ width: 11, height: 11, color: leftColor }} />
                      : <TrendingDown style={{ width: 11, height: 11, color: leftColor }} />}
                    <span style={{ fontSize: 9, color: leftColor, fontWeight: 700 }}>
                      {totalLeft >= 0 ? 'Within budget' : 'Over budget'}
                    </span>
                  </div>
                </div>
              </FloatCard>
            </div>
          </>
        )}

        {/* ── MAIN TABLE ── */}
        <SectionLabel text={`Budget Details · ${monthLabel(month)} · ${readOnly ? 'Sirf padhne ke liye' : 'Click any value to edit'}`} />

        {loading ? (
          <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}>
            <Loader2 style={{ width: 32, height: 32, color: '#0d9488', animation: 'spin 1s linear infinite' }} />
          </div>
        ) : rows.length === 0 ? (
          <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#94a3b8" shadow="148,163,184">
            <div style={{ padding: '40px 20px', textAlign: 'center' }}>
              <IndianRupee style={{ width: 40, height: 40, color: '#cbd5e1', margin: '0 auto 12px' }} />
              <p style={{ fontSize: 15, fontWeight: 800, color: '#475569', margin: '0 0 6px' }}>No active budgets for {monthLabel(month)}</p>
              <p style={{ fontSize: 12, color: '#94a3b8', margin: '0 0 16px' }}>No budget categories match this scope.</p>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, justifyContent: 'center', padding: '10px 16px', background: 'rgba(13,148,136,0.06)', borderRadius: 12, border: '1px solid rgba(13,148,136,0.15)', display: 'inline-flex' }}>
                <Info style={{ width: 14, height: 14, color: '#0d9488' }} />
                <span style={{ fontSize: 11, color: '#0d9488', fontWeight: 600 }}>Assigned-site categories only</span>
              </div>
            </div>
          </FloatCard>
        ) : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
            <div style={{ overflowX: 'auto' }}>
              <table className="budget-ledger-table" data-testid="budget-ledger-table" style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                <thead>
                  <tr style={{ background: 'linear-gradient(90deg,rgba(13,148,136,0.08),rgba(13,148,136,0.04))' }}>
                    {['#', 'Category', 'Budget', cols.till, cols.today, cols.special, cols.left, 'Status', 'Remarks'].map((h, i) => (
                      <th key={i} style={{
                        padding: '10px 12px', fontSize: 9, fontWeight: 800,
                        color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.12em',
                        textAlign: i >= 2 ? 'right' : 'left',
                        borderBottom: '2px solid rgba(13,148,136,0.12)',
                        whiteSpace: 'nowrap',
                        position: 'sticky', top: 0, background: 'rgba(240,253,250,0.98)',
                      }}>
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredRows.map((row, ri) => {
                    const isNeg = row.status < 0;
                    const pal = PALETTE[ri % PALETTE.length];
                    const rowBg = ri % 2 === 0 ? '#fff' : 'rgba(13,148,136,0.02)';

                    return (
                      <tr key={row.monthly_budget_id} data-testid={`budget-row-${row.monthly_budget_id}`}
                        style={{ background: rowBg, borderBottom: '1px solid rgba(13,148,136,0.06)', transition: 'background 0.15s' }}
                        onMouseEnter={e => e.currentTarget.style.background = 'rgba(13,148,136,0.04)'}
                        onMouseLeave={e => e.currentTarget.style.background = rowBg}
                      >
                        {/* Serial */}
                        <td style={{ padding: '10px 12px', color: '#94a3b8', fontWeight: 600, fontSize: 11 }}>{row.serial}</td>

                        {/* Category Name */}
                        <td style={{ padding: '10px 12px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                            <div style={{ width: 6, height: 6, borderRadius: '50%', background: pal.accent, flexShrink: 0 }} />
                            <div>
                              <p style={{ fontSize: 12, fontWeight: 700, color: '#0f172a', margin: 0 }}>{row.category_name}</p>
                              <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4,
                                background: row.category_type === 'PREDEFINED' ? 'rgba(13,148,136,0.08)' : row.category_type === 'SITE' ? 'rgba(79,70,229,0.08)' : 'rgba(217,119,6,0.08)',
                                color: row.category_type === 'PREDEFINED' ? '#0d9488' : row.category_type === 'SITE' ? '#4f46e5' : '#d97706' }}>
                                {row.category_type}
                              </span>
                            </div>
                          </div>
                        </td>

                        {/* Budget — editable */}
                        <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                          <BudgetCell value={row.budget_amount} accent={pal.accent} testId={`budget-value-${row.monthly_budget_id}`} readOnly={readOnly}
                            onSave={async val => await updateRow(row.monthly_budget_id, { budget_amount: val })}
                          />
                        </td>

                        {/* Till Yesterday — auto + override */}
                        <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                          <EditableCell
                            value={row.exp_till_yesterday_final} testId={`budget-till-${row.monthly_budget_id}`} readOnly={readOnly}
                            autoValue={row.exp_till_yesterday_auto}
                            hasOverride={row.has_override_till_yesterday}
                            hasAutoSupport={row.has_auto_support}
                            accent={pal.accent}
                            onSave={async val => await updateRow(row.monthly_budget_id, { exp_till_yesterday_override: val })}
                            onReset={row.has_override_till_yesterday
                              ? async () => await updateRow(row.monthly_budget_id, { clear_till_yesterday_override: true })
                              : null}
                          />
                        </td>

                        {/* Today — auto + override */}
                        <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                          <EditableCell
                            value={row.exp_today_final} testId={`budget-today-${row.monthly_budget_id}`} readOnly={readOnly}
                            autoValue={row.exp_today_auto}
                            hasOverride={row.has_override_today}
                            hasAutoSupport={row.has_auto_support}
                            accent={pal.accent}
                            onSave={async val => await updateRow(row.monthly_budget_id, { exp_today_override: val })}
                            onReset={row.has_override_today
                              ? async () => await updateRow(row.monthly_budget_id, { clear_today_override: true })
                              : null}
                          />
                        </td>

                        {/* Special Expense: its own column, typed on the Special Expense tab */}
                        <td style={{ padding: '10px 12px', textAlign: 'right', background: row.manual_head ? 'rgba(254,243,199,0.45)' : 'transparent' }} data-testid={`budget-special-${row.monthly_budget_id}`}>
                          <span style={{ fontSize: 12, fontWeight: 800, color: (row.manual_head || row.special_expense) ? '#b45309' : '#cbd5e1' }}>{(row.manual_head || row.special_expense) ? fmt(row.special_expense) : '—'}</span>
                        </td>

                        {/* Budget Left */}
                        <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                          <span data-testid={`budget-left-${row.monthly_budget_id}`} style={{ fontSize: 13, fontWeight: 900, color: isNeg ? '#dc2626' : '#059669', letterSpacing: '-0.01em' }}>
                            {fmt(row.budget_left)}
                          </span>
                        </td>

                        {/* Status */}
                        <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                          <span style={{ fontSize: 12, fontWeight: 800, color: isNeg ? '#dc2626' : '#059669' }}>
                            {fmt(row.status)}
                          </span>
                        </td>

                        {/* Remarks */}
                        <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                          <span style={{
                            fontSize: 9, fontWeight: 900, padding: '3px 10px', borderRadius: 20, letterSpacing: '0.08em',
                            background: isNeg ? 'rgba(220,38,38,0.1)' : 'rgba(5,150,105,0.1)',
                            color: isNeg ? '#dc2626' : '#059669',
                            border: `1px solid ${isNeg ? 'rgba(220,38,38,0.2)' : 'rgba(5,150,105,0.2)'}`,
                          }}>
                            {isNeg ? '▼ NEGATIVE' : '▲ POSITIVE'}
                          </span>
                        </td>
                      </tr>
                    );
                  })}

                  {/* GRAND TOTAL ROW */}
                  {rows.length > 0 && (
                    <tr className="budget-total-row" data-testid="budget-total-row" style={{ background: 'linear-gradient(135deg,#1e1b4b,#312e81)', borderTop: '2px solid rgba(255,255,255,0.1)' }}>
                      <td style={{ padding: '10px 12px', color: 'rgba(255,255,255,0.5)', fontSize: 9, fontWeight: 900 }} colSpan={2}>GRAND TOTAL</td>
                      <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, color: '#fff', fontSize: 13 }}>{fmt(totals.total_budget)}</td>
                      <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, color: '#fde68a', fontSize: 12 }}>{fmt(totals.total_spent_till_yesterday)}</td>
                      <td style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, color: '#c4b5fd', fontSize: 12 }}>{fmt(totals.total_spent_today)}</td>
                      <td data-testid="budget-total-special" style={{ padding: '10px 12px', textAlign: 'right', fontFamily: 'monospace', fontWeight: 900, color: '#fcd34d', fontSize: 12 }}>{fmt(totals.total_special_expense || 0)}</td>
                      <td style={{ padding: '10px 12px', textAlign: 'right', fontWeight: 900, fontSize: 13 }}>
                        <span style={{ color: totalLeft >= 0 ? '#6ee7b7' : '#fca5a5' }}>{fmt(totalLeft)}</span>
                      </td>
                      <td style={{ padding: '10px 12px', textAlign: 'right', fontWeight: 900, fontSize: 13 }}>
                        <span style={{ color: totalLeft >= 0 ? '#6ee7b7' : '#fca5a5' }}>{fmt(totalLeft)}</span>
                      </td>
                      <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                        <span style={{ fontSize: 9, fontWeight: 900, padding: '3px 10px', borderRadius: 20,
                          background: totalLeft >= 0 ? 'rgba(52,211,153,0.2)' : 'rgba(248,113,113,0.2)',
                          color: totalLeft >= 0 ? '#6ee7b7' : '#fca5a5',
                          border: `1px solid ${totalLeft >= 0 ? 'rgba(52,211,153,0.3)' : 'rgba(248,113,113,0.3)'}`,
                        }}>
                          {totalLeft >= 0 ? '▲ POSITIVE' : '▼ NEGATIVE'}
                        </span>
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Footer hint */}
            <div style={{ padding: '10px 16px', borderTop: '1px solid rgba(13,148,136,0.08)', display: 'flex', gap: 16, flexWrap: 'wrap' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(13,148,136,0.1)', color: '#0d9488' }}>AUTO</span>
                <span style={{ fontSize: 9, color: '#94a3b8' }}>Auto-fetched from modules</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(217,119,6,0.12)', color: '#d97706' }}>MANUAL</span>
                <span style={{ fontSize: 9, color: '#94a3b8' }}>User override (click ↺ to reset)</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(148,163,184,0.15)', color: '#94a3b8' }}>ENTER</span>
                <span style={{ fontSize: 9, color: '#94a3b8' }}>Auto not available — enter manually</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                <span style={{ fontSize: 8, fontWeight: 700, padding: '1px 5px', borderRadius: 4, background: 'rgba(217,119,6,0.15)', color: '#b45309' }}>SPECIAL</span>
                <span style={{ fontSize: 9, color: '#94a3b8' }}>Special Exp. column: Special Expense tab ki entries, alag se (Budget Left se ghatta hai)</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                <Edit3 style={{ width: 10, height: 10, color: '#94a3b8' }} />
                <span style={{ fontSize: 9, color: '#94a3b8' }}>Click any value to edit inline</span>
              </div>
            </div>
          </FloatCard>
        )}

        {/* Scoped category planning state */}
        <FloatCard bg="linear-gradient(145deg,#fefce8,#fef9c3)" accent="#ca8a04" shadow="202,138,4">
          <div style={{ padding: '12px 16px', display: 'flex', alignItems: 'center', gap: 10 }}>
            <AlertCircle style={{ width: 16, height: 16, color: '#ca8a04', flexShrink: 0 }} />
            <p style={{ fontSize: 11, color: '#92400e', margin: 0, fontWeight: 600 }}>
              Zero-budget categories remain visible. Only categories within your site access are included.
              Use "Add Category" to create unlimited custom categories.
            </p>
          </div>
        </FloatCard>
        </>}

      </div>

      {showProvide && <ProvideBudgetDialog open={showProvide} initialMonth={month} onClose={() => setShowProvide(false)} onSaved={m => { setView('month'); setMonth(m); loadBudget(); }} />}

      {/* Add Category Modal */}
      {showAddModal && (
        <AddCategoryModal
          onClose={() => setShowAddModal(false)}
          onAdded={() => { loadBudget(); }}
        />
      )}
    </div>
  );
};

export default BudgetPage;
