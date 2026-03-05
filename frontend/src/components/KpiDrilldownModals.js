/**
 * Shared KPI Drilldown Modals — used by both CompanyReportPage and CompanyInsightsPage.
 * Contains: ExpenseAggregateModal, SupplierAggModal, PartyAggModal,
 *           ConcurrentSupplierModal, ConcurrentPartyModal, LoanAggregateModal
 * + all helper components they need.
 */
import React, { useState, useEffect, useCallback } from 'react';
import { X, Loader2 } from 'lucide-react';
import axios from 'axios';

const API = '';
const authAxios = () => {
  const a = axios.create({ baseURL: API });
  a.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
  return a;
};

const fmt = v => {
  if (v === null || v === undefined) return '₹0';
  if (v === 0) return '₹0';
  const abs = Math.abs(v).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  return v < 0 ? `-₹${abs}` : `₹${abs}`;
};

// ═══ EXPORT UTILITIES ═══════════════════════════════════════════════════════
import * as XLSX from 'xlsx';
import { saveAs } from 'file-saver';
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';

const fmtPlain = v => {
  if (v === null || v === undefined || v === 0) return '0';
  return Math.abs(v).toLocaleString('en-IN', { maximumFractionDigits: 0 });
};

const exportExcel = (sheetData, filename) => {
  // sheetData = [{ type: 'header'|'row'|'subtotal'|'grandtotal', values: [...] }]
  const rows = sheetData.map(r => r.values);
  const ws = XLSX.utils.aoa_to_sheet(rows);
  // Set column widths
  ws['!cols'] = [{ wch: 28 }, { wch: 22 }, { wch: 14 }, { wch: 14 }, { wch: 14 }, { wch: 12 }];
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, 'Report');
  const buf = XLSX.write(wb, { bookType: 'xlsx', type: 'array' });
  saveAs(new Blob([buf], { type: 'application/octet-stream' }), `${filename}.xlsx`);
};

const exportPDF = (sheetData, filename, title, period) => {
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
  
  // Title
  doc.setFontSize(16);
  doc.setTextColor(15, 118, 110);
  doc.text(title, 14, 15);
  if (period) {
    doc.setFontSize(9);
    doc.setTextColor(100, 116, 139);
    doc.text(`Period: ${period}`, 14, 21);
  }

  const head = sheetData.filter(r => r.type === 'colheader').map(r => r.values);
  const body = sheetData.filter(r => r.type !== 'colheader').map(r => r.values);

  autoTable(doc, {
    head: head,
    body: body,
    startY: period ? 25 : 20,
    styles: { fontSize: 8, cellPadding: 2 },
    headStyles: { fillColor: [15, 118, 110], textColor: [255, 255, 255], fontStyle: 'bold', fontSize: 8 },
    didParseCell: function(data) {
      if (data.section !== 'body') return;
      const row = sheetData.filter(r => r.type !== 'colheader')[data.row.index];
      if (!row) return;
      
      if (row.type === 'supplier_header' || row.type === 'site_header') {
        data.cell.styles.fillColor = [240, 253, 250];
        data.cell.styles.textColor = [15, 118, 110];
        data.cell.styles.fontStyle = 'bold';
        data.cell.styles.fontSize = 9;
      } else if (row.type === 'subtotal') {
        data.cell.styles.fillColor = [240, 253, 244];
        data.cell.styles.textColor = [5, 150, 105];
        data.cell.styles.fontStyle = 'bold';
      } else if (row.type === 'grandtotal') {
        data.cell.styles.fillColor = [15, 118, 110];
        data.cell.styles.textColor = [255, 255, 255];
        data.cell.styles.fontStyle = 'bold';
        data.cell.styles.fontSize = 9;
      }
      // Color code Status column (index 4) and Remark (index 5)
      if (data.column.index === 5) {
        const val = String(data.cell.raw);
        if (val === 'DUE') { data.cell.styles.textColor = [220, 38, 38]; }
        else if (val === 'ADVANCE') { data.cell.styles.textColor = [5, 150, 105]; }
      }
    },
    columnStyles: {
      2: { halign: 'right' },
      3: { halign: 'right' },
      4: { halign: 'right' },
      5: { halign: 'center' },
    }
  });
  doc.save(`${filename}.pdf`);
};

const ExportBar = ({ onExcel, onPDF }) => (
  <div style={{display:'flex',gap:6,marginBottom:8}}>
    <button onClick={onPDF} style={{fontSize:9,fontWeight:700,padding:'4px 12px',borderRadius:6,border:'1px solid #dc2626',background:'#fef2f2',color:'#dc2626',cursor:'pointer',display:'flex',alignItems:'center',gap:4}}>
      <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14,2 14,8 20,8"/></svg>
      PDF
    </button>
    <button onClick={onExcel} style={{fontSize:9,fontWeight:700,padding:'4px 12px',borderRadius:6,border:'1px solid #059669',background:'#f0fdf4',color:'#059669',cursor:'pointer',display:'flex',alignItems:'center',gap:4}}>
      <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18M3 9h18"/></svg>
      Excel
    </button>
  </div>
);

// ═══ HELPERS ═══════════════════════════════════════════════════════════════════

const PARTY_TYPE_STYLES = {
  supplier:   { color: '#0f766e', bg: 'linear-gradient(90deg,#f0fdfa,#e6fffa)', border: '#ccfbf1', icon: '🏭' },
  staff:      { color: '#7c3aed', bg: 'linear-gradient(90deg,#f5f3ff,#ede9fe)', border: '#ddd6fe', icon: '👷' },
  lender:     { color: '#ca8a04', bg: 'linear-gradient(90deg,#fefce8,#fef9c3)', border: '#fde047', icon: '🏦' },
  contractor: { color: '#0891b2', bg: 'linear-gradient(90deg,#f0f9ff,#e0f2fe)', border: '#bae6fd', icon: '🔧' },
  labour:     { color: '#ea580c', bg: 'linear-gradient(90deg,#fff7ed,#ffedd5)', border: '#fed7aa', icon: '🪚' },
  default:    { color: '#475569', bg: 'linear-gradient(90deg,#f8fafc,#f1f5f9)', border: '#e2e8f0', icon: '👤' },
};
const getPTStyle = pt => PARTY_TYPE_STYLES[pt?.toLowerCase()] || PARTY_TYPE_STYLES.default;

const RemarksTagC = ({ r }) => {
  const m = { DUE: ['#fef2f2','#dc2626','#fecaca'], ADVANCE: ['#f0fdf4','#059669','#bbf7d0'], SETTLED: ['#f8fafc','#64748b','#e2e8f0'] };
  const [bg, txt, bdr] = m[r] || m.SETTLED;
  return <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 7px', borderRadius: 20, background: bg, color: txt, border: `1px solid ${bdr}`, letterSpacing: '0.06em' }}>{r}</span>;
};

const SiteFilterBar = ({ allSites, selSites, toggleSite, selectAll }) => (
  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, padding: '10px 14px', background: 'rgba(255,255,255,0.08)', borderRadius: 10, marginBottom: 10 }}>
    <button onClick={selectAll} style={{ fontSize: 9, fontWeight: 800, padding: '4px 10px', borderRadius: 20, border: '1px solid rgba(255,255,255,0.4)', background: selSites.length === 0 ? 'rgba(255,255,255,0.3)' : 'transparent', color: '#fff', cursor: 'pointer', letterSpacing: '0.07em' }}>ALL</button>
    {(allSites || []).map(s => (
      <button key={s.id} onClick={() => toggleSite(s.id)} style={{ fontSize: 9, fontWeight: 700, padding: '4px 10px', borderRadius: 20, border: '1px solid rgba(255,255,255,0.3)', background: selSites.includes(s.id) ? 'rgba(255,255,255,0.3)' : 'transparent', color: selSites.includes(s.id) ? '#fff' : 'rgba(255,255,255,0.65)', cursor: 'pointer' }}>{s.name}</button>
    ))}
  </div>
);

const ConcTableHdr = ({ color }) => (
  <div style={{ background: color, padding: '8px 14px', display: 'grid', gridTemplateColumns: '30px 1fr 105px 105px 105px 70px', gap: 2, borderRadius: 10, marginBottom: 8 }}>
    {['#','Name / Site','Bill Value','Paid','Status','Remark'].map((h,i) => (
      <p key={i} style={{ fontSize: 9, fontWeight: 800, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0, textAlign: i>1&&i<5?'right':'left', padding: '0 3px' }}>{h}</p>
    ))}
  </div>
);

const GrandBanner = ({ gt, color, title }) => (
  <div style={{ borderRadius: 14, overflow: 'hidden', border: `2px solid ${color}`, marginBottom: 12 }}>
    <div style={{ background: color, padding: '8px 16px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <p style={{ fontSize: 11, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.1em' }}>{title}</p>
    </div>
    <div style={{ background: '#f8fafc', padding: '12px 16px', display: 'grid', gridTemplateColumns: '1fr 110px 110px 110px 70px', gap: 2, alignItems: 'center' }}>
      <p style={{ fontSize: 11, fontWeight: 700, color: '#64748b', margin: 0 }}>All · All Sites</p>
      <p style={{ fontSize: 13, fontWeight: 900, color: '#7c3aed', margin: 0, textAlign: 'right' }}>{fmt(gt.bill_total)}</p>
      <p style={{ fontSize: 13, fontWeight: 900, color: '#0891b2', margin: 0, textAlign: 'right' }}>{fmt(gt.pay_total)}</p>
      <p style={{ fontSize: 14, fontWeight: 900, color: gt.status<0?'#dc2626':gt.status>0?'#059669':'#64748b', margin: 0, textAlign: 'right' }}>{fmt(gt.status)}</p>
      <div style={{ textAlign: 'center' }}><RemarksTagC r={gt.remarks} /></div>
    </div>
  </div>
);

const DrillPanel = ({ drill, onClose, color, titleKey, typeKey }) => {
  if (!drill) return null;
  return (
    <div style={{ position:'fixed',inset:0,zIndex:10000,background:'rgba(15,23,42,0.6)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end' }} onClick={onClose}>
      <div onClick={e=>e.stopPropagation()} style={{ width:'100%',maxWidth:420,margin:'0 auto',maxHeight:'65vh',background:'#fff',borderRadius:'20px 20px 0 0',overflow:'hidden',display:'flex',flexDirection:'column',animation:'slideUp 0.22s cubic-bezier(.4,0,.2,1)' }}>
        <div style={{ padding:'14px 20px 12px',background:'linear-gradient(135deg,#f0fdfa,#ccfbf1)',borderBottom:'1px solid #ccfbf1',display:'flex',justifyContent:'space-between',alignItems:'flex-start' }}>
          <div>
            <p style={{ fontSize:13,fontWeight:900,color,margin:'0 0 2px' }}>{drill[titleKey]}</p>
            {typeKey && <span style={{ fontSize:9,fontWeight:800,padding:'1px 7px',borderRadius:12,background:`${color}18`,color,textTransform:'uppercase' }}>{drill[typeKey]}</span>}
          </div>
          <button onClick={onClose} style={{ padding:6,borderRadius:8,background:'rgba(0,0,0,0.06)',border:'none',cursor:'pointer' }}><X style={{ width:14,height:14,color:'#64748b' }}/></button>
        </div>
        <div style={{ overflowY:'auto',padding:16 }}>
          {[['Total Bill Value',fmt(drill.bill_total),'#7c3aed'],['Total Payments',fmt(drill.pay_total),'#0891b2'],['Status',fmt(drill.status),drill.status<0?'#dc2626':'#059669'],['Remark',drill.remarks,drill.remarks==='DUE'?'#dc2626':'#059669']].map(([l,v,c],i)=>(
            <div key={i} style={{ display:'flex',justifyContent:'space-between',padding:'9px 12px',borderRadius:10,background:i%2===0?'#f8fafc':'#fff',marginBottom:5 }}>
              <p style={{ fontSize:11,color:'#64748b',fontWeight:600,margin:0 }}>{l}</p><p style={{ fontSize:12,fontWeight:800,color:c,margin:0 }}>{v}</p>
            </div>
          ))}
          <div style={{ padding:'10px 12px',borderRadius:10,background:'#f0fdfa',border:'1px solid #ccfbf1',marginTop:6 }}>
            <p style={{ fontSize:10,color,fontWeight:700,margin:'0 0 4px',textTransform:'uppercase',letterSpacing:'0.08em' }}>Reconciliation</p>
            <p style={{ fontFamily:'monospace',fontSize:11,color:'#475569',margin:0 }}>Status = {fmt(drill.pay_total)} − {fmt(drill.bill_total)} = {fmt(drill.status)}</p>
          </div>
        </div>
      </div>
    </div>
  );
};

const useConcurrentData = (endpoint, period) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [selSites, setSelSites] = useState([]);
  const fetchData = useCallback((siteList) => {
    setLoading(true);
    const a = authAxios();
    const siteParam = siteList.length > 0 ? siteList.join(',') : 'all';
    const params = `?site_ids=${siteParam}${period ? `&date_from=${period.from}&date_to=${period.to}` : ''}`;
    a.get(`/api/simple-reports/company/${endpoint}${params}`)
      .then(r => setData(r.data)).catch(() => setData(null)).finally(() => setLoading(false));
  }, [endpoint, period]);
  useEffect(() => { fetchData([]); }, [fetchData]);
  const toggleSite = sid => { const next = selSites.includes(sid) ? selSites.filter(s => s !== sid) : [...selSites, sid]; setSelSites(next); fetchData(next); };
  const selectAll = () => { setSelSites([]); fetchData([]); };
  return { data, loading, selSites, toggleSite, selectAll };
};

const slideUpStyle = `@keyframes slideUp { from { transform: translateY(60px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }`;

// ═══ EXPENSE AGGREGATE MODAL (KPI #38) ═══════════════════════════════════════

export const ExpenseAggregateModal = ({ kpi, onClose }) => {
  const eb = kpi?.expense_breakdown || {};
  const total = eb.total || 0;
  const pct = v => total > 0 ? (v/total*100).toFixed(1) : '0.0';

  const categories = [
    {no:2, label:'Bills (Excl. Transfer)',   sub:'Site-to-site transfer bills excluded · all active sites', value:eb.bills||0,               color:'#7c3aed', shadow:'124,58,237', bg:'linear-gradient(145deg,#f5f3ff,#ede9fe)', icon:'🧾'},
    {no:3, label:'Payments — Non-Supplier',  sub:'Contractor, labour, staff etc. · supplier excluded (in bills)', value:eb.payments_non_supplier||0, color:'#0891b2', shadow:'8,145,178',  bg:'linear-gradient(145deg,#f0f9ff,#e0f2fe)', icon:'💸'},
    {no:4, label:'P2 Commission',            sub:'Active P2 deals · commission_amount',                    value:eb.p2_commission||0,       color:'#ca8a04', shadow:'202,138,4',  bg:'linear-gradient(145deg,#fefce8,#fef9c3)', icon:'🤝'},
    {no:5, label:'Interest Accrued',         sub:'Active loans · accrual basis · period_end in range',     value:eb.interest||0,            color:'#b45309', shadow:'180,83,9',   bg:'linear-gradient(145deg,#fffbeb,#fef3c7)', icon:'🏦'},
    {no:6, label:'Daily Kharch',             sub:'Daily expense entries · non-salary · all active sites',  value:eb.daily_kharch||0,        color:'#ea580c', shadow:'234,88,12',  bg:'linear-gradient(145deg,#fff7ed,#ffedd5)', icon:'📋'},
    {no:7, label:'Wallet / Roznamcha',       sub:'Roznamcha expense entries · all active sites',           value:eb.wallet||0,              color:'#0d9488', shadow:'13,148,136', bg:'linear-gradient(145deg,#f0fdfa,#ccfbf1)', icon:'👛'},
    {no:8, label:'Salary Expense',           sub:'Salary payments made · all staff · in period',           value:eb.salary||0,              color:'#059669', shadow:'5,150,105',  bg:'linear-gradient(145deg,#f0fdf4,#dcfce7)', icon:'👷'},
    {no:9, label:'Govt Expense (TDS+GST+Other)', sub:`TDS: ${fmt(eb.govt_expense_tds||0)} · GST: ${fmt(eb.govt_expense_gst||0)} · Other: ${fmt(eb.govt_expense_other||0)} · Retention excluded`, value:eb.govt_expense||0, color:'#dc2626', shadow:'220,38,38', bg:'linear-gradient(145deg,#fef2f2,#fde8e8)', icon:'🏛️'},
  ];

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>
        <div style={{background:'linear-gradient(135deg,#7f1d1d,#dc2626,#ef4444)',padding:'18px 20px 14px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:10}}>
            <div style={{display:'flex',alignItems:'center',gap:10}}>
              <span style={{fontSize:22}}>📊</span>
              <div>
                <p style={{fontSize:14,fontWeight:900,color:'#fff',margin:0}}>Aggregate All Expense</p>
                <p style={{fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0'}}>KPI #38 · {eb.period?.from} → {eb.period?.to}</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="modal-close-btn" style={{padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer'}}><X style={{width:16,height:16,color:'#fff'}}/></button>
          </div>
          <div style={{background:'rgba(255,255,255,0.12)',borderRadius:14,padding:'14px 16px',border:'1px solid rgba(255,255,255,0.2)',marginBottom:10}}>
            <p style={{fontSize:10,color:'rgba(255,255,255,0.6)',textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 4px'}}>1. Total Expense (Sum of 2 to 9)</p>
            <p style={{fontSize:26,fontWeight:900,color:'#fff',margin:0,letterSpacing:'-0.02em'}}>{fmt(total)}</p>
            <p style={{fontSize:10,color:'rgba(255,255,255,0.4)',margin:'4px 0 0'}}>Bills + Payments + P2 + Interest + Kharch + Wallet + Salary + Govt Expense</p>
          </div>
          <div style={{width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'0 auto'}}/>
        </div>
        <div style={{flex:1,overflowY:'auto',padding:'12px 16px',display:'flex',flexDirection:'column',gap:10}}>
          {categories.map(cat=>(
            <div key={cat.no} style={{ borderRadius:14,background:cat.bg, borderTop:'1.5px solid rgba(255,255,255,0.9)', borderLeft:'1px solid rgba(255,255,255,0.7)', borderRight:'1px solid rgba(255,255,255,0.3)', borderBottom:`3px solid rgba(${cat.shadow},0.18)`, boxShadow:`0 4px 10px rgba(${cat.shadow},0.09),0 1px 0 rgba(255,255,255,0.9) inset`, padding:'12px 14px' }}>
              <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
                <div style={{display:'flex',alignItems:'center',gap:8}}>
                  <span style={{fontSize:18}}>{cat.icon}</span>
                  <div>
                    <p style={{fontSize:12,fontWeight:800,color:'#0f172a',margin:0}}>{cat.no}. {cat.label}</p>
                    <p style={{fontSize:9,color:'#94a3b8',margin:'2px 0 0'}}>{cat.sub}</p>
                  </div>
                </div>
                <div style={{textAlign:'right'}}>
                  <p style={{fontSize:16,fontWeight:900,color:cat.color,margin:0,letterSpacing:'-0.01em'}}>{fmt(cat.value)}</p>
                  <p style={{fontSize:9,color:'#94a3b8',margin:'2px 0 0'}}>{pct(cat.value)}% of total</p>
                </div>
              </div>
              <div style={{height:5,borderRadius:3,background:`rgba(${cat.shadow},0.10)`,overflow:'hidden'}}>
                <div style={{height:'100%',width:`${Math.min(100,parseFloat(pct(cat.value)))}%`,borderRadius:3,background:`linear-gradient(90deg,${cat.color},rgba(${cat.shadow},0.5))`,transition:'width 0.7s'}}/>
              </div>
            </div>
          ))}
          <div style={{borderRadius:14,background:'#0f172a',padding:'14px 16px',border:'2px solid #1e293b'}}>
            <p style={{fontSize:9,color:'rgba(255,255,255,0.4)',textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 6px'}}>Reconciliation Check</p>
            <div style={{display:'flex',justifyContent:'space-between',alignItems:'center'}}>
              <p style={{fontSize:11,color:'rgba(255,255,255,0.6)',margin:0,fontFamily:'monospace'}}>Sum(2→9) = {fmt(categories.reduce((s,c)=>s+c.value,0))}</p>
              <span style={{fontSize:10,fontWeight:800,padding:'3px 10px',borderRadius:20,
                background: Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'rgba(5,150,105,0.2)':'rgba(220,38,38,0.2)',
                color: Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'#34d399':'#f87171'}}>
                {Math.abs(categories.reduce((s,c)=>s+c.value,0)-total)<1?'MATCHES TOTAL':'MISMATCH'}
              </span>
            </div>
          </div>
          {(eb.supplier_payments_excl||0) > 0 && (
            <div style={{borderRadius:14,background:'linear-gradient(145deg,#f8fafc,#f1f5f9)',border:'1.5px dashed #cbd5e1',padding:'12px 14px'}}>
              <div style={{display:'flex',alignItems:'center',justifyContent:'space-between'}}>
                <div style={{display:'flex',alignItems:'center',gap:8}}>
                  <span style={{fontSize:16}}>ℹ️</span>
                  <div>
                    <p style={{fontSize:12,fontWeight:800,color:'#475569',margin:0}}>Supplier Payments (Info Only)</p>
                    <p style={{fontSize:9,color:'#94a3b8',margin:'2px 0 0'}}>Excluded from Total — already counted in Bills</p>
                  </div>
                </div>
                <p style={{fontSize:15,fontWeight:900,color:'#64748b',margin:0}}>{fmt(eb.supplier_payments_excl)}</p>
              </div>
            </div>
          )}
          <p style={{textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',paddingBottom:4}}>All active sites · {eb.period?.from} – {eb.period?.to}</p>
        </div>
      </div>
    </div>
  );
};

// ═══ SUPPLIER AGGREGATE MODAL (KPI #33) ══════════════════════════════════════

export const SupplierAggModal = ({ onClose, period }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [drill, setDrill] = useState(null);
  const [expanded, setExpanded] = useState({});
  const [selSuppliers, setSelSuppliers] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');

  const fetchData = useCallback((from, to) => {
    setLoading(true);
    const a = authAxios();
    const params = from && to ? `?date_from=${from}&date_to=${to}` : '';
    a.get(`/api/simple-reports/company/supplier-aggregate${params}`)
      .then(r => setData(r.data)).catch(() => setData(null)).finally(() => setLoading(false));
  }, []);

  useEffect(() => { fetchData(dateFrom, dateTo); }, [fetchData, dateFrom, dateTo]);

  // Derive unique sites from data
  const allSites = [];
  const siteSet = new Set();
  (data?.suppliers || []).forEach(s => s.rows?.forEach(r => {
    if (!siteSet.has(r.site_id)) { siteSet.add(r.site_id); allSites.push({ id: r.site_id, name: r.site_name }); }
  }));
  const allSuppliers = (data?.suppliers || []).map(s => ({ id: s.supplier_id, name: s.supplier_name }));

  // Filter logic: search + supplier filter + site filter
  const filtered = (data?.suppliers || [])
    .filter(s => !search || s.supplier_name.toLowerCase().includes(search.toLowerCase()))
    .filter(s => selSuppliers.length === 0 || selSuppliers.includes(s.supplier_id))
    .map(s => {
      if (selSites.length === 0) return s;
      const filteredRows = s.rows.filter(r => selSites.includes(r.site_id));
      if (filteredRows.length === 0) return null;
      const sub = { bill_total: filteredRows.reduce((a, r) => a + r.bill_total, 0), pay_total: filteredRows.reduce((a, r) => a + r.pay_total, 0), status: 0, remarks: '' };
      sub.status = sub.pay_total - sub.bill_total;
      sub.remarks = sub.status < 0 ? 'DUE' : sub.status > 0 ? 'ADVANCE' : 'SETTLED';
      return { ...s, rows: filteredRows, subtotal: sub };
    })
    .filter(Boolean);

  const [supDropOpen, setSupDropOpen] = useState(false);
  const [siteDropOpen, setSiteDropOpen] = useState(false);
  const [supShowCount, setSupShowCount] = useState(4);
  const [siteShowCount, setSiteShowCount] = useState(4);

  const toggleSupplier = id => setSelSuppliers(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);
  const toggleSite = id => setSelSites(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);

  const RTag = ({ r }) => { const m = { DUE:['#fef2f2','#dc2626','#fecaca'], ADVANCE:['#f0fdf4','#059669','#bbf7d0'], SETTLED:['#f8fafc','#64748b','#e2e8f0'] }; const [bg,txt,bdr] = m[r]||m.SETTLED; return <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:bg,color:txt,border:`1px solid ${bdr}`,letterSpacing:'0.06em'}}>{r}</span>; };

  const supLabel = selSuppliers.length === 0 ? 'All Suppliers' : `${selSuppliers.length} Supplier${selSuppliers.length>1?'s':''}`;
  const siteLabel = selSites.length === 0 ? 'All Sites' : `${selSites.length} Site${selSites.length>1?'s':''}`;

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:720,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>
        {/* ── HEADER ── */}
        <div style={{background:'linear-gradient(135deg,#0f766e,#0891b2)',padding:'14px 18px 12px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
            <div style={{display:'flex',alignItems:'center',gap:8}}>
              <span style={{fontSize:16}}>🏭</span>
              <div>
                <p style={{fontSize:13,fontWeight:900,color:'#fff',margin:0}}>Concurrent Supplier Report</p>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.55)',margin:'1px 0 0'}}>KPI #33 · {filtered.length} supplier{filtered.length!==1?'s':''}</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="modal-close-btn" style={{width:26,height:26,borderRadius:'50%',background:'rgba(255,255,255,0.18)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
              <X style={{width:13,height:13,color:'#fff'}}/>
            </button>
          </div>

          {/* Date range row */}
          <div style={{display:'flex',alignItems:'center',gap:6,marginBottom:8}}>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>FROM</span>
            <input type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>TO</span>
            <input type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
          </div>

          {/* Search + Dropdowns row */}
          <div style={{display:'flex',gap:6,marginBottom:6}}>
            {/* Search */}
            <div style={{display:'flex',alignItems:'center',gap:6,background:'rgba(255,255,255,0.12)',borderRadius:8,padding:'5px 10px',border:'1px solid rgba(255,255,255,0.2)',flex:1}}>
              <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
              <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search supplier…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:11,fontWeight:500,flex:1}}/>
              {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:13,lineHeight:1}}>×</button>}
            </div>

            {/* Supplier dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setSupDropOpen(!supDropOpen);setSiteDropOpen(false);setSupShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selSuppliers.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {supLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {supDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:200,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelSuppliers([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selSuppliers.length===0?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background=selSuppliers.length===0?'#f0fdfa':'#fff'}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selSuppliers.length===0?'#0f766e':'#cbd5e1'}`,background:selSuppliers.length===0?'#0f766e':'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>
                      {selSuppliers.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                    </div>
                    <span style={{fontSize:11,fontWeight:700,color:'#0f766e'}}>All Suppliers</span>
                  </div>
                  {allSuppliers.slice(0, supShowCount).map(s=>{
                    const sel=selSuppliers.includes(s.id);
                    return(
                      <div key={s.id} onClick={()=>toggleSupplier(s.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#f0fdfa':'#fff'}>
                        <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?'#0f766e':'#cbd5e1'}`,background:sel?'#0f766e':'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
                          {sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                        </div>
                        <span style={{fontSize:10,fontWeight:600,color:'#374151',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{s.name}</span>
                      </div>
                    );
                  })}
                  {allSuppliers.length > supShowCount && (
                    <div onClick={()=>setSupShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <span style={{fontSize:10,fontWeight:700,color:'#0891b2'}}>Load More ({allSuppliers.length - supShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Site dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setSiteDropOpen(!siteDropOpen);setSupDropOpen(false);setSiteShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selSites.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {siteLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {siteDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:180,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelSites([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selSites.length===0?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background=selSites.length===0?'#f0fdfa':'#fff'}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selSites.length===0?'#0f766e':'#cbd5e1'}`,background:selSites.length===0?'#0f766e':'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>
                      {selSites.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                    </div>
                    <span style={{fontSize:11,fontWeight:700,color:'#0f766e'}}>All Sites</span>
                  </div>
                  {allSites.slice(0, siteShowCount).map(s=>{
                    const sel=selSites.includes(s.id);
                    return(
                      <div key={s.id} onClick={()=>toggleSite(s.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#f0fdfa':'#fff'}>
                        <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?'#0f766e':'#cbd5e1'}`,background:sel?'#0f766e':'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
                          {sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                        </div>
                        <span style={{fontSize:10,fontWeight:600,color:'#374151'}}>{s.name}</span>
                      </div>
                    );
                  })}
                  {allSites.length > siteShowCount && (
                    <div onClick={()=>setSiteShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <span style={{fontSize:10,fontWeight:700,color:'#0891b2'}}>Load More ({allSites.length - siteShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
          <div style={{width:32,height:3,borderRadius:2,background:'rgba(255,255,255,0.2)',margin:'4px auto 0'}}/>
        </div>

        {/* ── SCROLLABLE BODY ── */}
        <div style={{flex:1,overflowY:'auto'}}>
          {loading&&<div style={{display:'flex',justifyContent:'center',padding:40}}><Loader2 style={{width:28,height:28,color:'#0f766e',animation:'spin 1s linear infinite'}}/></div>}
          {!loading&&data&&(
            <div style={{padding:'10px 14px'}}>
              {/* Grand Total — RIGHT AT TOP (dynamic based on filters) */}
              {(()=>{
                const gt_bill = filtered.reduce((a,s) => a + s.subtotal.bill_total, 0);
                const gt_pay = filtered.reduce((a,s) => a + s.subtotal.pay_total, 0);
                const gt_status = gt_pay - gt_bill;
                const gt_remarks = gt_status < 0 ? 'DUE' : gt_status > 0 ? 'ADVANCE' : 'SETTLED';
                return (
                <div style={{borderRadius:12,overflow:'hidden',border:'2px solid #0f766e',marginBottom:12}}>
                  <div style={{background:'#0f766e',padding:'6px 14px'}}><p style={{fontSize:10,fontWeight:900,color:'#fff',margin:0,textTransform:'uppercase',letterSpacing:'0.1em'}}>Grand Total</p></div>
                  <div style={{display:'grid',gridTemplateColumns:'1fr 100px 100px 100px 68px',gap:2,padding:'10px 12px',alignItems:'center',background:'#f0fdfa'}}>
                    <p style={{fontSize:10,fontWeight:800,color:'#0f766e',margin:0}}>All Selected Suppliers · All Selected Sites</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#7c3aed',margin:0,textAlign:'right'}}>{fmt(gt_bill)}</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#0891b2',margin:0,textAlign:'right'}}>{fmt(gt_pay)}</p>
                    <p style={{fontSize:12,fontWeight:900,color:gt_status<0?'#dc2626':gt_status>0?'#059669':'#94a3b8',margin:0,textAlign:'right'}}>{fmt(gt_status)}</p>
                    <div style={{textAlign:'center'}}><RTag r={gt_remarks}/></div>
                  </div>
                </div>
                );
              })()}

              {/* Export buttons */}
              <ExportBar
                onPDF={() => {
                  const d = [];
                  d.push({ type: 'colheader', values: ['Supplier', 'Site', 'Bill Value', 'Paid', 'Status', 'Remark'] });
                  filtered.forEach(sup => {
                    d.push({ type: 'supplier_header', values: [sup.supplier_name, `${sup.rows.length} site(s)`, '', '', '', ''] });
                    sup.rows.forEach(r => d.push({ type: 'row', values: ['', r.site_name, fmtPlain(r.bill_total), fmtPlain(r.pay_total), fmtPlain(r.status), r.remarks] }));
                    d.push({ type: 'subtotal', values: [sup.supplier_name + ' Subtotal', '', fmtPlain(sup.subtotal.bill_total), fmtPlain(sup.subtotal.pay_total), fmtPlain(sup.subtotal.status), sup.subtotal.remarks] });
                  });
                  const gt_b = filtered.reduce((a,s) => a + s.subtotal.bill_total, 0);
                  const gt_p = filtered.reduce((a,s) => a + s.subtotal.pay_total, 0);
                  const gt_s = gt_p - gt_b;
                  d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', fmtPlain(gt_b), fmtPlain(gt_p), fmtPlain(gt_s), gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
                  exportPDF(d, 'concurrent_supplier_report', 'Concurrent Supplier Report', `${dateFrom} to ${dateTo}`);
                }}
                onExcel={() => {
                  const d = [];
                  d.push({ type: 'colheader', values: ['Supplier', 'Site', 'Bill Value', 'Paid', 'Status', 'Remark'] });
                  filtered.forEach(sup => {
                    d.push({ type: 'supplier_header', values: [sup.supplier_name, `${sup.rows.length} site(s)`, '', '', '', ''] });
                    sup.rows.forEach(r => d.push({ type: 'row', values: ['', r.site_name, r.bill_total, r.pay_total, r.status, r.remarks] }));
                    d.push({ type: 'subtotal', values: [sup.supplier_name + ' Subtotal', '', sup.subtotal.bill_total, sup.subtotal.pay_total, sup.subtotal.status, sup.subtotal.remarks] });
                  });
                  const gt_b = filtered.reduce((a,s) => a + s.subtotal.bill_total, 0);
                  const gt_p = filtered.reduce((a,s) => a + s.subtotal.pay_total, 0);
                  const gt_s = gt_p - gt_b;
                  d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', gt_b, gt_p, gt_s, gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
                  exportExcel(d, 'concurrent_supplier_report');
                }}
              />

              {/* Column header - #33 */}
              <div style={{position:'sticky',top:0,zIndex:10,background:'#0f766e',borderRadius:10,padding:'8px 8px',display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,marginBottom:8}}>
                {['#','Supplier / Site','Bill Value','Paid','Status','Remark'].map((h,i)=>(
                  <div key={i} style={{fontSize:8,fontWeight:800,color:'rgba(255,255,255,0.8)',textTransform:'uppercase',letterSpacing:'0.1em',textAlign:i>1&&i<5?'right':'left',padding:'0 4px'}}>{h}</div>
                ))}
              </div>

              {filtered.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:12,padding:28}}>No suppliers found</p>}

              {filtered.map(sup=>{
                const isOpen = expanded[sup.supplier_id] === true;
                return (
                <div key={sup.supplier_id} style={{marginBottom:8}}>
                  <div style={{background:'linear-gradient(90deg,#f0fdfa,#e6fffa)',border:'1px solid #ccfbf1',borderRadius:'8px 8px 0 0',padding:'7px 12px',display:'flex',alignItems:'center',gap:7}}>
                    <div style={{width:22,height:22,borderRadius:6,background:'#0f766e',display:'flex',alignItems:'center',justifyContent:'center',fontSize:10,fontWeight:900,color:'#fff',flexShrink:0}}>{sup.supplier_name.charAt(0).toUpperCase()}</div>
                    <p style={{fontSize:11,fontWeight:800,color:'#0f766e',margin:0,flex:1,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{sup.supplier_name}</p>
                    <button onClick={()=>setExpanded(p=>({...p,[sup.supplier_id]:!isOpen}))} style={{fontSize:9,fontWeight:700,padding:'3px 10px',borderRadius:14,border:'1px solid #0f766e',background:isOpen?'#0f766e':'transparent',color:isOpen?'#fff':'#0f766e',cursor:'pointer'}}>
                      {isOpen ? '▲ Hide' : `▼ ${sup.rows.length} Sites`}
                    </button>
                  </div>

                  {/* Subtotal — always visible */}
                  <div style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'7px 8px',alignItems:'center',background:'linear-gradient(90deg,#f0fdf4,#fafafa)',border:'1px solid #e2e8f0',borderTop:'none',borderRadius:isOpen?'0':'0 0 8px 8px'}}>
                    <div style={{fontSize:8,color:'#059669',padding:'0 4px'}}>∑</div>
                    <div style={{padding:'0 4px'}}><p style={{fontSize:9,fontWeight:800,color:'#059669',margin:0,textTransform:'uppercase',letterSpacing:'0.06em'}}>Subtotal</p></div>
                    <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(sup.subtotal.bill_total)}</div>
                    <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(sup.subtotal.pay_total)}</div>
                    <div style={{fontSize:10,fontWeight:800,color:sup.subtotal.status<0?'#dc2626':sup.subtotal.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(sup.subtotal.status)}</div>
                    <div style={{padding:'0 4px'}}><RTag r={sup.subtotal.remarks}/></div>
                  </div>

                  {/* Site rows — only when expanded */}
                  {isOpen && (
                    <div style={{border:'1px solid #e2e8f0',borderTop:'none',borderRadius:'0 0 8px 8px',overflow:'hidden'}}>
                      {sup.rows.map((row,ri)=>(
                        <div key={row.site_id} onClick={()=>setDrill({supplierName:sup.supplier_name,...row})} style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'7px 8px',alignItems:'center',cursor:'pointer',background:ri%2===0?'#fff':'#fafafa',borderBottom:ri<sup.rows.length-1?'1px solid #f1f5f9':'none'}} onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background=ri%2===0?'#fff':'#fafafa'}>
                          <div style={{fontSize:9,color:'#94a3b8',padding:'0 4px'}}>{row.serial}</div>
                          <div style={{padding:'0 4px'}}><p style={{fontSize:10,fontWeight:600,color:'#475569',margin:0}}>{row.site_name}</p></div>
                          <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(row.bill_total)}</div>
                          <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(row.pay_total)}</div>
                          <div style={{fontSize:10,fontWeight:800,color:row.status<0?'#dc2626':row.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(row.status)}</div>
                          <div style={{padding:'0 4px'}}><RTag r={row.remarks}/></div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                );
              })}
              <p style={{textAlign:'center',fontSize:8,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.1em',padding:'12px 0 4px'}}>Status = Payment − Bill · Excludes internal transfers</p>
            </div>
          )}
        </div>
      </div>
      {drill&&(
        <div style={{position:'fixed',inset:0,zIndex:10000,background:'rgba(15,23,42,0.6)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={()=>setDrill(null)}>
          <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:420,margin:'0 auto',maxHeight:'65vh',background:'#fff',borderRadius:'18px 18px 0 0',overflow:'hidden',display:'flex',flexDirection:'column',animation:'slideUp 0.22s cubic-bezier(.4,0,.2,1)'}}>
            <div style={{padding:'12px 16px 10px',background:'linear-gradient(135deg,#f0fdf4,#dcfce7)',borderBottom:'1px solid #d1fae5',display:'flex',justifyContent:'space-between',alignItems:'flex-start'}}>
              <div><p style={{fontSize:11,fontWeight:800,color:'#0f766e',margin:'0 0 2px'}}>{drill.supplierName}</p><p style={{fontSize:9,color:'#64748b',margin:0}}>{drill.site_name} · Row #{drill.serial}</p></div>
              <button onClick={()=>setDrill(null)} style={{width:24,height:24,borderRadius:6,background:'rgba(0,0,0,0.06)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center'}}><X style={{width:12,height:12,color:'#64748b'}}/></button>
            </div>
            <div style={{overflowY:'auto',padding:14}}>
              {[{l:'Supplier',v:drill.supplierName,c:'#0f766e'},{l:'Site',v:drill.site_name,c:'#475569'},{l:'Bill Value',v:fmt(drill.bill_total),c:'#7c3aed'},{l:'Payments',v:fmt(drill.pay_total),c:'#0891b2'},{l:'Status',v:fmt(drill.status),c:drill.status<0?'#dc2626':'#059669'},{l:'Remark',v:drill.remarks,c:drill.remarks==='DUE'?'#dc2626':'#059669'}].map((item,i)=>(
                <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'8px 10px',borderRadius:8,background:i%2===0?'#f8fafc':'#fff',marginBottom:4}}>
                  <p style={{fontSize:10,color:'#64748b',fontWeight:600,margin:0}}>{item.l}</p><p style={{fontSize:11,fontWeight:800,color:item.c,margin:0}}>{item.v}</p>
                </div>
              ))}
              <div style={{padding:'8px 10px',borderRadius:8,background:'#f0fdfa',border:'1px solid #ccfbf1',marginTop:4}}>
                <p style={{fontSize:9,color:'#0f766e',fontWeight:700,margin:'0 0 3px',textTransform:'uppercase',letterSpacing:'0.08em'}}>Reconciliation</p>
                <p style={{fontFamily:'monospace',fontSize:10,color:'#475569',margin:0}}>Status = {fmt(drill.pay_total)} − {fmt(drill.bill_total)} = {fmt(drill.status)}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ═══ PARTY INDIVIDUAL AGGREGATE MODAL (KPI #34) ══════════════════════════════

export const PartyAggModal = ({ onClose, period }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [drill, setDrill] = useState(null);
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');
  const [selTypes, setSelTypes] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [selInds, setSelInds] = useState([]);
  const [typeDropOpen, setTypeDropOpen] = useState(false);
  const [siteDropOpen, setSiteDropOpen] = useState(false);
  const [indDropOpen, setIndDropOpen] = useState(false);
  const [typeShowCount, setTypeShowCount] = useState(4);
  const [siteShowCount, setSiteShowCount] = useState(4);
  const [indShowCount, setIndShowCount] = useState(4);

  const fetchData = useCallback((from, to) => {
    setLoading(true);
    const a = authAxios();
    const params = from && to ? `?date_from=${from}&date_to=${to}` : '';
    a.get(`/api/simple-reports/company/party-individual-aggregate${params}`)
      .then(r => setData(r.data)).catch(() => setData(null)).finally(() => setLoading(false));
  }, []);

  useEffect(() => { fetchData(dateFrom, dateTo); }, [fetchData, dateFrom, dateTo]);

  // Exclude supplier types
  const nonSupTypes = (data?.party_types || []).filter(pt => !pt.party_type.toLowerCase().includes('supplier'));
  const allTypes = nonSupTypes.map(pt => pt.party_type);
  
  // Derive all sites from all individuals' rows
  const allSitesList = [];
  const siteSet = new Set();
  nonSupTypes.forEach(pt => pt.individuals.forEach(ind => ind.rows?.forEach(r => {
    if (!siteSet.has(r.site_id)) { siteSet.add(r.site_id); allSitesList.push({ id: r.site_id, name: r.site_name }); }
  })));

  // Derive individuals based on selected party types
  const availableInds = nonSupTypes
    .filter(pt => selTypes.length === 0 || selTypes.includes(pt.party_type))
    .flatMap(pt => pt.individuals.map(ind => ({ id: ind.party_id, name: ind.party_name })));

  const RTag = ({ r }) => { const m = { DUE:['#fef2f2','#dc2626','#fecaca'], ADVANCE:['#f0fdf4','#059669','#bbf7d0'], SETTLED:['#f8fafc','#64748b','#e2e8f0'] }; const [bg,txt,bdr] = m[r]||m.SETTLED; return <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:bg,color:txt,border:`1px solid ${bdr}`,letterSpacing:'0.06em'}}>{r}</span>; };

  // Filter: party type + search + individual + site
  const filteredTypes = nonSupTypes
    .filter(pt => selTypes.length === 0 || selTypes.includes(pt.party_type))
    .map(pt => {
      let filtInds = pt.individuals
        .filter(ind => !search || ind.party_name.toLowerCase().includes(search.toLowerCase()))
        .filter(ind => selInds.length === 0 || selInds.includes(ind.party_id))
        .map(ind => {
          if (selSites.length === 0) return ind;
          const filtRows = ind.rows.filter(r => selSites.includes(r.site_id));
          if (filtRows.length === 0) return null;
          const sub = { bill_total: filtRows.reduce((a,r) => a + r.bill_total, 0), pay_total: filtRows.reduce((a,r) => a + r.pay_total, 0), status: 0, remarks: '' };
          sub.status = sub.pay_total - sub.bill_total;
          sub.remarks = sub.status < 0 ? 'DUE' : sub.status > 0 ? 'ADVANCE' : 'SETTLED';
          return { ...ind, rows: filtRows, subtotal: sub };
        })
        .filter(Boolean);
      if (filtInds.length === 0) return null;
      const sub = { bill_total: filtInds.reduce((a, i) => a + i.subtotal.bill_total, 0), pay_total: filtInds.reduce((a, i) => a + i.subtotal.pay_total, 0), status: 0, remarks: '' };
      sub.status = sub.pay_total - sub.bill_total;
      sub.remarks = sub.status < 0 ? 'DUE' : sub.status > 0 ? 'ADVANCE' : 'SETTLED';
      return { ...pt, individuals: filtInds, type_subtotal: sub };
    })
    .filter(Boolean);

  const toggleType = t => { setSelTypes(p => p.includes(t) ? p.filter(x => x !== t) : [...p, t]); setSelInds([]); };
  const toggleSite = id => setSelSites(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);
  const toggleInd = id => setSelInds(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);
  const typeLabel = selTypes.length === 0 ? 'All Party Types' : `${selTypes.length} Type${selTypes.length > 1 ? 's' : ''}`;
  const siteLabel = selSites.length === 0 ? 'All Sites' : `${selSites.length} Site${selSites.length > 1 ? 's' : ''}`;
  const indLabel = selInds.length === 0 ? 'All Individuals' : `${selInds.length} Individual${selInds.length > 1 ? 's' : ''}`;
  const COLOR = '#312e81';

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:720,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>

        {/* HEADER */}
        <div style={{background:'linear-gradient(135deg,#1e1b4b,#312e81)',padding:'14px 18px 12px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
            <div style={{display:'flex',alignItems:'center',gap:8}}>
              <span style={{fontSize:16}}>👥</span>
              <div>
                <p style={{fontSize:13,fontWeight:900,color:'#fff',margin:0}}>Concurrent Party (Except Suppliers)</p>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.55)',margin:'1px 0 0'}}>KPI #34 · {filteredTypes.length} type{filteredTypes.length!==1?'s':''}</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="modal-close-btn" style={{width:26,height:26,borderRadius:'50%',background:'rgba(255,255,255,0.18)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
              <X style={{width:13,height:13,color:'#fff'}}/>
            </button>
          </div>

          {/* Date range */}
          <div style={{display:'flex',alignItems:'center',gap:6,marginBottom:8}}>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>FROM</span>
            <input type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>TO</span>
            <input type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
          </div>

          {/* Search + Party Type dropdown */}
          <div style={{display:'flex',gap:6}}>
            <div style={{display:'flex',alignItems:'center',gap:6,background:'rgba(255,255,255,0.12)',borderRadius:8,padding:'5px 10px',border:'1px solid rgba(255,255,255,0.2)',flex:1}}>
              <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
              <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search individual…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:11,fontWeight:500,flex:1}}/>
              {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:13,lineHeight:1}}>×</button>}
            </div>

            {/* Party Type dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setTypeDropOpen(!typeDropOpen);setIndDropOpen(false);setSiteDropOpen(false);setTypeShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selTypes.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {typeLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {typeDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:200,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelTypes([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selTypes.length===0?'#f5f3ff':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f5f3ff'} onMouseLeave={e=>e.currentTarget.style.background=selTypes.length===0?'#f5f3ff':'#fff'}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selTypes.length===0?COLOR:'#cbd5e1'}`,background:selTypes.length===0?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>{selTypes.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                    <span style={{fontSize:11,fontWeight:700,color:COLOR}}>All Party Types</span>
                  </div>
                  {allTypes.slice(0, typeShowCount).map(t=>{const sel=selTypes.includes(t);const pts=getPTStyle(t);return(
                    <div key={t} onClick={()=>toggleType(t)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f5f3ff':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#f5f3ff':'#fff'}>
                      <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?COLOR:'#cbd5e1'}`,background:sel?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>{sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                      <span style={{fontSize:10,fontWeight:600,color:'#374151',textTransform:'capitalize'}}>{pts.icon} {t}</span>
                    </div>
                  );})}
                  {allTypes.length > typeShowCount && (
                    <div onClick={()=>setTypeShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <span style={{fontSize:10,fontWeight:700,color:'#6366f1'}}>Load More ({allTypes.length - typeShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Individual dropdown (dependent on party type) */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setIndDropOpen(!indDropOpen);setTypeDropOpen(false);setSiteDropOpen(false);setIndShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selInds.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {indLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {indDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:200,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelInds([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selInds.length===0?'#f5f3ff':'#fff'}}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selInds.length===0?COLOR:'#cbd5e1'}`,background:selInds.length===0?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>{selInds.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                    <span style={{fontSize:11,fontWeight:700,color:COLOR}}>All Individuals</span>
                  </div>
                  {availableInds.slice(0, indShowCount).map(ind=>{const sel=selInds.includes(ind.id);return(
                    <div key={ind.id} onClick={()=>toggleInd(ind.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f5f3ff':'#fff'}}>
                      <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?COLOR:'#cbd5e1'}`,background:sel?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>{sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                      <span style={{fontSize:10,fontWeight:600,color:'#374151'}}>{ind.name}</span>
                    </div>
                  );})}
                  {availableInds.length > indShowCount && (
                    <div onClick={()=>setIndShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}}>
                      <span style={{fontSize:10,fontWeight:700,color:'#6366f1'}}>Load More ({availableInds.length - indShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Site dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setSiteDropOpen(!siteDropOpen);setTypeDropOpen(false);setIndDropOpen(false);setSiteShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selSites.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {siteLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {siteDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:180,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelSites([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selSites.length===0?'#f5f3ff':'#fff'}}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selSites.length===0?COLOR:'#cbd5e1'}`,background:selSites.length===0?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>{selSites.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                    <span style={{fontSize:11,fontWeight:700,color:COLOR}}>All Sites</span>
                  </div>
                  {allSitesList.slice(0, siteShowCount).map(s=>{const sel=selSites.includes(s.id);return(
                    <div key={s.id} onClick={()=>toggleSite(s.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f5f3ff':'#fff'}}>
                      <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?COLOR:'#cbd5e1'}`,background:sel?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>{sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                      <span style={{fontSize:10,fontWeight:600,color:'#374151'}}>{s.name}</span>
                    </div>
                  );})}
                  {allSitesList.length > siteShowCount && (
                    <div onClick={()=>setSiteShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}}>
                      <span style={{fontSize:10,fontWeight:700,color:'#6366f1'}}>Load More ({allSitesList.length - siteShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
          <div style={{width:32,height:3,borderRadius:2,background:'rgba(255,255,255,0.2)',margin:'8px auto 0'}}/>
        </div>

        {/* BODY */}
        <div style={{flex:1,overflowY:'auto'}}>
          {loading&&<div style={{display:'flex',justifyContent:'center',padding:40}}><Loader2 style={{width:28,height:28,color:COLOR,animation:'spin 1s linear infinite'}}/></div>}
          {!loading&&data&&(
            <div style={{padding:'10px 14px'}}>
              {/* Dynamic Grand Total */}
              {(()=>{
                const gt_b = filteredTypes.reduce((a,t) => a + t.type_subtotal.bill_total, 0);
                const gt_p = filteredTypes.reduce((a,t) => a + t.type_subtotal.pay_total, 0);
                const gt_s = gt_p - gt_b;
                const gt_r = gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED';
                return (
                <div style={{borderRadius:12,overflow:'hidden',border:`2px solid ${COLOR}`,marginBottom:12}}>
                  <div style={{background:COLOR,padding:'6px 14px'}}><p style={{fontSize:10,fontWeight:900,color:'#fff',margin:0,textTransform:'uppercase',letterSpacing:'0.1em'}}>Grand Total</p></div>
                  <div style={{display:'grid',gridTemplateColumns:'1fr 100px 100px 100px 68px',gap:2,padding:'10px 12px',alignItems:'center',background:'#f5f3ff'}}>
                    <p style={{fontSize:10,fontWeight:800,color:COLOR,margin:0}}>All Selected Types · All Individuals</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#7c3aed',margin:0,textAlign:'right'}}>{fmt(gt_b)}</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#0891b2',margin:0,textAlign:'right'}}>{fmt(gt_p)}</p>
                    <p style={{fontSize:12,fontWeight:900,color:gt_s<0?'#dc2626':gt_s>0?'#059669':'#94a3b8',margin:0,textAlign:'right'}}>{fmt(gt_s)}</p>
                    <div style={{textAlign:'center'}}><RTag r={gt_r}/></div>
                  </div>
                </div>
                );
              })()}

              {/* Export */}
              <ExportBar
                onPDF={() => {
                  const d = [];
                  d.push({ type: 'colheader', values: ['Party Type', 'Individual', 'Bill Value', 'Paid', 'Status', 'Remark'] });
                  filteredTypes.forEach(pt => {
                    const pts = getPTStyle(pt.party_type);
                    d.push({ type: 'site_header', values: [`${pts.icon} ${pt.party_type}`, `${pt.individuals.length} individual(s)`, '', '', '', ''] });
                    pt.individuals.forEach(ind => d.push({ type: 'row', values: ['', ind.party_name, fmtPlain(ind.subtotal.bill_total), fmtPlain(ind.subtotal.pay_total), fmtPlain(ind.subtotal.status), ind.subtotal.remarks] }));
                    d.push({ type: 'subtotal', values: [`${pt.party_type} Total`, '', fmtPlain(pt.type_subtotal.bill_total), fmtPlain(pt.type_subtotal.pay_total), fmtPlain(pt.type_subtotal.status), pt.type_subtotal.remarks] });
                  });
                  const gt_b = filteredTypes.reduce((a,t) => a + t.type_subtotal.bill_total, 0);
                  const gt_p = filteredTypes.reduce((a,t) => a + t.type_subtotal.pay_total, 0);
                  const gt_s = gt_p - gt_b;
                  d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', fmtPlain(gt_b), fmtPlain(gt_p), fmtPlain(gt_s), gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
                  exportPDF(d, 'concurrent_party_report', 'Concurrent Party (Except Suppliers)', `${dateFrom} to ${dateTo}`);
                }}
                onExcel={() => {
                  const d = [];
                  d.push({ type: 'colheader', values: ['Party Type', 'Individual', 'Bill Value', 'Paid', 'Status', 'Remark'] });
                  filteredTypes.forEach(pt => {
                    d.push({ type: 'site_header', values: [pt.party_type, `${pt.individuals.length} individual(s)`, '', '', '', ''] });
                    pt.individuals.forEach(ind => d.push({ type: 'row', values: ['', ind.party_name, ind.subtotal.bill_total, ind.subtotal.pay_total, ind.subtotal.status, ind.subtotal.remarks] }));
                    d.push({ type: 'subtotal', values: [`${pt.party_type} Total`, '', pt.type_subtotal.bill_total, pt.type_subtotal.pay_total, pt.type_subtotal.status, pt.type_subtotal.remarks] });
                  });
                  const gt_b = filteredTypes.reduce((a,t) => a + t.type_subtotal.bill_total, 0);
                  const gt_p = filteredTypes.reduce((a,t) => a + t.type_subtotal.pay_total, 0);
                  const gt_s = gt_p - gt_b;
                  d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', gt_b, gt_p, gt_s, gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
                  exportExcel(d, 'concurrent_party_report');
                }}
              />

              {/* Column header */}
              <div style={{position:'sticky',top:0,zIndex:10,background:COLOR,borderRadius:10,padding:'8px 8px',display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,marginBottom:8}}>
                {['#','Individual','Bill Value','Paid','Status','Remark'].map((h,i)=>(
                  <div key={i} style={{fontSize:8,fontWeight:800,color:'rgba(255,255,255,0.8)',textTransform:'uppercase',letterSpacing:'0.1em',textAlign:i>1&&i<5?'right':'left',padding:'0 4px'}}>{h}</div>
                ))}
              </div>

              {filteredTypes.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:12,padding:28}}>No matching parties</p>}

              {filteredTypes.map(ptData => {
                const pts = getPTStyle(ptData.party_type);
                const isOpen = expanded[ptData.party_type] === true;
                return (
                <div key={ptData.party_type} style={{marginBottom:10}}>
                  {/* Party Type header */}
                  <div style={{background:pts.bg,border:`1.5px solid ${pts.border}`,borderRadius:'8px 8px 0 0',padding:'8px 12px',display:'flex',alignItems:'center',gap:8}}>
                    <span style={{fontSize:14}}>{pts.icon}</span>
                    <p style={{fontSize:12,fontWeight:800,color:pts.color,margin:0,flex:1,textTransform:'capitalize'}}>{ptData.party_type}</p>
                    <button onClick={()=>setExpanded(p=>({...p,[ptData.party_type]:!isOpen}))} style={{fontSize:9,fontWeight:700,padding:'3px 10px',borderRadius:14,border:`1px solid ${pts.color}`,background:isOpen?pts.color:'transparent',color:isOpen?'#fff':pts.color,cursor:'pointer'}}>
                      {isOpen ? '▲ Hide' : `▼ ${ptData.individuals.length} Individuals`}
                    </button>
                  </div>

                  {/* Type subtotal — always visible */}
                  <div style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'7px 8px',alignItems:'center',background:pts.bg,border:`1px solid ${pts.border}`,borderTop:'none',borderRadius:isOpen?'0':'0 0 8px 8px'}}>
                    <div style={{fontSize:8,color:pts.color,padding:'0 4px'}}>∑</div>
                    <div style={{padding:'0 4px'}}><p style={{fontSize:9,fontWeight:800,color:pts.color,margin:0,textTransform:'uppercase',letterSpacing:'0.06em'}}>{ptData.party_type} Total</p></div>
                    <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(ptData.type_subtotal.bill_total)}</div>
                    <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(ptData.type_subtotal.pay_total)}</div>
                    <div style={{fontSize:10,fontWeight:800,color:ptData.type_subtotal.status<0?'#dc2626':ptData.type_subtotal.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(ptData.type_subtotal.status)}</div>
                    <div style={{padding:'0 4px'}}><RTag r={ptData.type_subtotal.remarks}/></div>
                  </div>

                  {/* Individuals — only when expanded */}
                  {isOpen && (
                    <div style={{border:`1px solid ${pts.border}`,borderTop:'none',borderRadius:'0 0 8px 8px',overflow:'hidden'}}>
                      {ptData.individuals.map((ind, ii) => (
                        <div key={ind.party_id} onClick={()=>setDrill({partyName:ind.party_name,partyType:ptData.party_type,...ind.subtotal})} style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'7px 8px',alignItems:'center',cursor:'pointer',background:ii%2===0?'#fff':'#fafafa',borderBottom:ii<ptData.individuals.length-1?'1px solid #f1f5f9':'none'}} onMouseEnter={e=>e.currentTarget.style.background='#f5f3ff'} onMouseLeave={e=>e.currentTarget.style.background=ii%2===0?'#fff':'#fafafa'}>
                          <div style={{fontSize:9,color:'#94a3b8',padding:'0 4px'}}>{ii+1}</div>
                          <div style={{padding:'0 4px',display:'flex',alignItems:'center',gap:6}}>
                            <div style={{width:20,height:20,borderRadius:5,background:pts.color,display:'flex',alignItems:'center',justifyContent:'center',fontSize:9,fontWeight:900,color:'#fff',flexShrink:0}}>{ind.party_name.charAt(0).toUpperCase()}</div>
                            <p style={{fontSize:10,fontWeight:600,color:'#475569',margin:0}}>{ind.party_name}</p>
                          </div>
                          <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(ind.subtotal.bill_total)}</div>
                          <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(ind.subtotal.pay_total)}</div>
                          <div style={{fontSize:10,fontWeight:800,color:ind.subtotal.status<0?'#dc2626':ind.subtotal.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(ind.subtotal.status)}</div>
                          <div style={{padding:'0 4px'}}><RTag r={ind.subtotal.remarks}/></div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                );
              })}
              <p style={{textAlign:'center',fontSize:8,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.1em',padding:'12px 0 4px'}}>Status = Payment − Bill · Excludes site-to-site transfers</p>
            </div>
          )}
        </div>
      </div>

      {/* Drill panel */}
      {drill&&(
        <div style={{position:'fixed',inset:0,zIndex:10000,background:'rgba(15,23,42,0.6)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={()=>setDrill(null)}>
          <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:420,margin:'0 auto',maxHeight:'65vh',background:'#fff',borderRadius:'18px 18px 0 0',overflow:'hidden',display:'flex',flexDirection:'column',animation:'slideUp 0.22s cubic-bezier(.4,0,.2,1)'}}>
            {(()=>{const dpts=getPTStyle(drill.partyType);return(<>
              <div style={{padding:'12px 16px 10px',background:dpts.bg,borderBottom:`1px solid ${dpts.border}`,display:'flex',justifyContent:'space-between',alignItems:'flex-start'}}>
                <div><p style={{fontSize:9,fontWeight:700,color:dpts.color,margin:'0 0 2px',textTransform:'capitalize'}}>{dpts.icon} {drill.partyType}</p><p style={{fontSize:11,fontWeight:800,color:'#0f172a',margin:0}}>{drill.partyName}</p></div>
                <button onClick={()=>setDrill(null)} style={{width:24,height:24,borderRadius:'50%',background:'rgba(0,0,0,0.06)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center'}}><X style={{width:12,height:12,color:'#64748b'}}/></button>
              </div>
              <div style={{overflowY:'auto',padding:14}}>
                {[{l:'Party Type',v:drill.partyType,c:dpts.color},{l:'Individual',v:drill.partyName,c:'#0f172a'},{l:'Bill Value',v:fmt(drill.bill_total),c:'#7c3aed'},{l:'Payments',v:fmt(drill.pay_total),c:'#0891b2'},{l:'Status',v:fmt(drill.status),c:drill.status<0?'#dc2626':'#059669'},{l:'Remark',v:drill.remarks,c:drill.remarks==='DUE'?'#dc2626':'#059669'}].map((item,i)=>(
                  <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'8px 10px',borderRadius:8,background:i%2===0?'#f8fafc':'#fff',marginBottom:4}}>
                    <p style={{fontSize:10,color:'#64748b',fontWeight:600,margin:0}}>{item.l}</p><p style={{fontSize:11,fontWeight:800,color:item.c,margin:0,textTransform:'capitalize'}}>{item.v}</p>
                  </div>
                ))}
              </div>
            </>);})()}
          </div>
        </div>
      )}
    </div>
  );
};

// ═══ CONCURRENT SUPPLIER MODAL (KPI #35) ═════════════════════════════════════

export const ConcurrentSupplierModal = ({ onClose, period }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [drill, setDrill] = useState(null);
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');
  const [selSuppliers, setSelSuppliers] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [supDropOpen, setSupDropOpen] = useState(false);
  const [siteDropOpen, setSiteDropOpen] = useState(false);
  const [supShowCount, setSupShowCount] = useState(4);
  const [siteShowCount, setSiteShowCount] = useState(4);

  const fetchData = useCallback((from, to) => {
    setLoading(true);
    const a = authAxios();
    const params = from && to ? `?date_from=${from}&date_to=${to}` : '';
    a.get(`/api/simple-reports/company/concurrent-suppliers${params}`)
      .then(r => setData(r.data)).catch(() => setData(null)).finally(() => setLoading(false));
  }, []);

  useEffect(() => { fetchData(dateFrom, dateTo); }, [fetchData, dateFrom, dateTo]);

  // Pivot: supplier→site_breakdown to site→suppliers
  const allSitesList = data?.all_sites || [];
  const allSuppliersList = (data?.suppliers || []).map(s => ({ id: s.supplier_id, name: s.supplier_name }));

  const siteGroups = (allSitesList)
    .filter(site => selSites.length === 0 || selSites.includes(site.id))
    .filter(site => !search || site.name.toLowerCase().includes(search.toLowerCase()))
    .map(site => {
      const suppliers = (data?.suppliers || [])
        .filter(sup => {
          if (selSuppliers.length > 0 && !selSuppliers.includes(sup.supplier_id)) return false;
          return (sup.site_breakdown || []).some(sb => sb.site_id === site.id);
        })
        .map(sup => {
          const sb = (sup.site_breakdown || []).find(sb => sb.site_id === site.id);
          return { supplier_id: sup.supplier_id, supplier_name: sup.supplier_name, bill_total: sb?.bill_total || 0, pay_total: sb?.pay_total || 0, status: sb?.status || 0, remarks: sb?.remarks || 'SETTLED' };
        });
      if (suppliers.length === 0) return null;
      const subtotal = { bill_total: suppliers.reduce((a, s) => a + s.bill_total, 0), pay_total: suppliers.reduce((a, s) => a + s.pay_total, 0), status: 0, remarks: '' };
      subtotal.status = subtotal.pay_total - subtotal.bill_total;
      subtotal.remarks = subtotal.status < 0 ? 'DUE' : subtotal.status > 0 ? 'ADVANCE' : 'SETTLED';
      return { ...site, suppliers, subtotal };
    })
    .filter(Boolean);

  const toggleSupplier = id => setSelSuppliers(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);
  const toggleSite = id => setSelSites(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);
  const RTag = ({ r }) => { const m = { DUE:['#fef2f2','#dc2626','#fecaca'], ADVANCE:['#f0fdf4','#059669','#bbf7d0'], SETTLED:['#f8fafc','#64748b','#e2e8f0'] }; const [bg,txt,bdr] = m[r]||m.SETTLED; return <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:bg,color:txt,border:`1px solid ${bdr}`,letterSpacing:'0.06em'}}>{r}</span>; };
  const supLabel = selSuppliers.length === 0 ? 'All Suppliers' : `${selSuppliers.length} Supplier${selSuppliers.length>1?'s':''}`;
  const siteLabel = selSites.length === 0 ? 'All Sites' : `${selSites.length} Site${selSites.length>1?'s':''}`;
  const COLOR = '#0f766e';

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:720,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>

        {/* HEADER */}
        <div style={{background:`linear-gradient(135deg,${COLOR},#0891b2)`,padding:'14px 18px 12px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
            <div style={{display:'flex',alignItems:'center',gap:8}}>
              <span style={{fontSize:16}}>🏗️</span>
              <div>
                <p style={{fontSize:13,fontWeight:900,color:'#fff',margin:0}}>Concurrent Site Report</p>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.55)',margin:'1px 0 0'}}>KPI #35 · Site-wise · {siteGroups.length} site{siteGroups.length!==1?'s':''}</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="modal-close-btn" style={{width:26,height:26,borderRadius:'50%',background:'rgba(255,255,255,0.18)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
              <X style={{width:13,height:13,color:'#fff'}}/>
            </button>
          </div>

          {/* Date range */}
          <div style={{display:'flex',alignItems:'center',gap:6,marginBottom:8}}>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>FROM</span>
            <input type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>TO</span>
            <input type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
          </div>

          {/* Search + Dropdowns */}
          <div style={{display:'flex',gap:6,marginBottom:6}}>
            <div style={{display:'flex',alignItems:'center',gap:6,background:'rgba(255,255,255,0.12)',borderRadius:8,padding:'5px 10px',border:'1px solid rgba(255,255,255,0.2)',flex:1}}>
              <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
              <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search site…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:11,fontWeight:500,flex:1}}/>
              {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:13,lineHeight:1}}>×</button>}
            </div>

            {/* Supplier dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setSupDropOpen(!supDropOpen);setSiteDropOpen(false);setSupShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selSuppliers.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {supLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {supDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:200,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelSuppliers([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selSuppliers.length===0?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background=selSuppliers.length===0?'#f0fdfa':'#fff'}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selSuppliers.length===0?COLOR:'#cbd5e1'}`,background:selSuppliers.length===0?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>{selSuppliers.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                    <span style={{fontSize:11,fontWeight:700,color:COLOR}}>All Suppliers</span>
                  </div>
                  {allSuppliersList.slice(0, supShowCount).map(s=>{const sel=selSuppliers.includes(s.id);return(
                    <div key={s.id} onClick={()=>toggleSupplier(s.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#f0fdfa':'#fff'}>
                      <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?COLOR:'#cbd5e1'}`,background:sel?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>{sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                      <span style={{fontSize:10,fontWeight:600,color:'#374151',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{s.name}</span>
                    </div>
                  );})}
                  {allSuppliersList.length > supShowCount && (
                    <div onClick={()=>setSupShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <span style={{fontSize:10,fontWeight:700,color:'#0891b2'}}>Load More ({allSuppliersList.length - supShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Site dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setSiteDropOpen(!siteDropOpen);setSupDropOpen(false);setSiteShowCount(4);}} style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selSites.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {siteLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {siteDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:180,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelSites([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selSites.length===0?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background=selSites.length===0?'#f0fdfa':'#fff'}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selSites.length===0?COLOR:'#cbd5e1'}`,background:selSites.length===0?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>{selSites.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                    <span style={{fontSize:11,fontWeight:700,color:COLOR}}>All Sites</span>
                  </div>
                  {allSitesList.slice(0, siteShowCount).map(s=>{const sel=selSites.includes(s.id);return(
                    <div key={s.id} onClick={()=>toggleSite(s.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#f0fdfa':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#f0fdfa':'#fff'}>
                      <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?COLOR:'#cbd5e1'}`,background:sel?COLOR:'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>{sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}</div>
                      <span style={{fontSize:10,fontWeight:600,color:'#374151'}}>{s.name}</span>
                    </div>
                  );})}
                  {allSitesList.length > siteShowCount && (
                    <div onClick={()=>setSiteShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}} onMouseEnter={e=>e.currentTarget.style.background='#f8fafc'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                      <span style={{fontSize:10,fontWeight:700,color:'#0891b2'}}>Load More ({allSitesList.length - siteShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
          <div style={{width:32,height:3,borderRadius:2,background:'rgba(255,255,255,0.2)',margin:'4px auto 0'}}/>
        </div>

        {/* BODY */}
        <div style={{flex:1,overflowY:'auto'}}>
          {loading&&<div style={{display:'flex',justifyContent:'center',padding:40}}><Loader2 style={{width:28,height:28,color:COLOR,animation:'spin 1s linear infinite'}}/></div>}
          {!loading&&data&&(
            <div style={{padding:'10px 14px'}}>
              {/* Grand Total at TOP (dynamic based on filters) */}
              {(()=>{
                const gt_bill = siteGroups.reduce((a,s) => a + s.subtotal.bill_total, 0);
                const gt_pay = siteGroups.reduce((a,s) => a + s.subtotal.pay_total, 0);
                const gt_status = gt_pay - gt_bill;
                const gt_remarks = gt_status < 0 ? 'DUE' : gt_status > 0 ? 'ADVANCE' : 'SETTLED';
                return (
                <div style={{borderRadius:12,overflow:'hidden',border:`2px solid ${COLOR}`,marginBottom:12}}>
                  <div style={{background:COLOR,padding:'6px 14px'}}><p style={{fontSize:10,fontWeight:900,color:'#fff',margin:0,textTransform:'uppercase',letterSpacing:'0.1em'}}>Grand Total</p></div>
                  <div style={{display:'grid',gridTemplateColumns:'1fr 100px 100px 100px 68px',gap:2,padding:'10px 12px',alignItems:'center',background:'#f0fdfa'}}>
                    <p style={{fontSize:10,fontWeight:800,color:COLOR,margin:0}}>All Selected Sites · All Selected Suppliers</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#7c3aed',margin:0,textAlign:'right'}}>{fmt(gt_bill)}</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#0891b2',margin:0,textAlign:'right'}}>{fmt(gt_pay)}</p>
                    <p style={{fontSize:12,fontWeight:900,color:gt_status<0?'#dc2626':gt_status>0?'#059669':'#94a3b8',margin:0,textAlign:'right'}}>{fmt(gt_status)}</p>
                    <div style={{textAlign:'center'}}><RTag r={gt_remarks}/></div>
                  </div>
                </div>
                );
              })()}

              {/* Export buttons */}
              <ExportBar
                onPDF={() => {
                  const d = [];
                  d.push({ type: 'colheader', values: ['Site', 'Supplier', 'Bill Value', 'Paid', 'Status', 'Remark'] });
                  siteGroups.forEach(site => {
                    d.push({ type: 'site_header', values: [site.name, `${site.suppliers.length} supplier(s)`, '', '', '', ''] });
                    site.suppliers.forEach(s => d.push({ type: 'row', values: ['', s.supplier_name, fmtPlain(s.bill_total), fmtPlain(s.pay_total), fmtPlain(s.status), s.remarks] }));
                    d.push({ type: 'subtotal', values: [site.name + ' Total', '', fmtPlain(site.subtotal.bill_total), fmtPlain(site.subtotal.pay_total), fmtPlain(site.subtotal.status), site.subtotal.remarks] });
                  });
                  const gt_b = siteGroups.reduce((a,s) => a + s.subtotal.bill_total, 0);
                  const gt_p = siteGroups.reduce((a,s) => a + s.subtotal.pay_total, 0);
                  const gt_s = gt_p - gt_b;
                  d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', fmtPlain(gt_b), fmtPlain(gt_p), fmtPlain(gt_s), gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
                  exportPDF(d, 'concurrent_site_report', 'Concurrent Site Report', `${dateFrom} to ${dateTo}`);
                }}
                onExcel={() => {
                  const d = [];
                  d.push({ type: 'colheader', values: ['Site', 'Supplier', 'Bill Value', 'Paid', 'Status', 'Remark'] });
                  siteGroups.forEach(site => {
                    d.push({ type: 'site_header', values: [site.name, `${site.suppliers.length} supplier(s)`, '', '', '', ''] });
                    site.suppliers.forEach(s => d.push({ type: 'row', values: ['', s.supplier_name, s.bill_total, s.pay_total, s.status, s.remarks] }));
                    d.push({ type: 'subtotal', values: [site.name + ' Total', '', site.subtotal.bill_total, site.subtotal.pay_total, site.subtotal.status, site.subtotal.remarks] });
                  });
                  const gt_b = siteGroups.reduce((a,s) => a + s.subtotal.bill_total, 0);
                  const gt_p = siteGroups.reduce((a,s) => a + s.subtotal.pay_total, 0);
                  const gt_s = gt_p - gt_b;
                  d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', gt_b, gt_p, gt_s, gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
                  exportExcel(d, 'concurrent_site_report');
                }}
              />

              {/* Column header */}
              <div style={{position:'sticky',top:0,zIndex:10,background:COLOR,borderRadius:10,padding:'8px 8px',display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,marginBottom:8}}>
                {['#','Supplier','Bill Value','Paid','Status','Remark'].map((h,i)=>(
                  <div key={i} style={{fontSize:8,fontWeight:800,color:'rgba(255,255,255,0.8)',textTransform:'uppercase',letterSpacing:'0.1em',textAlign:i>1&&i<5?'right':'left',padding:'0 4px'}}>{h}</div>
                ))}
              </div>

              {siteGroups.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:12,padding:28}}>No data found</p>}

              {siteGroups.map(site => {
                const isOpen = expanded[site.id] === true;
                return (
                  <div key={site.id} style={{marginBottom:10}}>
                    {/* Site header */}
                    <div style={{background:'linear-gradient(90deg,#f0fdfa,#e6fffa)',border:'1px solid #ccfbf1',borderRadius:'8px 8px 0 0',padding:'8px 12px',display:'flex',alignItems:'center',gap:8}}>
                      <div style={{width:24,height:24,borderRadius:6,background:COLOR,display:'flex',alignItems:'center',justifyContent:'center',fontSize:11,fontWeight:900,color:'#fff',flexShrink:0}}>{site.name.charAt(0)}</div>
                      <p style={{fontSize:12,fontWeight:800,color:COLOR,margin:0,flex:1}}>{site.name}</p>
                      <button onClick={()=>setExpanded(p=>({...p,[site.id]:!isOpen}))} style={{fontSize:9,fontWeight:700,padding:'3px 10px',borderRadius:14,border:`1px solid ${COLOR}`,background:isOpen?COLOR:'transparent',color:isOpen?'#fff':COLOR,cursor:'pointer',display:'flex',alignItems:'center',gap:4}}>
                        {isOpen ? '▲ Hide' : `▼ ${site.suppliers.length} Suppliers`}
                      </button>
                    </div>

                    {/* Site subtotal — always visible */}
                    <div style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'7px 8px',alignItems:'center',background:'linear-gradient(90deg,#f0fdf4,#fafafa)',border:'1px solid #e2e8f0',borderTop:isOpen?'none':'1px solid #e2e8f0',borderRadius:isOpen?'0':'0 0 8px 8px'}}>
                      <div style={{fontSize:8,color:'#059669',padding:'0 4px'}}>∑</div>
                      <div style={{padding:'0 4px'}}><p style={{fontSize:9,fontWeight:800,color:'#059669',margin:0,textTransform:'uppercase',letterSpacing:'0.06em'}}>{site.name} Total</p></div>
                      <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(site.subtotal.bill_total)}</div>
                      <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(site.subtotal.pay_total)}</div>
                      <div style={{fontSize:10,fontWeight:800,color:site.subtotal.status<0?'#dc2626':site.subtotal.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(site.subtotal.status)}</div>
                      <div style={{padding:'0 4px'}}><RTag r={site.subtotal.remarks}/></div>
                    </div>

                    {/* Suppliers list — only when expanded */}
                    {isOpen && (
                      <div style={{border:'1px solid #e2e8f0',borderTop:'none',borderRadius:'0 0 8px 8px',overflow:'hidden'}}>
                        {site.suppliers.map((sup, si) => (
                          <div key={sup.supplier_id} onClick={()=>setDrill({siteName:site.name,...sup})} style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'7px 8px',alignItems:'center',cursor:'pointer',background:si%2===0?'#fff':'#fafafa',borderBottom:si<site.suppliers.length-1?'1px solid #f1f5f9':'none'}} onMouseEnter={e=>e.currentTarget.style.background='#f0fdfa'} onMouseLeave={e=>e.currentTarget.style.background=si%2===0?'#fff':'#fafafa'}>
                            <div style={{fontSize:9,color:'#94a3b8',padding:'0 4px'}}>{si+1}</div>
                            <div style={{padding:'0 4px'}}><p style={{fontSize:10,fontWeight:600,color:'#475569',margin:0}}>{sup.supplier_name}</p></div>
                            <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(sup.bill_total)}</div>
                            <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(sup.pay_total)}</div>
                            <div style={{fontSize:10,fontWeight:800,color:sup.status<0?'#dc2626':sup.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(sup.status)}</div>
                            <div style={{padding:'0 4px'}}><RTag r={sup.remarks}/></div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
              <p style={{textAlign:'center',fontSize:8,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.1em',padding:'12px 0 4px'}}>Status = Payment − Bill · Excludes transfer bills</p>
            </div>
          )}
        </div>
      </div>

      {/* Drill panel */}
      {drill&&(
        <div style={{position:'fixed',inset:0,zIndex:10000,background:'rgba(15,23,42,0.6)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={()=>setDrill(null)}>
          <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:420,margin:'0 auto',maxHeight:'65vh',background:'#fff',borderRadius:'18px 18px 0 0',overflow:'hidden',display:'flex',flexDirection:'column',animation:'slideUp 0.22s cubic-bezier(.4,0,.2,1)'}}>
            <div style={{padding:'12px 16px 10px',background:'linear-gradient(135deg,#f0fdf4,#dcfce7)',borderBottom:'1px solid #d1fae5',display:'flex',justifyContent:'space-between',alignItems:'flex-start'}}>
              <div><p style={{fontSize:11,fontWeight:800,color:COLOR,margin:'0 0 2px'}}>{drill.supplier_name}</p><p style={{fontSize:9,color:'#64748b',margin:0}}>{drill.siteName}</p></div>
              <button onClick={()=>setDrill(null)} style={{width:24,height:24,borderRadius:'50%',background:'rgba(0,0,0,0.06)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center'}}><X style={{width:12,height:12,color:'#64748b'}}/></button>
            </div>
            <div style={{overflowY:'auto',padding:14}}>
              {[{l:'Site',v:drill.siteName,c:COLOR},{l:'Supplier',v:drill.supplier_name,c:'#475569'},{l:'Bill Value',v:fmt(drill.bill_total),c:'#7c3aed'},{l:'Payments',v:fmt(drill.pay_total),c:'#0891b2'},{l:'Status',v:fmt(drill.status),c:drill.status<0?'#dc2626':'#059669'},{l:'Remark',v:drill.remarks,c:drill.remarks==='DUE'?'#dc2626':'#059669'}].map((item,i)=>(
                <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'8px 10px',borderRadius:8,background:i%2===0?'#f8fafc':'#fff',marginBottom:4}}>
                  <p style={{fontSize:10,color:'#64748b',fontWeight:600,margin:0}}>{item.l}</p><p style={{fontSize:11,fontWeight:800,color:item.c,margin:0}}>{item.v}</p>
                </div>
              ))}
              <div style={{padding:'8px 10px',borderRadius:8,background:'#f0fdfa',border:'1px solid #ccfbf1',marginTop:4}}>
                <p style={{fontSize:9,color:COLOR,fontWeight:700,margin:'0 0 3px',textTransform:'uppercase',letterSpacing:'0.08em'}}>Reconciliation</p>
                <p style={{fontFamily:'monospace',fontSize:10,color:'#475569',margin:0}}>Status = {fmt(drill.pay_total)} − {fmt(drill.bill_total)} = {fmt(drill.status)}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ═══ CONCURRENT PARTY MODAL (KPI #36) ════════════════════════════════════════

export const ConcurrentPartyModal = ({ onClose, period }) => {
  const { data, loading, selSites, toggleSite, selectAll } = useConcurrentData('concurrent-parties', period);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [drill, setDrill] = useState(null);
  const COLOR = '#4f46e5';
  const getPTC = pt => ({supplier:'#0f766e',staff:'#7c3aed',lender:'#ca8a04',contractor:'#0891b2',labour:'#ea580c'}[pt?.toLowerCase()]||'#475569');
  const filtered = (data?.parties||[]).filter(p=>!search||p.party_name.toLowerCase().includes(search.toLowerCase()));

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>
        <div style={{background:`linear-gradient(135deg,${COLOR},#7c3aed)`,padding:'18px 20px 12px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
            <div style={{display:'flex',alignItems:'center',gap:10}}>
              <span style={{fontSize:20}}>👥</span>
              <div><p style={{fontSize:14,fontWeight:900,color:'#fff',margin:0}}>Concurrent Party</p><p style={{fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0'}}>KPI #36 · {data?.period?.from} → {data?.period?.to} · {filtered.length} parties</p></div>
            </div>
            <button onClick={onClose} data-testid="modal-close-btn" style={{padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer'}}><X style={{width:16,height:16,color:'#fff'}}/></button>
          </div>
          <SiteFilterBar allSites={data?.all_sites||[]} selSites={selSites} toggleSite={toggleSite} selectAll={selectAll}/>
          <div style={{display:'flex',alignItems:'center',gap:8,background:'rgba(255,255,255,0.12)',borderRadius:9,padding:'6px 12px',border:'1px solid rgba(255,255,255,0.2)'}}>
            <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search party name…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:12,flex:1}}/>
            {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:14}}>×</button>}
          </div>
          <div style={{width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'10px auto 0'}}/>
        </div>
        <div style={{flex:1,overflowY:'auto',padding:'12px 16px'}}>
          {loading&&<div style={{display:'flex',justifyContent:'center',padding:40}}><Loader2 style={{width:26,height:26,color:COLOR,animation:'spin 1s linear infinite'}}/></div>}
          {!loading&&data&&(<>
            {data.grand_total&&<GrandBanner gt={data.grand_total} color={COLOR} title="Grand Total — All Parties"/>}
            <ConcTableHdr color={COLOR}/>
            {filtered.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:13,padding:24}}>No parties found</p>}
            {filtered.map(pty=>{const isExp=expanded[pty.party_id];const ptc=getPTC(pty.party_type);return(
              <div key={pty.party_id} style={{marginBottom:6,borderRadius:10,overflow:'hidden',border:'1px solid #e2e8f0'}}>
                <div onClick={()=>setDrill(pty)} style={{display:'grid',gridTemplateColumns:'30px 1fr 105px 105px 105px 70px',gap:2,padding:'10px 14px',alignItems:'center',background:'#fff',cursor:'pointer'}} onMouseEnter={e=>e.currentTarget.style.background='#f5f3ff'} onMouseLeave={e=>e.currentTarget.style.background='#fff'}>
                  <p style={{fontSize:10,color:'#94a3b8',margin:0,padding:'0 3px'}}>{pty.serial}</p>
                  <div style={{padding:'0 4px'}}>
                    <p style={{fontSize:12,fontWeight:700,color:'#0f172a',margin:0}}>{pty.party_name}</p>
                    <div style={{display:'flex',alignItems:'center',gap:5}}>
                      <span style={{fontSize:8,fontWeight:800,padding:'1px 6px',borderRadius:12,background:`${ptc}18`,color:ptc,textTransform:'uppercase'}}>{pty.party_type}</span>
                      <button onClick={e=>{e.stopPropagation();setExpanded(p=>({...p,[pty.party_id]:!isExp}));}} style={{fontSize:9,color:COLOR,background:'none',border:'none',cursor:'pointer',padding:0,fontWeight:700}}>{isExp?'▲':`▼ ${pty.site_breakdown?.length||0} site(s)`}</button>
                    </div>
                  </div>
                  <p style={{fontSize:11,fontWeight:700,color:'#7c3aed',margin:0,textAlign:'right',padding:'0 3px'}}>{fmt(pty.bill_total)}</p>
                  <p style={{fontSize:11,fontWeight:700,color:'#0891b2',margin:0,textAlign:'right',padding:'0 3px'}}>{fmt(pty.pay_total)}</p>
                  <p style={{fontSize:11,fontWeight:800,color:pty.status<0?'#dc2626':pty.status>0?'#059669':'#94a3b8',margin:0,textAlign:'right',padding:'0 3px'}}>{fmt(pty.status)}</p>
                  <div style={{padding:'0 3px'}}><RemarksTagC r={pty.remarks}/></div>
                </div>
                {isExp&&(pty.site_breakdown||[]).map((sr,ri)=>(
                  <div key={sr.site_id} style={{display:'grid',gridTemplateColumns:'30px 1fr 105px 105px 105px 70px',gap:2,padding:'7px 14px',alignItems:'center',background:ri%2===0?'#f8fafc':'#fff',borderTop:'1px solid #f1f5f9'}}>
                    <p style={{fontSize:8,color:'#cbd5e1',margin:0}}>↳</p>
                    <p style={{fontSize:10,color:'#475569',margin:0,padding:'0 4px',fontStyle:'italic'}}>{sr.site_name}</p>
                    <p style={{fontSize:10,color:'#7c3aed',margin:0,textAlign:'right',padding:'0 3px'}}>{fmt(sr.bill_total)}</p>
                    <p style={{fontSize:10,color:'#0891b2',margin:0,textAlign:'right',padding:'0 3px'}}>{fmt(sr.pay_total)}</p>
                    <p style={{fontSize:10,color:sr.status<0?'#dc2626':sr.status>0?'#059669':'#94a3b8',margin:0,textAlign:'right',padding:'0 3px'}}>{fmt(sr.status)}</p>
                    <div style={{padding:'0 3px'}}><RemarksTagC r={sr.remarks}/></div>
                  </div>
                ))}
              </div>
            );})}
            <p style={{textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',padding:'12px 0 4px'}}>Status = Payment − Bill · Excludes transfer bills</p>
          </>)}
        </div>
      </div>
      {drill&&<DrillPanel drill={drill} onClose={()=>setDrill(null)} color={COLOR} titleKey="party_name" typeKey="party_type"/>}
    </div>
  );
};

// ═══ LOAN AGGREGATE MODAL (KPI #37) ══════════════════════════════════════════

export const LoanAggregateModal = ({ kpi, onClose }) => {
  const loans = kpi?.loan_summaries || [];
  const [search, setSearch] = useState('');
  const filtered = loans.filter(l=>!search||l.loan_name.toLowerCase().includes(search.toLowerCase())||l.lender_name.toLowerCase().includes(search.toLowerCase()));
  const pct = (a,b) => b>0?(a/b*100).toFixed(1)+'%':'—';
  const totalOutstanding = loans.reduce((s,l)=>s+l.principal_outstanding,0);
  const totalDue = loans.reduce((s,l)=>s+l.interest_due_unpaid,0);

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:680,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>
        <div style={{background:'linear-gradient(135deg,#78350f,#b45309,#d97706)',padding:'18px 20px 14px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:10}}>
            <div style={{display:'flex',alignItems:'center',gap:10}}>
              <span style={{fontSize:22}}>🏦</span>
              <div>
                <p style={{fontSize:14,fontWeight:900,color:'#fff',margin:0}}>Loan Aggregate Report</p>
                <p style={{fontSize:10,color:'rgba(255,255,255,0.5)',margin:'2px 0 0'}}>KPI #37 · {filtered.length} active loan{filtered.length!==1?'s':''}</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="modal-close-btn" style={{padding:8,borderRadius:10,background:'rgba(255,255,255,0.15)',border:'none',cursor:'pointer'}}><X style={{width:16,height:16,color:'#fff'}}/></button>
          </div>
          <div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:8,marginBottom:10}}>
            {[['Total Loans',loans.length,'#fff'],['Outstanding',fmt(totalOutstanding),'#fde68a'],['Int Due',fmt(totalDue),'#fca5a5']].map(([l,v,c],i)=>(
              <div key={i} style={{background:'rgba(255,255,255,0.10)',borderRadius:10,padding:'8px 10px'}}>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.5)',textTransform:'uppercase',letterSpacing:'0.08em',margin:'0 0 3px'}}>{l}</p>
                <p style={{fontSize:13,fontWeight:900,color:c,margin:0}}>{v}</p>
              </div>
            ))}
          </div>
          <div style={{display:'flex',alignItems:'center',gap:8,background:'rgba(255,255,255,0.12)',borderRadius:9,padding:'6px 12px',border:'1px solid rgba(255,255,255,0.2)'}}>
            <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search loan or lender…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:12,flex:1}}/>
            {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:14}}>×</button>}
          </div>
          <div style={{width:36,height:4,borderRadius:2,background:'rgba(255,255,255,0.25)',margin:'10px auto 0'}}/>
        </div>
        <div style={{flex:1,overflowY:'auto',padding:'12px 16px',display:'flex',flexDirection:'column',gap:14}}>
          {filtered.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:13,padding:32}}>No loans found</p>}
          {filtered.map((loan,li)=>{
            const GRAD=['linear-gradient(145deg,#fffbeb,#fef3c7)','linear-gradient(145deg,#f0fdfa,#ccfbf1)','linear-gradient(145deg,#eff6ff,#dbeafe)','linear-gradient(145deg,#f5f3ff,#ede9fe)'];
            const ACCENTS=['#b45309','#0d9488','#2563eb','#7c3aed'];
            const SHADOWS=['180,83,9','13,148,136','37,99,235','124,58,237'];
            const acc=ACCENTS[li%ACCENTS.length];const shd=SHADOWS[li%SHADOWS.length];const isOverdue=loan.interest_due_unpaid>0;
            const rows12=[{l:'Loan No.',v:loan.loan_no,c:'#475569'},{l:'Lender',v:`${loan.lender_name} (${loan.lender_type})`,c:'#0f172a'},{l:'Start Date',v:loan.start_date,c:'#475569'},{l:'Interest Rate',v:`${loan.interest_rate}% p.a.`,c:acc},{l:'Frequency',v:loan.interest_frequency,c:'#475569'},{l:'Principal',v:fmt(loan.principal_amount),c:'#0f172a'},{l:'Disbursed',v:fmt(loan.principal_disbursed),c:'#2563eb'},{l:'Outstanding',v:fmt(loan.principal_outstanding),c:'#dc2626'},{l:'Interest Accrued',v:fmt(loan.total_interest_accrued),c:acc},{l:'Interest Due',v:fmt(loan.interest_due_unpaid),c:isOverdue?'#dc2626':'#059669'},{l:'Interest Paid',v:fmt(loan.interest_paid_total),c:'#059669'},{l:'Next Due Date',v:loan.next_due_date||'—',c:isOverdue?'#dc2626':'#475569'}];
            return(
              <div key={loan.loan_id} style={{borderRadius:16,background:GRAD[li%GRAD.length],borderTop:'1.5px solid rgba(255,255,255,0.9)',borderLeft:'1px solid rgba(255,255,255,0.7)',borderRight:'1px solid rgba(255,255,255,0.3)',borderBottom:`3px solid rgba(${shd},0.20)`,boxShadow:`0 4px 12px rgba(${shd},0.10),0 8px 24px rgba(${shd},0.07),0 1px 0 rgba(255,255,255,0.9) inset`,overflow:'hidden'}}>
                <div style={{padding:'14px 16px 10px',borderBottom:`1px solid rgba(${shd},0.10)`}}>
                  <div style={{display:'flex',alignItems:'flex-start',justifyContent:'space-between'}}>
                    <div style={{display:'flex',alignItems:'center',gap:10}}>
                      <div style={{width:36,height:36,borderRadius:10,background:`linear-gradient(135deg,${acc},rgba(${shd},0.7))`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:16,flexShrink:0,boxShadow:`0 4px 10px rgba(${shd},0.3)`}}>🏦</div>
                      <div><p style={{fontSize:13,fontWeight:900,color:'#0f172a',margin:0}}>{loan.loan_name}</p><p style={{fontSize:10,color:'#64748b',margin:'2px 0 0'}}>{loan.lender_name} · {loan.interest_rate}% p.a. {loan.interest_frequency}</p></div>
                    </div>
                    <div style={{textAlign:'right'}}>
                      {isOverdue&&<span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'#fef2f2',color:'#dc2626',border:'1px solid #fecaca',display:'block',marginBottom:4}}>INTEREST DUE</span>}
                      <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:'#f0fdf4',color:'#059669',border:'1px solid #bbf7d0'}}>{loan.status?.toUpperCase()}</span>
                    </div>
                  </div>
                </div>
                <div style={{padding:'12px 16px',display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:'10px 12px'}}>
                  {rows12.map((row,ri)=>(<div key={ri} style={ri<9?{paddingBottom:8,borderBottom:`1px solid rgba(${shd},0.08)`}:{}}><p style={{fontSize:9,color:'#94a3b8',textTransform:'uppercase',letterSpacing:'0.08em',margin:'0 0 2px',fontWeight:600}}>{row.l}</p><p style={{fontSize:11,fontWeight:800,color:row.c,margin:0,lineHeight:1.3}}>{row.v}</p></div>))}
                </div>
                {loan.total_interest_accrued>0&&(
                  <div style={{padding:'0 16px 12px'}}>
                    <div style={{display:'flex',justifyContent:'space-between',marginBottom:4}}><p style={{fontSize:9,color:'#94a3b8',margin:0}}>Interest paid vs accrued</p><p style={{fontSize:9,fontWeight:700,color:acc,margin:0}}>{pct(loan.interest_paid_total,loan.total_interest_accrued)}</p></div>
                    <div style={{height:5,borderRadius:3,background:`rgba(${shd},0.12)`,overflow:'hidden'}}><div style={{height:'100%',width:pct(loan.interest_paid_total,loan.total_interest_accrued),borderRadius:3,background:`linear-gradient(90deg,${acc},rgba(${shd},0.6))`,transition:'width 0.6s'}}/></div>
                  </div>
                )}
              </div>
            );
          })}
          <p style={{textAlign:'center',fontSize:9,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.12em',paddingBottom:4}}>Active loans · Loan Module v2</p>
        </div>
      </div>
    </div>
  );
};


// ═══ TOTAL PARTY DUES MODAL (KPI #24) ════════════════════════════════════════

export const TotalDuesModal = ({ onClose, period }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [drill, setDrill] = useState(null);
  const [expanded, setExpanded] = useState({});    // party_id => bool
  const [expandedTypes, setExpandedTypes] = useState({}); // party_type => bool
  const [selTypes, setSelTypes] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');

  const fetchData = useCallback((from, to) => {
    setLoading(true);
    const a = authAxios();
    const params = from && to ? `?date_from=${from}&date_to=${to}` : '';
    a.get(`/api/simple-reports/company/total-party-dues${params}`)
      .then(r => { setData(r.data); setExpandedTypes(Object.fromEntries((r.data?.party_types || []).map(pt => [pt.party_type, true]))); })
      .catch(() => setData(null)).finally(() => setLoading(false));
  }, []);

  useEffect(() => { fetchData(dateFrom, dateTo); }, [fetchData, dateFrom, dateTo]);

  // Derive unique sites & types from data
  const allSites = data?.sites || [];
  const allTypes = (data?.party_types || []).map(pt => ({ id: pt.party_type, name: pt.party_type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) }));

  // Filter logic
  const filtered = (data?.party_types || [])
    .filter(pt => selTypes.length === 0 || selTypes.includes(pt.party_type))
    .map(pt => {
      const filteredInds = pt.individuals
        .filter(ind => !search || ind.party_name.toLowerCase().includes(search.toLowerCase()))
        .map(ind => {
          if (selSites.length === 0) return ind;
          const fr = ind.rows.filter(r => selSites.includes(r.site_id));
          if (fr.length === 0 && ind.rows.length > 0) return null;
          const sub = { bill_total: fr.reduce((a, r) => a + r.bill_total, 0), pay_total: fr.reduce((a, r) => a + r.pay_total, 0) };
          sub.status = sub.pay_total - sub.bill_total;
          sub.remarks = sub.status < 0 ? 'DUE' : sub.status > 0 ? 'ADVANCE' : 'SETTLED';
          return { ...ind, rows: fr, subtotal: sub };
        })
        .filter(Boolean);
      if (filteredInds.length === 0 && (search || selSites.length > 0)) return null;
      const typeSub = {
        bill_total: filteredInds.reduce((a, i) => a + i.subtotal.bill_total, 0),
        pay_total: filteredInds.reduce((a, i) => a + i.subtotal.pay_total, 0),
      };
      typeSub.status = typeSub.pay_total - typeSub.bill_total;
      typeSub.remarks = typeSub.status < 0 ? 'DUE' : typeSub.status > 0 ? 'ADVANCE' : 'SETTLED';
      return { ...pt, individuals: filteredInds, subtotal: typeSub };
    })
    .filter(Boolean);

  const [typeDropOpen, setTypeDropOpen] = useState(false);
  const [siteDropOpen, setSiteDropOpen] = useState(false);
  const [typeShowCount, setTypeShowCount] = useState(8);
  const [siteShowCount, setSiteShowCount] = useState(4);

  const toggleType = id => setSelTypes(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);
  const toggleSite = id => setSelSites(p => p.includes(id) ? p.filter(x => x !== id) : [...p, id]);

  const RTag = ({ r }) => { const m = { DUE:['#fef2f2','#dc2626','#fecaca'], ADVANCE:['#f0fdf4','#059669','#bbf7d0'], SETTLED:['#f8fafc','#64748b','#e2e8f0'] }; const [bg,txt,bdr] = m[r]||m.SETTLED; return <span style={{fontSize:9,fontWeight:800,padding:'2px 8px',borderRadius:20,background:bg,color:txt,border:`1px solid ${bdr}`,letterSpacing:'0.06em'}}>{r}</span>; };

  const typeLabel = selTypes.length === 0 ? 'All Types' : `${selTypes.length} Type${selTypes.length>1?'s':''}`;
  const siteLabel = selSites.length === 0 ? 'All Sites' : `${selSites.length} Site${selSites.length>1?'s':''}`;
  const typeDisplayName = t => t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  const TYPE_COLORS = { supplier:'#dc2626', subcontractor:'#ea580c', staff:'#2563eb', 'staff (salary)':'#7c3aed', lender:'#0891b2', labour_contractor:'#d97706' };
  const getTypeColor = t => TYPE_COLORS[t] || '#6366f1';

  // Build export data
  const buildExportData = () => {
    const d = [];
    d.push({ type: 'colheader', values: ['Party Type / Party', 'Site', 'Bill Value', 'Paid', 'Status', 'Remark'] });
    filtered.forEach(pt => {
      d.push({ type: 'supplier_header', values: [typeDisplayName(pt.party_type), `${pt.individuals.length} parties`, '', '', '', ''] });
      pt.individuals.forEach(ind => {
        if (ind.rows.length > 0) {
          ind.rows.forEach(r => d.push({ type: 'row', values: [`  ${ind.party_name}`, r.site_name, fmtPlain(r.bill_total), fmtPlain(r.pay_total), fmtPlain(r.status), r.remarks] }));
        }
        d.push({ type: 'subtotal', values: [`${ind.party_name} Subtotal`, '', fmtPlain(ind.subtotal.bill_total), fmtPlain(ind.subtotal.pay_total), fmtPlain(ind.subtotal.status), ind.subtotal.remarks] });
      });
    });
    const gt_b = filtered.reduce((a, pt) => a + pt.subtotal.bill_total, 0);
    const gt_p = filtered.reduce((a, pt) => a + pt.subtotal.pay_total, 0);
    const gt_s = gt_p - gt_b;
    d.push({ type: 'grandtotal', values: ['GRAND TOTAL', 'All Selected', fmtPlain(gt_b), fmtPlain(gt_p), fmtPlain(gt_s), gt_s < 0 ? 'DUE' : gt_s > 0 ? 'ADVANCE' : 'SETTLED'] });
    return d;
  };

  return (
    <div style={{position:'fixed',inset:0,zIndex:9999,background:'rgba(15,23,42,0.55)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={onClose}>
      <style>{slideUpStyle}</style>
      <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:720,margin:'0 auto',maxHeight:'94vh',background:'#f8fafc',borderRadius:'24px 24px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',boxShadow:'0 -8px 48px rgba(0,0,0,0.2)',animation:'slideUp 0.28s cubic-bezier(.4,0,.2,1)'}}>
        {/* ── HEADER ── */}
        <div style={{background:'linear-gradient(135deg,#7c2d12,#c2410c)',padding:'14px 18px 12px',flexShrink:0}}>
          <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:8}}>
            <div style={{display:'flex',alignItems:'center',gap:8}}>
              <span style={{fontSize:16}}>📊</span>
              <div>
                <p style={{fontSize:13,fontWeight:900,color:'#fff',margin:0}}>Total Party Dues — All Types</p>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.55)',margin:'1px 0 0'}}>KPI #24 · {filtered.reduce((a,pt)=>a+pt.individuals.length,0)} parties across {filtered.length} types</p>
              </div>
            </div>
            <button onClick={onClose} data-testid="dues-modal-close-btn" style={{width:26,height:26,borderRadius:'50%',background:'rgba(255,255,255,0.18)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
              <X style={{width:13,height:13,color:'#fff'}}/>
            </button>
          </div>

          {/* Date range */}
          <div style={{display:'flex',alignItems:'center',gap:6,marginBottom:8}}>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>FROM</span>
            <input type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
            <span style={{fontSize:9,fontWeight:700,color:'rgba(255,255,255,0.5)',letterSpacing:'0.05em'}}>TO</span>
            <input type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{fontSize:10,fontWeight:600,padding:'4px 8px',borderRadius:6,border:'1px solid rgba(255,255,255,0.25)',background:'rgba(255,255,255,0.12)',color:'#fff',outline:'none',colorScheme:'dark'}}/>
          </div>

          {/* Search + Dropdowns */}
          <div style={{display:'flex',gap:6,marginBottom:6}}>
            <div style={{display:'flex',alignItems:'center',gap:6,background:'rgba(255,255,255,0.12)',borderRadius:8,padding:'5px 10px',border:'1px solid rgba(255,255,255,0.2)',flex:1}}>
              <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="rgba(255,255,255,0.6)" strokeWidth="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
              <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search party…" style={{background:'transparent',border:'none',outline:'none',color:'#fff',fontSize:11,fontWeight:500,flex:1}} data-testid="dues-search"/>
              {search&&<button onClick={()=>setSearch('')} style={{background:'none',border:'none',cursor:'pointer',color:'rgba(255,255,255,0.6)',fontSize:13,lineHeight:1}}>×</button>}
            </div>

            {/* Party Type dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setTypeDropOpen(!typeDropOpen);setSiteDropOpen(false);}} data-testid="dues-type-filter" style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selTypes.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {typeLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {typeDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:200,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelTypes([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selTypes.length===0?'#fff7ed':'#fff'}}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selTypes.length===0?'#c2410c':'#cbd5e1'}`,background:selTypes.length===0?'#c2410c':'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>
                      {selTypes.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                    </div>
                    <span style={{fontSize:11,fontWeight:700,color:'#c2410c'}}>All Types</span>
                  </div>
                  {allTypes.slice(0,typeShowCount).map(t=>{
                    const sel=selTypes.includes(t.id);
                    return(
                      <div key={t.id} onClick={()=>toggleType(t.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#fff7ed':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#fef3c7'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#fff7ed':'#fff'}>
                        <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?'#c2410c':'#cbd5e1'}`,background:sel?'#c2410c':'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
                          {sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                        </div>
                        <span style={{fontSize:10,fontWeight:600,color:'#374151'}}>{t.name}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Site dropdown */}
            <div style={{position:'relative'}}>
              <button onClick={()=>{setSiteDropOpen(!siteDropOpen);setTypeDropOpen(false);setSiteShowCount(4);}} data-testid="dues-site-filter" style={{fontSize:10,fontWeight:700,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.25)',background:selSites.length>0?'rgba(255,255,255,0.22)':'rgba(255,255,255,0.10)',color:'#fff',cursor:'pointer',whiteSpace:'nowrap',display:'flex',alignItems:'center',gap:4}}>
                {siteLabel} <span style={{fontSize:8}}>▾</span>
              </button>
              {siteDropOpen&&(
                <div style={{position:'absolute',top:'100%',right:0,marginTop:4,background:'#fff',borderRadius:10,boxShadow:'0 8px 24px rgba(0,0,0,0.18)',border:'1px solid #e2e8f0',zIndex:20,minWidth:180,maxHeight:220,overflowY:'auto'}}>
                  <div onClick={()=>setSelSites([])} style={{padding:'8px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,borderBottom:'1px solid #f1f5f9',background:selSites.length===0?'#fff7ed':'#fff'}}>
                    <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${selSites.length===0?'#c2410c':'#cbd5e1'}`,background:selSites.length===0?'#c2410c':'#fff',display:'flex',alignItems:'center',justifyContent:'center'}}>
                      {selSites.length===0&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                    </div>
                    <span style={{fontSize:11,fontWeight:700,color:'#c2410c'}}>All Sites</span>
                  </div>
                  {allSites.slice(0,siteShowCount).map(s=>{
                    const sel=selSites.includes(s.id);
                    return(
                      <div key={s.id} onClick={()=>toggleSite(s.id)} style={{padding:'7px 12px',cursor:'pointer',display:'flex',alignItems:'center',gap:8,background:sel?'#fff7ed':'#fff'}} onMouseEnter={e=>e.currentTarget.style.background='#fef3c7'} onMouseLeave={e=>e.currentTarget.style.background=sel?'#fff7ed':'#fff'}>
                        <div style={{width:14,height:14,borderRadius:3,border:`2px solid ${sel?'#c2410c':'#cbd5e1'}`,background:sel?'#c2410c':'#fff',display:'flex',alignItems:'center',justifyContent:'center',flexShrink:0}}>
                          {sel&&<span style={{color:'#fff',fontSize:10,lineHeight:1}}>✓</span>}
                        </div>
                        <span style={{fontSize:10,fontWeight:600,color:'#374151'}}>{s.name}</span>
                      </div>
                    );
                  })}
                  {allSites.length > siteShowCount && (
                    <div onClick={()=>setSiteShowCount(c=>c+4)} style={{padding:'7px 12px',cursor:'pointer',textAlign:'center',borderTop:'1px solid #f1f5f9'}}>
                      <span style={{fontSize:10,fontWeight:700,color:'#c2410c'}}>Load More ({allSites.length - siteShowCount} remaining)</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
          <div style={{width:32,height:3,borderRadius:2,background:'rgba(255,255,255,0.2)',margin:'4px auto 0'}}/>
        </div>

        {/* ── SCROLLABLE BODY ── */}
        <div style={{flex:1,overflowY:'auto'}}>
          {loading&&<div style={{display:'flex',justifyContent:'center',padding:40}}><Loader2 style={{width:28,height:28,color:'#c2410c',animation:'spin 1s linear infinite'}}/></div>}
          {!loading&&data&&(
            <div style={{padding:'10px 14px'}}>
              {/* Grand Total */}
              {(()=>{
                const gt_bill = filtered.reduce((a,pt) => a + pt.subtotal.bill_total, 0);
                const gt_pay = filtered.reduce((a,pt) => a + pt.subtotal.pay_total, 0);
                const gt_status = gt_pay - gt_bill;
                const gt_remarks = gt_status < 0 ? 'DUE' : gt_status > 0 ? 'ADVANCE' : 'SETTLED';
                return (
                <div data-testid="dues-grand-total" style={{borderRadius:12,overflow:'hidden',border:'2px solid #c2410c',marginBottom:12}}>
                  <div style={{background:'#c2410c',padding:'6px 14px'}}><p style={{fontSize:10,fontWeight:900,color:'#fff',margin:0,textTransform:'uppercase',letterSpacing:'0.1em'}}>Grand Total — All Party Types</p></div>
                  <div style={{display:'grid',gridTemplateColumns:'1fr 100px 100px 100px 68px',gap:2,padding:'10px 12px',alignItems:'center',background:'#fff7ed'}}>
                    <p style={{fontSize:10,fontWeight:800,color:'#c2410c',margin:0}}>{filtered.length} Types · {filtered.reduce((a,pt)=>a+pt.individuals.length,0)} Parties</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#7c3aed',margin:0,textAlign:'right'}}>{fmt(gt_bill)}</p>
                    <p style={{fontSize:11,fontWeight:900,color:'#0891b2',margin:0,textAlign:'right'}}>{fmt(gt_pay)}</p>
                    <p style={{fontSize:12,fontWeight:900,color:gt_status<0?'#dc2626':gt_status>0?'#059669':'#94a3b8',margin:0,textAlign:'right'}}>{fmt(gt_status)}</p>
                    <div style={{textAlign:'center'}}><RTag r={gt_remarks}/></div>
                  </div>
                </div>
                );
              })()}

              <ExportBar
                onPDF={() => exportPDF(buildExportData(), 'total_party_dues', 'Total Party Dues Report', `${dateFrom} to ${dateTo}`)}
                onExcel={() => exportExcel(buildExportData(), 'total_party_dues')}
              />

              {/* Column header */}
              <div style={{position:'sticky',top:0,zIndex:10,background:'#7c2d12',borderRadius:10,padding:'8px 8px',display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,marginBottom:8}}>
                {['#','Party Type / Party / Site','Bill Value','Paid','Status','Remark'].map((h,i)=>(
                  <div key={i} style={{fontSize:8,fontWeight:800,color:'rgba(255,255,255,0.8)',textTransform:'uppercase',letterSpacing:'0.1em',textAlign:i>1&&i<5?'right':'left',padding:'0 4px'}}>{h}</div>
                ))}
              </div>

              {filtered.length===0&&<p style={{textAlign:'center',color:'#94a3b8',fontSize:12,padding:28}}>No data found</p>}

              {filtered.map(pt=>{
                const typeColor = getTypeColor(pt.party_type);
                const isTypeOpen = expandedTypes[pt.party_type] !== false;
                return (
                <div key={pt.party_type} style={{marginBottom:12}}>
                  {/* Party Type Header */}
                  <div style={{background:`linear-gradient(90deg,${typeColor}10,${typeColor}08)`,border:`2px solid ${typeColor}40`,borderRadius:10,padding:'8px 12px',display:'flex',alignItems:'center',gap:8,cursor:'pointer'}} onClick={()=>setExpandedTypes(p=>({...p,[pt.party_type]:!isTypeOpen}))}>
                    <div style={{width:26,height:26,borderRadius:8,background:typeColor,display:'flex',alignItems:'center',justifyContent:'center',fontSize:12,fontWeight:900,color:'#fff',flexShrink:0}}>{typeDisplayName(pt.party_type).charAt(0)}</div>
                    <div style={{flex:1}}>
                      <p style={{fontSize:12,fontWeight:900,color:typeColor,margin:0}}>{typeDisplayName(pt.party_type)}</p>
                      <p style={{fontSize:9,color:'#64748b',margin:'1px 0 0'}}>{pt.individuals.length} parties</p>
                    </div>
                    <div style={{display:'flex',alignItems:'center',gap:10}}>
                      <div style={{textAlign:'right'}}>
                        <p style={{fontSize:10,fontWeight:800,color:'#7c3aed',margin:0}}>{fmt(pt.subtotal.bill_total)}</p>
                        <p style={{fontSize:8,color:'#94a3b8',margin:0}}>Billed</p>
                      </div>
                      <div style={{textAlign:'right'}}>
                        <p style={{fontSize:10,fontWeight:800,color:'#0891b2',margin:0}}>{fmt(pt.subtotal.pay_total)}</p>
                        <p style={{fontSize:8,color:'#94a3b8',margin:0}}>Paid</p>
                      </div>
                      <div style={{textAlign:'right'}}>
                        <p style={{fontSize:10,fontWeight:800,color:pt.subtotal.status<0?'#dc2626':'#059669',margin:0}}>{fmt(pt.subtotal.status)}</p>
                        <p style={{fontSize:8,color:'#94a3b8',margin:0}}>Net</p>
                      </div>
                      <RTag r={pt.subtotal.remarks}/>
                      <span style={{fontSize:10,color:typeColor,fontWeight:700}}>{isTypeOpen ? '▲' : '▼'}</span>
                    </div>
                  </div>

                  {/* Individual parties inside this type */}
                  {isTypeOpen && pt.individuals.map(ind => {
                    const isIndOpen = expanded[ind.party_id] === true;
                    return (
                    <div key={ind.party_id} style={{marginLeft:14,marginTop:4}}>
                      {/* Individual header + subtotal */}
                      <div style={{background:'linear-gradient(90deg,#fafafa,#f8fafc)',border:'1px solid #e2e8f0',borderRadius:isIndOpen?'8px 8px 0 0':'8px',padding:'6px 10px',display:'flex',alignItems:'center',gap:6}}>
                        <div style={{width:20,height:20,borderRadius:5,background:`${typeColor}22`,border:`1px solid ${typeColor}44`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:9,fontWeight:800,color:typeColor,flexShrink:0}}>{ind.party_name.charAt(0).toUpperCase()}</div>
                        <p style={{fontSize:10,fontWeight:700,color:'#374151',margin:0,flex:1,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{ind.party_name}</p>
                        <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',width:80,textAlign:'right'}}>{fmt(ind.subtotal.bill_total)}</div>
                        <div style={{fontSize:10,fontWeight:800,color:'#0891b2',width:80,textAlign:'right'}}>{fmt(ind.subtotal.pay_total)}</div>
                        <div style={{fontSize:10,fontWeight:800,color:ind.subtotal.status<0?'#dc2626':ind.subtotal.status>0?'#059669':'#94a3b8',width:80,textAlign:'right'}}>{fmt(ind.subtotal.status)}</div>
                        <RTag r={ind.subtotal.remarks}/>
                        {ind.rows.length > 0 && (
                          <button onClick={()=>setExpanded(p=>({...p,[ind.party_id]:!isIndOpen}))} style={{fontSize:8,fontWeight:700,padding:'2px 8px',borderRadius:10,border:`1px solid ${typeColor}`,background:isIndOpen?typeColor:'transparent',color:isIndOpen?'#fff':typeColor,cursor:'pointer'}}>
                            {isIndOpen ? '▲' : `▼ ${ind.rows.length}`}
                          </button>
                        )}
                      </div>

                      {/* Site rows */}
                      {isIndOpen && ind.rows.length > 0 && (
                        <div style={{border:'1px solid #e2e8f0',borderTop:'none',borderRadius:'0 0 8px 8px',overflow:'hidden',marginLeft:10}}>
                          {ind.rows.map((row,ri)=>(
                            <div key={`${row.site_id}-${ri}`} onClick={()=>setDrill({partyName:ind.party_name,partyType:pt.party_type,...row})} style={{display:'grid',gridTemplateColumns:'30px 1fr 100px 100px 100px 68px',gap:2,padding:'6px 8px',alignItems:'center',cursor:'pointer',background:ri%2===0?'#fff':'#fafafa',borderBottom:ri<ind.rows.length-1?'1px solid #f1f5f9':'none'}} onMouseEnter={e=>e.currentTarget.style.background='#fff7ed'} onMouseLeave={e=>e.currentTarget.style.background=ri%2===0?'#fff':'#fafafa'}>
                              <div style={{fontSize:9,color:'#94a3b8',padding:'0 4px'}}>{row.sn||ri+1}</div>
                              <div style={{padding:'0 4px'}}><p style={{fontSize:10,fontWeight:600,color:'#475569',margin:0}}>{row.site_name}</p></div>
                              <div style={{fontSize:10,fontWeight:800,color:'#7c3aed',textAlign:'right',padding:'0 4px'}}>{fmt(row.bill_total)}</div>
                              <div style={{fontSize:10,fontWeight:800,color:'#0891b2',textAlign:'right',padding:'0 4px'}}>{fmt(row.pay_total)}</div>
                              <div style={{fontSize:10,fontWeight:800,color:row.status<0?'#dc2626':row.status>0?'#059669':'#94a3b8',textAlign:'right',padding:'0 4px'}}>{fmt(row.status)}</div>
                              <div style={{padding:'0 4px'}}><RTag r={row.remarks}/></div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                    );
                  })}
                </div>
                );
              })}
              <p style={{textAlign:'center',fontSize:8,color:'#cbd5e1',textTransform:'uppercase',letterSpacing:'0.1em',padding:'12px 0 4px'}}>Status = Payment − Bill · All Party Types · Dynamic from Party Master</p>
            </div>
          )}
        </div>
      </div>
      {drill&&(
        <div style={{position:'fixed',inset:0,zIndex:10000,background:'rgba(15,23,42,0.6)',backdropFilter:'blur(4px)',display:'flex',alignItems:'flex-end'}} onClick={()=>setDrill(null)}>
          <div onClick={e=>e.stopPropagation()} style={{width:'100%',maxWidth:420,margin:'0 auto',maxHeight:'65vh',background:'#fff',borderRadius:'18px 18px 0 0',overflow:'hidden',display:'flex',flexDirection:'column',animation:'slideUp 0.22s cubic-bezier(.4,0,.2,1)'}}>
            <div style={{padding:'12px 16px 10px',background:'linear-gradient(135deg,#fff7ed,#fed7aa)',borderBottom:'1px solid #fdba74',display:'flex',justifyContent:'space-between',alignItems:'flex-start'}}>
              <div><p style={{fontSize:11,fontWeight:800,color:'#c2410c',margin:'0 0 2px'}}>{drill.partyName}</p><p style={{fontSize:9,color:'#64748b',margin:0}}>{drill.site_name} · {typeDisplayName(drill.partyType)}</p></div>
              <button onClick={()=>setDrill(null)} style={{width:24,height:24,borderRadius:6,background:'rgba(0,0,0,0.06)',border:'none',cursor:'pointer',display:'flex',alignItems:'center',justifyContent:'center'}}><X style={{width:12,height:12,color:'#64748b'}}/></button>
            </div>
            <div style={{overflowY:'auto',padding:14}}>
              {[{l:'Party',v:drill.partyName,c:'#c2410c'},{l:'Type',v:typeDisplayName(drill.partyType),c:'#475569'},{l:'Site',v:drill.site_name,c:'#475569'},{l:'Bill Value',v:fmt(drill.bill_total),c:'#7c3aed'},{l:'Payments',v:fmt(drill.pay_total),c:'#0891b2'},{l:'Status',v:fmt(drill.status),c:drill.status<0?'#dc2626':'#059669'},{l:'Remark',v:drill.remarks,c:drill.remarks==='DUE'?'#dc2626':'#059669'}].map((item,i)=>(
                <div key={i} style={{display:'flex',justifyContent:'space-between',padding:'8px 10px',borderRadius:8,background:i%2===0?'#f8fafc':'#fff',marginBottom:4}}>
                  <p style={{fontSize:10,color:'#64748b',fontWeight:600,margin:0}}>{item.l}</p><p style={{fontSize:11,fontWeight:800,color:item.c,margin:0}}>{item.v}</p>
                </div>
              ))}
              <div style={{padding:'8px 10px',borderRadius:8,background:'#fff7ed',border:'1px solid #fed7aa',marginTop:4}}>
                <p style={{fontSize:9,color:'#c2410c',fontWeight:700,margin:'0 0 3px',textTransform:'uppercase',letterSpacing:'0.08em'}}>Reconciliation</p>
                <p style={{fontFamily:'monospace',fontSize:10,color:'#475569',margin:0}}>Status = {fmt(drill.pay_total)} − {fmt(drill.bill_total)} = {fmt(drill.status)}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
