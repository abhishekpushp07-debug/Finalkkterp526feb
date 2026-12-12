import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from '../services/managedAxios';
import { ArrowLeft, Loader2, Building2, Users, Package, MapPin, Download, Ban, CheckCircle, Archive, Trash2, X, KeyRound } from 'lucide-react';
import { formatCurrency } from '../services/api';
import { C } from '../components/CeoLayout';
import { toast } from 'sonner';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

/* ── Action confirmation modal ────────────────────────────────────────── */
const ConfirmModal = ({ action, companyId, companyName, onClose, onDone }) => {
  const [reason, setReason]     = useState('');
  const [confirm, setConfirm]   = useState('');
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState('');

  const isDanger    = action === 'delete';
  const required    = isDanger ? `DELETE ${companyId?.slice(0,8)}` : null;
  const canSubmit   = isDanger ? (confirm.trim() === required && reason.trim()) : reason.trim();

  const LABELS = {
    disable: { title:'Disable Company', sub:'Company login will be blocked. Data preserved. Reversible.', btn:'Disable', color:C.yellow },
    enable:  { title:'Enable Company',  sub:'Company access will be restored.',           btn:'Enable',  color:C.green },
    archive: { title:'Archive Company', sub:'Data preserved for 90 days then auto-deleted. Reversible within 90 days.', btn:'Archive', color:C.yellow },
    delete:  { title:'Delete All Data', sub:'IRREVERSIBLE. All company data will be permanently deleted.', btn:'Delete Everything', color:C.red },
    'revoke-sessions': { title:'Revoke All Sessions', sub:'All users will be logged out and must re-authenticate.', btn:'Revoke Sessions', color:C.blue },
    'reset-owner-pin': { title:'Reset Owner PIN', sub:'The owner lost the 4-digit sign-in PIN. It is cleared and the owner is signed out; at the next sign-in the owner creates a new PIN. Employees are not affected.', btn:'Reset Owner PIN', color:C.yellow },
  };
  const lbl = LABELS[action] || {};

  const submit = async () => {
    setLoading(true); setError('');
    try {
      await api.post(`/api/ceo/company/${companyId}/${action}`, { reason, confirm: confirm||undefined });
      onDone();
    } catch (e) {
      setError(e?.response?.data?.detail || 'Action failed');
    } finally { setLoading(false); }
  };

  return (
    <div style={{ position:'fixed',inset:0,zIndex:999,display:'flex',alignItems:'center',justifyContent:'center',
      background:'rgba(0,0,0,0.85)',backdropFilter:'blur(4px)' }}>
      <div style={{ background:'#111',border:`1px solid ${isDanger?C.red:C.border}`,borderRadius:14,
        padding:'24px',maxWidth:440,width:'90%' }}>
        <div style={{ display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:16 }}>
          <div>
            <h3 style={{ fontSize:16,fontWeight:900,color:lbl.color||C.text,margin:'0 0 4px' }}>{lbl.title}</h3>
            <p style={{ fontSize:11,color:C.textMuted,margin:0 }}>{companyName}</p>
          </div>
          <button onClick={onClose} style={{ background:'none',border:'none',color:C.textMuted,cursor:'pointer',padding:4 }}>
            <X style={{ width:16,height:16 }}/>
          </button>
        </div>
        <p style={{ fontSize:12,color:isDanger?C.red:C.textSub,margin:'0 0 16px',
          padding:'10px',background:isDanger?'rgba(255,59,48,0.08)':'rgba(255,255,255,0.04)',
          borderRadius:8,lineHeight:1.5 }}>{lbl.sub}</p>

        <div style={{ marginBottom:12 }}>
          <label style={{ fontSize:10,fontWeight:700,color:C.label,display:'block',marginBottom:5,textTransform:'uppercase',letterSpacing:'0.1em' }}>
            Reason (required)
          </label>
          <input value={reason} onChange={e=>setReason(e.target.value)} placeholder="Enter reason..." data-testid="ceo-action-reason"
            style={{ width:'100%',height:36,padding:'0 10px',fontSize:12,background:'rgba(255,255,255,0.05)',
              border:`1px solid ${C.border}`,borderRadius:7,color:C.text,outline:'none',boxSizing:'border-box' }}/>
        </div>

        {isDanger && (
          <div style={{ marginBottom:14 }}>
            <label style={{ fontSize:10,fontWeight:700,color:C.red,display:'block',marginBottom:5,textTransform:'uppercase',letterSpacing:'0.1em' }}>
              Type to confirm: <span style={{ fontFamily:'monospace',color:C.text }}>{required}</span>
            </label>
            <input value={confirm} onChange={e=>setConfirm(e.target.value)} placeholder={required}
              style={{ width:'100%',height:36,padding:'0 10px',fontSize:12,fontFamily:'monospace',
                background:'rgba(255,59,48,0.05)',border:`1px solid rgba(255,59,48,0.3)`,
                borderRadius:7,color:C.text,outline:'none',boxSizing:'border-box' }}/>
          </div>
        )}

        {error && <p style={{ fontSize:11,color:C.red,margin:'0 0 10px' }}>{error}</p>}

        <div style={{ display:'flex',gap:8 }}>
          <button onClick={onClose}
            style={{ flex:1,height:36,borderRadius:8,border:`1px solid ${C.border}`,
              background:'transparent',fontSize:12,fontWeight:600,color:C.textSub,cursor:'pointer' }}>
            Cancel
          </button>
          <button onClick={submit} disabled={!canSubmit || loading} data-testid="ceo-action-submit"
            style={{ flex:2,height:36,borderRadius:8,border:'none',
              background:canSubmit&&!loading?lbl.color:'rgba(255,255,255,0.08)',
              fontSize:12,fontWeight:800,
              color:canSubmit&&!loading?'#000':C.textMuted,cursor:canSubmit?'pointer':'not-allowed' }}>
            {loading ? 'Processing…' : lbl.btn}
          </button>
        </div>
      </div>
    </div>
  );
};

/* ── Bills/Payments table ─────────────────────────────────────────────── */
const DataTable = ({ title, data, columns, loading, emptyMsg }) => (
  <div style={{ background:C.bgCard,borderRadius:10,border:`1px solid ${C.border}`,overflow:'hidden',marginBottom:14 }}>
    <div style={{ padding:'12px 16px',borderBottom:`1px solid ${C.divider}` }}>
      <p style={{ fontSize:10,fontWeight:700,color:C.label,margin:0,textTransform:'uppercase',letterSpacing:'0.1em' }}>{title}</p>
    </div>
    {loading ? (
      <div style={{ display:'flex',justifyContent:'center',padding:'30px' }}>
        <Loader2 style={{ width:20,height:20,color:C.blue,animation:'spin 1s linear infinite' }}/>
      </div>
    ) : data.length === 0 ? (
      <p style={{ padding:'24px',textAlign:'center',fontSize:12,color:C.textMuted,margin:0 }}>{emptyMsg}</p>
    ) : (
      <div style={{ overflowX:'auto' }}>
        <table style={{ width:'100%',borderCollapse:'collapse',fontSize:11 }}>
          <thead>
            <tr style={{ background:'rgba(255,255,255,0.02)' }}>
              {columns.map(c=>(
                <th key={c.key} style={{ padding:'8px 12px',textAlign:c.right?'right':'left',
                  fontSize:9,fontWeight:700,color:C.label,textTransform:'uppercase',
                  letterSpacing:'0.08em',borderBottom:`1px solid ${C.divider}`,whiteSpace:'nowrap' }}>
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row,i)=>(
              <tr key={i} style={{ borderBottom:`1px solid ${C.divider}` }}>
                {columns.map(col=>(
                  <td key={col.key} style={{ padding:'9px 12px',color:col.color?col.color(row):C.textSub,
                    fontWeight:col.bold?700:500,textAlign:col.right?'right':'left',whiteSpace:'nowrap' }}>
                    {col.render ? col.render(row) : (row[col.key]||'—')}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )}
  </div>
);

const Row = ({ label, value, color }) => (
  <div style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
    padding:'8px 0',borderBottom:`1px solid ${C.divider}` }}>
    <span style={{ fontSize:11,color:C.textMuted }}>{label}</span>
    <span style={{ fontSize:12,fontWeight:700,color:color||C.text }}>{value}</span>
  </div>
);

const Box = ({ title, color, children }) => (
  <div style={{ borderRadius:10,padding:'16px',background:C.bgCard,
    border:`1px solid ${C.divider}`,borderTop:`1px solid ${color||C.borderHi}` }}>
    <p style={{ fontSize:9,fontWeight:700,color:color||C.label,textTransform:'uppercase',
      letterSpacing:'0.12em',margin:'0 0 12px' }}>{title}</p>
    {children}
  </div>
);

const CeoCompanyPage = () => {
  const { companyId } = useParams();
  const navigate      = useNavigate();
  const [kpis,     setKpis]     = useState(null);
  const [activity, setActivity] = useState([]);
  const [bills,    setBills]    = useState([]);
  const [payments, setPayments] = useState([]);
  const [challans, setChallans] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [auditLog, setAuditLog] = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [billsLoading, setBillsLoading]       = useState(true);
  const [pmtsLoading,  setPmtsLoading]        = useState(true);
  const [challansLoading, setChallansLoading] = useState(true);
  const [expensesLoading, setExpensesLoading] = useState(true);
  const [auditLoading, setAuditLoading]       = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [modal, setModal] = useState(null); // null | 'disable'|'enable'|'archive'|'delete'

  const loadMain = async () => {
    setLoading(true);
    try {
      const [k, a] = await Promise.all([
        api.get(`/api/ceo/company/${companyId}/kpis`),
        api.get(`/api/ceo/company/${companyId}/activity?limit=15`),
      ]);
      setKpis(k.data);
      setActivity(a.data.activities || []);
    } catch {} finally { setLoading(false); }
  };

  const loadBills = async () => {
    setBillsLoading(true);
    try {
      const r = await api.get(`/api/ceo/company/${companyId}/bills?limit=50`);
      setBills(r.data.bills || []);
    } catch {} finally { setBillsLoading(false); }
  };

  const loadPayments = async () => {
    setPmtsLoading(true);
    try {
      const r = await api.get(`/api/ceo/company/${companyId}/payments?limit=50`);
      setPayments(r.data.payments || []);
    } catch {} finally { setPmtsLoading(false); }
  };

  const loadChallans = async () => {
    setChallansLoading(true);
    try {
      const r = await api.get(`/api/ceo/company/${companyId}/challans?limit=50`);
      setChallans(r.data.challans || []);
    } catch {} finally { setChallansLoading(false); }
  };

  const loadExpenses = async () => {
    setExpensesLoading(true);
    try {
      const r = await api.get(`/api/ceo/company/${companyId}/expenses?limit=50`);
      setExpenses(r.data.expenses || []);
    } catch {} finally { setExpensesLoading(false); }
  };

  const loadAuditLog = async () => {
    setAuditLoading(true);
    try {
      const r = await api.get(`/api/ceo/company/${companyId}/audit-log?limit=50`);
      setAuditLog(r.data.logs || []);
    } catch {} finally { setAuditLoading(false); }
  };

  useEffect(() => { loadMain(); loadBills(); loadPayments(); loadChallans(); loadExpenses(); loadAuditLog(); }, [companyId]);

  const exportBills = () => {
    window.open(`${API}/api/ceo/company/${companyId}/export/bills?from_date=2025-04-01`, '_blank');
  };

  const f = kpis?.financials || {};
  const m = kpis?.masters    || {};
  const coStatus = kpis?.company_status || 'active';

  const TABS = ['overview','bills','payments','challans','expenses','audit','activity'];

  const BILL_COLS = [
    { key:'bill_no',      label:'Bill No',    bold:true, color:r=>C.text },
    { key:'bill_date',    label:'Date' },
    { key:'party_name',   label:'Party' },
    { key:'site_name',    label:'Site' },
    { key:'grand_total',  label:'Amount',   right:true, render:r=>formatCurrency(r.grand_total||r.total_amount||0), color:r=>C.text, bold:true },
    { key:'checked_status', label:'Status', render:r=>(
      <span style={{ fontSize:8,fontWeight:800,padding:'2px 7px',borderRadius:20,
        background:r.checked_status==='checked'?`${C.green}15`:r.checked_status==='flagged'?`${C.yellow}15`:`${C.yellow}10`,
        color:r.checked_status==='checked'?C.green:C.yellow }}>
        {r.checked_status||'unchecked'}
      </span>
    )},
  ];

  const PMT_COLS = [
    { key:'payment_no',   label:'Payment No', bold:true, color:r=>C.text },
    { key:'payment_date', label:'Date' },
    { key:'party_name',   label:'Party' },
    { key:'amount',       label:'Amount', right:true, render:r=>formatCurrency(r.amount||0), color:r=>C.green, bold:true },
    { key:'is_cash',      label:'Mode', render:r=>(
      <span style={{ fontSize:9,color:r.is_cash?C.yellow:C.blue }}>{r.is_cash?'Cash':'Bank'}</span>
    )},
  ];

  const CHALLAN_COLS = [
    { key:'company_challan_no', label:'Company Challan No', bold:true, color:r=>C.text },
    { key:'challan_no',   label:'System Challan No', color:r=>C.text },
    { key:'vehicle_no',   label:'Vehicle No' },
    { key:'challan_date', label:'Date' },
    { key:'party_name',   label:'Party' },
    { key:'site_name',    label:'Site' },
    { key:'grand_total',  label:'Amount', right:true, render:r=>formatCurrency(r.grand_total||r.total_amount||0), color:r=>C.text, bold:true },
  ];

  const EXPENSE_COLS = [
    { key:'expense_no',   label:'Expense No', bold:true, color:r=>C.text },
    { key:'expense_date', label:'Date' },
    { key:'description',  label:'Description' },
    { key:'category',     label:'Category' },
    { key:'site_name',    label:'Site' },
    { key:'amount',       label:'Amount', right:true, render:r=>formatCurrency(r.amount||0), color:r=>C.red, bold:true },
  ];

  return (
    <div data-testid="ceo-company-page" style={{ fontFamily:"'Manrope','Inter',sans-serif", maxWidth:1000 }}>
      {/* Back + Actions */}
      <div style={{ display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:20,gap:10,flexWrap:'wrap' }}>
        <button onClick={() => navigate('/ceo/companies')}
          style={{ display:'flex',alignItems:'center',gap:6,padding:'6px 12px',borderRadius:7,
            border:`1px solid ${C.border}`,background:'transparent',fontSize:11,fontWeight:600,
            color:C.textSub,cursor:'pointer',transition:'all 0.12s' }}
          onMouseEnter={e=>{e.currentTarget.style.background=C.bgHover;e.currentTarget.style.color=C.text;}}
          onMouseLeave={e=>{e.currentTarget.style.background='transparent';e.currentTarget.style.color=C.textSub;}}>
          <ArrowLeft style={{ width:12,height:12 }}/>Companies
        </button>

        {/* Action buttons */}
        <div style={{ display:'flex',gap:7,flexWrap:'wrap' }}>
          {!kpis?.figures_hidden && <button onClick={exportBills} data-testid="ceo-export-bills-btn"
            style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
              border:`1px solid ${C.border}`,background:'transparent',fontSize:11,fontWeight:600,
              color:C.blue,cursor:'pointer' }}>
            <Download style={{ width:12,height:12 }}/>Export Bills
          </button>}
          <button onClick={() => setModal('revoke-sessions')}
            style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
              border:`1px solid rgba(10,132,255,0.3)`,background:'rgba(10,132,255,0.06)',
              fontSize:11,fontWeight:600,color:C.blue,cursor:'pointer' }}>
            <KeyRound style={{ width:12,height:12 }}/>Revoke Sessions
          </button>
          <button onClick={() => setModal('reset-owner-pin')} data-testid="ceo-reset-owner-pin-btn"
            style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
              border:`1px solid rgba(255,214,10,0.3)`,background:'rgba(255,214,10,0.06)',
              fontSize:11,fontWeight:600,color:C.yellow,cursor:'pointer' }}>
            <KeyRound style={{ width:12,height:12 }}/>Reset Owner PIN
          </button>
          {coStatus !== 'disabled' && (
            <button onClick={() => setModal('disable')}
              style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
                border:`1px solid rgba(255,214,10,0.3)`,background:'rgba(255,214,10,0.06)',
                fontSize:11,fontWeight:600,color:C.yellow,cursor:'pointer' }}>
              <Ban style={{ width:12,height:12 }}/>Disable
            </button>
          )}
          {coStatus === 'disabled' && (
            <button onClick={() => setModal('enable')}
              style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
                border:`1px solid rgba(48,209,88,0.3)`,background:'rgba(48,209,88,0.06)',
                fontSize:11,fontWeight:600,color:C.green,cursor:'pointer' }}>
              <CheckCircle style={{ width:12,height:12 }}/>Enable
            </button>
          )}
          <button onClick={() => setModal('archive')}
            style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
              border:`1px solid rgba(255,214,10,0.3)`,background:'rgba(255,214,10,0.04)',
              fontSize:11,fontWeight:600,color:C.yellow,cursor:'pointer' }}>
            <Archive style={{ width:12,height:12 }}/>Archive (90d)
          </button>
          <button onClick={() => setModal('delete')}
            style={{ display:'flex',alignItems:'center',gap:5,padding:'6px 12px',borderRadius:7,
              border:`1px solid rgba(255,59,48,0.3)`,background:'rgba(255,59,48,0.06)',
              fontSize:11,fontWeight:600,color:C.red,cursor:'pointer' }}>
            <Trash2 style={{ width:12,height:12 }}/>Delete All Data
          </button>
        </div>
      </div>

      {loading ? (
        <div style={{ display:'flex',justifyContent:'center',padding:'80px 0' }}>
          <Loader2 style={{ width:24,height:24,color:C.blue,animation:'spin 1s linear infinite' }}/>
        </div>
      ) : (
        <>
          {/* Header */}
          <div style={{ marginBottom:20,padding:'16px',background:C.bgCard,borderRadius:10,border:`1px solid ${C.border}` }}>
            <div style={{ display:'flex',alignItems:'center',gap:12 }}>
              <div style={{ width:40,height:40,borderRadius:9,background:'rgba(255,255,255,0.08)',
                border:`1px solid ${C.border}`,display:'flex',alignItems:'center',justifyContent:'center',
                fontSize:18,fontWeight:900,color:C.text,flexShrink:0 }}>
                {(kpis?.company_name||'C')[0].toUpperCase()}
              </div>
              <div>
                <h1 style={{ fontSize:20,fontWeight:900,color:C.text,margin:0,letterSpacing:'-0.02em' }}>
                  {kpis?.company_name || 'Company'}
                </h1>
                <p style={{ fontSize:9,color:C.textMuted,margin:'2px 0 0',fontFamily:'monospace' }}>
                  {companyId?.slice(0,8)}… · {kpis?.period?.from} → {kpis?.period?.to}
                </p>
              </div>
            </div>
          </div>

          {/* Owner rule (Phase 2): a company whose figures are hidden shows its name only */}
          {kpis?.figures_hidden ? (
            <p data-testid="ceo-company-figures-hidden" style={{ fontSize:12,color:C.textMuted,background:C.bgCard,borderRadius:10,padding:'16px',border:`1px solid ${C.border}` }}>
              Figures abhi nahi dikhte
            </p>
          ) : (<>
          {/* Tabs */}
          <div style={{ display:'flex',gap:0,marginBottom:20,background:C.bgCard,
            borderRadius:10,border:`1px solid ${C.border}`,overflowX:'auto' }}>
            {TABS.map(tab=>(
              <button key={tab} onClick={()=>setActiveTab(tab)}
                style={{ flex:1,padding:'10px',border:'none',cursor:'pointer',
                  fontSize:11,fontWeight:activeTab===tab?800:500,
                  textTransform:'capitalize',transition:'all 0.12s',
                  background:activeTab===tab?'rgba(255,255,255,0.08)':'transparent',
                  color:activeTab===tab?C.text:C.textSub,
                  borderBottom:activeTab===tab?`2px solid ${C.blue}`:'2px solid transparent' }}>
                {tab}
              </button>
            ))}
          </div>

          {/* Tab Content */}
          {activeTab === 'overview' && (
            <div style={{ display:'grid',gridTemplateColumns:'1fr 1fr',gap:14 }}>
              <Box title="Financial MTD" color={C.blue}>
                <Row label="Bills" value={`${f.bills_count||0} · ${formatCurrency(f.bills_value||0)}`} color={C.text} />
                <Row label="Payments" value={formatCurrency(f.payments_value||0)} color={C.green} />
                <Row label="Expenses" value={formatCurrency(f.expenses_value||0)} />
                <Row label="Challans" value={f.challans_count||0} />
                <Row label="Unchecked Bills" value={f.bills_unchecked||0} color={f.bills_unchecked>0?C.yellow:C.green} />
                <div style={{ display:'flex',justifyContent:'space-between',paddingTop:10,marginTop:4 }}>
                  <span style={{ fontSize:12,fontWeight:700,color:C.textSub }}>Outstanding</span>
                  <span style={{ fontSize:16,fontWeight:900,color:f.outstanding>0?C.red:C.green }}>
                    {formatCurrency(Math.abs(f.outstanding||0))}
                    <span style={{ fontSize:8,color:C.textMuted,marginLeft:4 }}>{f.outstanding>0?'DR':'CR'}</span>
                  </span>
                </div>
              </Box>
              <div style={{ display:'flex',flexDirection:'column',gap:12 }}>
                <Box title="Platform Setup" color={C.textSub}>
                  {[{icon:Building2,l:'Parties',v:m.parties},{icon:Package,l:'Items',v:m.items},
                    {icon:MapPin,l:'Sites',v:m.sites},{icon:Users,l:'Users',v:m.users}].map(({icon:Icon,l,v})=>(
                    <div key={l} style={{ display:'flex',justifyContent:'space-between',alignItems:'center',
                      padding:'7px 0',borderBottom:`1px solid ${C.divider}` }}>
                      <div style={{ display:'flex',alignItems:'center',gap:7 }}>
                        <Icon style={{ width:11,height:11,color:C.textMuted }}/>
                        <span style={{ fontSize:11,color:C.textMuted }}>{l}</span>
                      </div>
                      <span style={{ fontSize:12,fontWeight:700,color:C.text }}>{v||0}</span>
                    </div>
                  ))}
                </Box>
                {kpis?.top_parties?.length > 0 && (
                  <Box title="Top Parties by Bills" color={C.textSub}>
                    {kpis.top_parties.map((p,i)=>(
                      <div key={i} style={{ display:'flex',justifyContent:'space-between',
                        padding:'6px 0',borderBottom:`1px solid ${C.divider}` }}>
                        <span style={{ fontSize:11,color:C.textSub,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap',maxWidth:130 }}>
                          {p.name||'Unknown'}
                        </span>
                        <span style={{ fontSize:11,fontWeight:700,color:C.text,flexShrink:0 }}>{formatCurrency(p.total||0)}</span>
                      </div>
                    ))}
                  </Box>
                )}
              </div>
            </div>
          )}

          {activeTab === 'bills' && (
            <DataTable title={`Bills (${bills.length})`} data={bills} columns={BILL_COLS}
              loading={billsLoading} emptyMsg="No bills in this period" />
          )}

          {activeTab === 'payments' && (
            <DataTable title={`Payments (${payments.length})`} data={payments} columns={PMT_COLS}
              loading={pmtsLoading} emptyMsg="No payments in this period" />
          )}

          {activeTab === 'challans' && (
            <DataTable title={`Challans (${challans.length})`} data={challans} columns={CHALLAN_COLS}
              loading={challansLoading} emptyMsg="No challans in this period" />
          )}

          {activeTab === 'expenses' && (
            <DataTable title={`Expenses (${expenses.length})`} data={expenses} columns={EXPENSE_COLS}
              loading={expensesLoading} emptyMsg="No expenses in this period" />
          )}

          {activeTab === 'audit' && (
            <div style={{ background:C.bgCard,borderRadius:10,padding:'16px',border:`1px solid ${C.border}` }}>
              <p style={{ fontSize:9,fontWeight:700,color:C.label,margin:'0 0 12px',textTransform:'uppercase',letterSpacing:'0.1em' }}>
                CEO Audit Log ({auditLog.length} entries)
              </p>
              {auditLoading ? (
                <div style={{ display:'flex',justifyContent:'center',padding:'30px' }}>
                  <Loader2 style={{ width:20,height:20,color:C.blue,animation:'spin 1s linear infinite' }}/>
                </div>
              ) : auditLog.length === 0 ? (
                <p style={{ fontSize:12,color:C.textMuted,textAlign:'center',padding:'20px' }}>No audit entries for this company</p>
              ) : auditLog.map((log,i)=>(
                <div key={i} style={{ display:'flex',alignItems:'flex-start',gap:10,
                  padding:'10px 0',borderBottom:i<auditLog.length-1?`1px solid ${C.divider}`:'none' }}>
                  <div style={{ width:6,height:6,borderRadius:'50%',background:C.blue,flexShrink:0,marginTop:5 }}/>
                  <div style={{ flex:1,minWidth:0 }}>
                    <div style={{ display:'flex',alignItems:'center',gap:8,marginBottom:4 }}>
                      <span style={{ fontSize:11,fontWeight:700,color:C.text }}>{log.action}</span>
                      <span style={{ fontSize:9,color:C.textMuted }}>{(log.ts||'').slice(0,16).replace('T',' ')}</span>
                    </div>
                    <p style={{ fontSize:10,color:C.textSub,margin:0 }}>
                      by {log.actor||log.ceo_user||'CEO'}
                      {log.meta?.reason && <span style={{ color:C.textMuted }}> · {log.meta.reason}</span>}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeTab === 'activity' && (
            <div style={{ background:C.bgCard,borderRadius:10,padding:'16px',border:`1px solid ${C.border}` }}>
              <p style={{ fontSize:9,fontWeight:700,color:C.label,margin:'0 0 12px',textTransform:'uppercase',letterSpacing:'0.1em' }}>
                Activity Timeline ({activity.length} events)
              </p>
              {activity.slice(0,15).map((a,i)=>{
                const tc = a.type==='Bill'?C.text:a.type==='Payment'?C.green:a.type==='Challan'?C.blue:C.yellow;
                return (
                  <div key={i} style={{ display:'flex',alignItems:'center',gap:10,
                    padding:'8px 0',borderBottom:i<14?`1px solid ${C.divider}`:'none' }}>
                    <div style={{ width:5,height:5,borderRadius:'50%',background:tc,flexShrink:0 }}/>
                    <div style={{ flex:1,minWidth:0 }}>
                      <span style={{ fontSize:11,fontWeight:700,color:tc,marginRight:6 }}>{a.type}</span>
                      <span style={{ fontSize:11,color:C.textSub }}>{a.ref}</span>
                      {a.party && <span style={{ fontSize:10,color:C.textMuted,marginLeft:5 }}>· {a.party}</span>}
                    </div>
                    <span style={{ fontSize:11,fontWeight:700,color:C.text,flexShrink:0 }}>{formatCurrency(a.amount||0)}</span>
                    <span style={{ fontSize:9,color:C.textMuted,flexShrink:0 }}>{a.date?.slice(0,10)}</span>
                  </div>
                );
              })}
            </div>
          )}
          </>)}
          <div style={{ paddingBottom:40 }}/>
        </>
      )}

      {/* Action modal */}
      {modal && (
        <ConfirmModal
          action={modal}
          companyId={companyId}
          companyName={kpis?.company_name||companyId}
          onClose={() => setModal(null)}
          onDone={() => {
            if (modal === 'reset-owner-pin') { setModal(null); toast.success('Owner PIN reset. The owner creates a new PIN at the next sign-in.'); return; }
            setModal(null); navigate('/ceo/companies');
          }}
        />
      )}

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default CeoCompanyPage;
