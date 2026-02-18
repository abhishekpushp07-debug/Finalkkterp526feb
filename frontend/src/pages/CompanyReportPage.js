import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { ArrowLeft, BarChart3, Loader2, FileSpreadsheet, FileText, Building2, Calendar, Shield } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// ─────────────────────────────────────────────────────────────────────────────
// DESIGN SYSTEM — Premium deep-tone palette, semantically grouped
// ─────────────────────────────────────────────────────────────────────────────
const PAGE_BG = 'linear-gradient(160deg,#020817 0%,#0c1a2e 40%,#0f172a 75%,#020817 100%)';

// 8 premium 2-colour card gradients cycling through KPI groups
const KPI_GRADIENTS = [
  // 0 – Revenue: deep emerald
  { bg: 'linear-gradient(145deg,#022c22 0%,#064e3b 60%,#065f46 100%)', accent: '#34d399', border: '#059669' },
  // 1 – Receipts/Cheque: deep sky-blue
  { bg: 'linear-gradient(145deg,#071e38 0%,#0c3a6b 60%,#1e40af 100%)', accent: '#60a5fa', border: '#2563eb' },
  // 2 – Cost/Payment: rich violet-indigo
  { bg: 'linear-gradient(145deg,#140a2c 0%,#2e1065 60%,#4c1d95 100%)', accent: '#c084fc', border: '#7c3aed' },
  // 3 – Bills/Supplier: amber-brown
  { bg: 'linear-gradient(145deg,#1c0e03 0%,#451a03 60%,#78350f 100%)', accent: '#fbbf24', border: '#d97706' },
  // 4 – Teal/Transfer
  { bg: 'linear-gradient(145deg,#011c1a 0%,#134e4a 60%,#115e59 100%)', accent: '#2dd4bf', border: '#0d9488' },
  // 5 – Rose/Retention
  { bg: 'linear-gradient(145deg,#1f0412 0%,#4c0519 60%,#881337 100%)', accent: '#fb7185', border: '#e11d48' },
  // 6 – Fuchsia/Deductions
  { bg: 'linear-gradient(145deg,#1a0422 0%,#4a044e 60%,#701a75 100%)', accent: '#e879f9', border: '#a21caf' },
  // 7 – Slate-cyan/Analysis
  { bg: 'linear-gradient(145deg,#030d1f 0%,#082f49 60%,#0e4f6a 100%)', accent: '#22d3ee', border: '#0891b2' },
];

// Site-card gradients — rich, distinct, 2-colour each
const SITE_GRADIENTS = [
  'linear-gradient(145deg,#0a0f1e 0%,#1a2747 50%,#0e3460 100%)',   // midnight-blue
  'linear-gradient(145deg,#0d0b00 0%,#2d1f02 50%,#4a3200 100%)',   // deep-gold
  'linear-gradient(145deg,#0a1a0a 0%,#0f3a1e 50%,#1a5c2a 100%)',   // forest
  'linear-gradient(145deg,#1a0a1a 0%,#3a1040 50%,#5c1a60 100%)',   // purple
  'linear-gradient(145deg,#1a0808 0%,#400e1a 60%,#6a1020 100%)',   // crimson
  'linear-gradient(145deg,#001a1a 0%,#004040 60%,#005c5c 100%)',   // deep-teal
  'linear-gradient(145deg,#0a0418 0%,#1c0a3c 60%,#2e1060 100%)',   // indigo
  'linear-gradient(145deg,#180a00 0%,#3c1a00 60%,#5c2a00 100%)',   // burnt-amber
];

// OUTWARD diamond corner component — elegant faceted look
const OutwardCorners = ({ accentColor, size = 10 }) => {
  const s = {
    position: 'absolute',
    width: size,
    height: size,
    transform: 'rotate(45deg)',
    background: accentColor,
    zIndex: 30,
    opacity: 0.95,
  };
  const half = size / 2;
  return (
    <>
      <div style={{ ...s, top: -half,     left: -half     }} />
      <div style={{ ...s, top: -half,     right: -half    }} />
      <div style={{ ...s, bottom: -half,  left: -half     }} />
      <div style={{ ...s, bottom: -half,  right: -half    }} />
    </>
  );
};

// Premium card wrapper — diamond outward corners + glassmorphism
const PremiumCard = ({ children, gradient, accentColor, borderColor, className = '', cornerSize = 10, onClick }) => (
  <div
    className={`relative ${onClick ? 'cursor-pointer' : ''} ${className}`}
    style={{ overflow: 'visible' }}
    onClick={onClick}
  >
    <OutwardCorners accentColor={accentColor} size={cornerSize} />

    {/* Glowing accent border (1.5px) */}
    <div style={{
      position: 'absolute', inset: 0, borderRadius: 14,
      border: `1.5px solid ${borderColor}55`,
      pointerEvents: 'none', zIndex: 20,
    }} />

    {/* Card body */}
    <div style={{
      position: 'relative', borderRadius: 14, overflow: 'hidden',
      background: gradient,
      backdropFilter: 'blur(24px)', WebkitBackdropFilter: 'blur(24px)',
      borderTop: '1px solid rgba(255,255,255,0.14)',
      borderBottom: `3px solid rgba(0,0,0,0.4)`,
      zIndex: 10,
    }}>
      {/* Subtle top gloss */}
      <div style={{
        position: 'absolute', inset: 0, pointerEvents: 'none',
        background: 'linear-gradient(180deg,rgba(255,255,255,0.06) 0%,transparent 40%)',
      }} />
      {/* Accent shimmer in top-right corner */}
      <div style={{
        position: 'absolute', top: 0, right: 0, width: 80, height: 80,
        background: `radial-gradient(circle at top right, ${accentColor}20 0%, transparent 70%)`,
        pointerEvents: 'none',
      }} />
      <div style={{ position: 'relative', zIndex: 2 }}>{children}</div>
    </div>
  </div>
);

// ─────────────────────────────────────────────────────────────────────────────
const CompanyReportPage = () => {
  const navigate = useNavigate();
  const { company } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showAllKpis, setShowAllKpis] = useState(false);
  const companyName = company?.name || 'Company';

  useEffect(() => {
    api.get('/api/simple-reports/company/detailed-analysis')
      .then(r => setData(r.data)).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const exportCSV = () => {
    if (!data) return;
    const headers = ['#','Site','Bill Value','Payment to Parties','Other Cost','Site Transfer Net','Total Cost','Gross Received','Income from Source','Cheque Received','Retention Money','Status'];
    const rows = data.site_table.map(s => {
      const tn=s.transfer_net_effect||0,tc=(s.non_supplier_cost||0)+(s.other_cost||0);
      const inc=(s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0),exp=tc+(tn<0?Math.abs(tn):0);
      return [s.sl_no,s.site_name,s.total_bill_value,s.non_supplier_cost,s.other_cost,tn,tc,s.gross_received,s.income_from_source,s.cheque_received,s.retention_money||0,inc-exp];
    });
    let csv = 'Company Report\n\nPart A: KPIs\nNo,Label,Value\n';
    csv += data.kpis.map(k => [`#${k.no}`,k.label,k.value].join(',')).join('\n');
    csv += '\n\nPart B\n'+headers.join(',')+'\n';
    csv += rows.map(r=>r.join(',')).join('\n');
    const gt=data.grand_totals||{},gtn2=gt.transfer_net_effect||0,gtc2=(gt.non_supplier_cost||0)+(gt.other_cost||0);
    const gI=(gt.cheque_received||0)+(gt.income_from_source||0)+(gtn2>0?gtn2:0),gE=gtc2+(gtn2<0?Math.abs(gtn2):0);
    csv += `\n,GRAND TOTAL,${gt.total_bill_value||0},${gt.non_supplier_cost||0},${gt.other_cost||0},${gtn2},${gtc2},${gt.gross_received||0},${gt.income_from_source||0},${gt.cheque_received||0},${gt.retention_money||0},${gI-gE}`;
    const blob=new Blob([csv],{type:'text/csv'}),url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url; a.download=`Company_Report_${new Date().toISOString().slice(0,10)}.csv`; a.click(); URL.revokeObjectURL(url);
    toast.success('Exported');
  };

  const exportPDF = () => {
    if (!data) return;
    const pw=window.open('','_blank');
    let h='<html><head><title>Company Report</title><style>body{font-family:Arial;padding:20px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ddd;padding:6px;font-size:11px}th{background:#1e293b;color:white}.right{text-align:right}.g{color:#059669}.r{color:#dc2626}h1{font-size:18px}h2{font-size:14px;margin-top:16px}</style></head><body>';
    h+=`<h1>Company Report — 40-Point Analysis</h1><p style="color:#64748b;font-size:11px">${data.period?.from} → ${data.period?.to}</p><h2>Part A: KPIs</h2><div style="display:flex;flex-wrap:wrap;gap:8px">`;
    data.kpis.forEach(k=>{ const v=k.type==='currency'?'₹'+Math.abs(k.value).toLocaleString('en-IN')+(k.value<0?' (-)':''):k.type==='percent'?k.value+'%':k.value; h+=`<div style="border:1px solid #e2e8f0;border-radius:6px;padding:8px 10px;min-width:140px"><div style="font-size:9px;color:#64748b">#${k.no} ${k.label}</div><div style="font-size:13px;font-weight:bold">${v}</div></div>`; });
    h+='</div><h2>Part B: Site Summary</h2><table><tr><th>#</th><th>Site</th><th class="right">Bills</th><th class="right">Payments</th><th class="right">OtherCost</th><th class="right">TransNet</th><th class="right">TotalCost</th><th class="right">GrossRecv</th><th class="right">IncomeSrc</th><th class="right">Cheque</th><th class="right">Retention</th><th class="right">Status</th></tr>';
    const fmt=v=>'₹'+Math.abs(v).toLocaleString('en-IN',{maximumFractionDigits:0})+(v<0?' (-)':'');
    data.site_table.forEach(s=>{ const tn=s.transfer_net_effect||0,tc=(s.non_supplier_cost||0)+(s.other_cost||0),inc=(s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0),exp=tc+(tn<0?Math.abs(tn):0),st=inc-exp; h+=`<tr><td>${s.sl_no}</td><td>${s.site_name}</td><td class="right">${fmt(s.total_bill_value)}</td><td class="right">${fmt(s.non_supplier_cost)}</td><td class="right">${fmt(s.other_cost)}</td><td class="right ${tn>=0?'g':'r'}">${fmt(tn)}</td><td class="right">${fmt(tc)}</td><td class="right">${fmt(s.gross_received)}</td><td class="right g">${fmt(s.income_from_source)}</td><td class="right">${fmt(s.cheque_received)}</td><td class="right">${fmt(s.retention_money||0)}</td><td class="right ${st>=0?'g':'r'}">${fmt(st)}</td></tr>`; });
    const g=data.grand_totals||{},gtn=g.transfer_net_effect||0,gtc=(g.non_supplier_cost||0)+(g.other_cost||0),gI=(g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0),gE=gtc+(gtn<0?Math.abs(gtn):0),gS=gI-gE;
    h+=`<tr style="background:#1e293b;color:white"><td colspan="2"><b>GRAND TOTAL</b></td><td class="right">${fmt(g.total_bill_value||0)}</td><td class="right">${fmt(g.non_supplier_cost||0)}</td><td class="right">${fmt(g.other_cost||0)}</td><td class="right">${fmt(gtn)}</td><td class="right">${fmt(gtc)}</td><td class="right">${fmt(g.gross_received||0)}</td><td class="right">${fmt(g.income_from_source||0)}</td><td class="right">${fmt(g.cheque_received||0)}</td><td class="right">${fmt(g.retention_money||0)}</td><td class="right">${fmt(gS)}</td></tr></table></body></html>`;
    pw.document.write(h); pw.document.close(); pw.print();
    toast.success('PDF dialog opened');
  };

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: PAGE_BG }}>
      <Loader2 className="w-9 h-9 animate-spin" style={{ color: '#2dd4bf' }} />
    </div>
  );
  if (!data) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: PAGE_BG }}>
      <p style={{ color: 'rgba(255,255,255,0.4)', fontSize: 13 }}>Failed to load report</p>
    </div>
  );

  const kpis      = data.kpis || [];
  const displayed = showAllKpis ? kpis : kpis.slice(0, 8);
  const totalSites= data.site_table?.length || 0;
  const g         = data.grand_totals || {};
  const gtn       = g.transfer_net_effect || 0;
  const gtc       = (g.non_supplier_cost||0)+(g.other_cost||0);
  const gInc      = (g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0);
  const gExp      = gtc+(gtn<0?Math.abs(gtn):0);
  const gStatus   = gInc - gExp;

  // Section label component
  const SectionLabel = ({ text, accent }) => (
    <div className="flex items-center gap-3 mb-6 px-1">
      <div style={{ width: 3, height: 18, borderRadius: 2, background: accent }} />
      <p style={{ fontSize: 11, fontWeight: 800, color: 'rgba(255,255,255,0.5)', letterSpacing: '0.12em', textTransform: 'uppercase' }}>{text}</p>
    </div>
  );

  return (
    <div
      className="-m-4 sm:-m-6 min-h-screen"
      style={{ background: PAGE_BG }}
      data-testid="company-report-page"
    >
      <div className="max-w-2xl mx-auto px-4 py-6 space-y-8">

        {/* ══════════════════════════════════════════════════
            HEADER
        ══════════════════════════════════════════════════ */}
        <PremiumCard
          gradient="linear-gradient(145deg,#0a1628 0%,#0f2040 50%,#0c1c38 100%)"
          accentColor="#2dd4bf"
          borderColor="#2dd4bf"
          cornerSize={12}
        >
          <div className="p-5">
            {/* Top row */}
            <div className="flex flex-wrap items-start justify-between gap-3 mb-5">
              <div className="flex items-center gap-3">
                <button
                  onClick={() => navigate('/dashboard')}
                  style={{ padding: 8, borderRadius: 10, background: 'rgba(255,255,255,0.06)', border: '1px solid rgba(255,255,255,0.1)', color: 'rgba(255,255,255,0.6)' }}
                  className="hover:brightness-125 transition"
                >
                  <ArrowLeft style={{ width: 16, height: 16 }} />
                </button>

                <div style={{
                  width: 44, height: 44, borderRadius: 12,
                  background: 'linear-gradient(135deg,#2dd4bf,#0891b2)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  borderTop: '1px solid rgba(255,255,255,0.3)',
                  borderBottom: '2px solid rgba(0,0,0,0.3)',
                  flexShrink: 0,
                }}>
                  <BarChart3 style={{ width: 20, height: 20, color: '#fff' }} />
                </div>

                <div>
                  <div className="flex items-center gap-1.5" style={{ marginBottom: 2 }}>
                    <Building2 style={{ width: 11, height: 11, color: '#2dd4bf' }} />
                    <span style={{ fontSize: 10, fontWeight: 700, color: '#2dd4bf', letterSpacing: '0.12em', textTransform: 'uppercase' }}>{companyName}</span>
                  </div>
                  <h1 style={{ fontSize: 20, fontWeight: 900, color: '#fff', letterSpacing: '-0.02em', lineHeight: 1 }}>Company Report</h1>
                  <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.35)', marginTop: 3 }}>40-Point Analysis · Site Summary</p>
                </div>
              </div>

              <div className="flex items-center gap-2 flex-wrap">
                <div style={{ textAlign: 'right', marginRight: 4 }}>
                  <div className="flex items-center gap-1 justify-end" style={{ color: 'rgba(255,255,255,0.35)', fontSize: 9, marginBottom: 2 }}>
                    <Calendar style={{ width: 10, height: 10 }} />
                    <span style={{ letterSpacing: '0.1em', textTransform: 'uppercase' }}>Period</span>
                  </div>
                  <p style={{ fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,0.75)' }}>{data.period?.from} → {data.period?.to}</p>
                </div>
                {[{ label: 'Excel', icon: <FileSpreadsheet style={{ width: 13, height: 13 }} />, fn: exportCSV, color: '#34d399' },
                  { label: 'PDF',   icon: <FileText       style={{ width: 13, height: 13 }} />, fn: exportPDF, color: '#c084fc' }].map(btn => (
                  <button
                    key={btn.label} onClick={btn.fn}
                    style={{
                      display: 'flex', alignItems: 'center', gap: 5, padding: '7px 12px',
                      fontSize: 11, fontWeight: 700, color: btn.color, borderRadius: 9,
                      background: `${btn.color}18`,
                      border: `1px solid ${btn.color}40`,
                      borderTop: `1px solid ${btn.color}60`,
                      borderBottom: `2px solid rgba(0,0,0,0.3)`,
                    }}
                  >
                    {btn.icon}{btn.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Summary strip */}
            <div
              className="grid grid-cols-2 sm:grid-cols-4 gap-4"
              style={{ paddingTop: 16, borderTop: '1px solid rgba(255,255,255,0.06)' }}
            >
              {[
                { label: 'Total Revenue', value: formatCurrency(g.gross_received||0), color: '#34d399' },
                { label: 'Total Cost',    value: formatCurrency(gtc),                  color: '#fb7185' },
                { label: 'Net Status',   value: formatCurrency(gStatus),              color: gStatus>=0?'#34d399':'#fb7185' },
                { label: 'Active Sites', value: String(totalSites),                   color: '#22d3ee' },
              ].map((item, i) => (
                <div key={i}>
                  <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.3)', textTransform: 'uppercase', letterSpacing: '0.12em', marginBottom: 4 }}>{item.label}</p>
                  <p style={{ fontSize: 16, fontWeight: 900, color: item.color, letterSpacing: '-0.02em' }}>{item.value}</p>
                </div>
              ))}
            </div>
          </div>
        </PremiumCard>

        {/* ══════════════════════════════════════════════════
            PART A — 40-Point KPI cards
        ══════════════════════════════════════════════════ */}
        <div>
          <SectionLabel text="Part A · 40-Point Analysis" accent="#2dd4bf" />

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-x-5 gap-y-7 px-1">
            {displayed.map((k, idx) => {
              const pal = KPI_GRADIENTS[idx % KPI_GRADIENTS.length];
              const isNeg = k.type === 'currency' && k.value < 0;
              const valColor = isNeg ? '#fb7185' : pal.accent;
              const displayVal = k.type === 'currency'
                ? formatCurrency(k.value)
                : k.type === 'percent' ? `${k.value}%` : String(k.value);

              return (
                <PremiumCard
                  key={k.no}
                  gradient={pal.bg}
                  accentColor={pal.accent}
                  borderColor={pal.border}
                  cornerSize={8}
                >
                  <div style={{ padding: '14px 14px 14px 14px' }}>
                    {/* Badge + label */}
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 6, marginBottom: 10 }}>
                      <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.55)', fontWeight: 600, lineHeight: 1.35, flex: 1 }}>{k.label}</p>
                      {/* Diamond number badge */}
                      <div style={{
                        width: 20, height: 20, flexShrink: 0,
                        clipPath: 'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                        background: pal.accent,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        fontSize: 9, fontWeight: 900, color: '#000',
                      }}>{k.no}</div>
                    </div>
                    {/* Value */}
                    <p style={{ fontSize: 15, fontWeight: 900, color: valColor, letterSpacing: '-0.02em', lineHeight: 1 }}>
                      {displayVal}
                    </p>
                  </div>
                </PremiumCard>
              );
            })}
          </div>

          {kpis.length > 8 && (
            <div style={{ marginTop: 20, paddingLeft: 4, paddingRight: 4 }}>
              <PremiumCard
                gradient="linear-gradient(145deg,#0a0f1e,#111827)"
                accentColor="#2dd4bf"
                borderColor="#2dd4bf"
                cornerSize={8}
                onClick={() => setShowAllKpis(!showAllKpis)}
              >
                <div style={{ padding: '10px 0', textAlign: 'center', fontSize: 11, fontWeight: 800, color: 'rgba(255,255,255,0.6)', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
                  {showAllKpis ? '▲  Show Less' : `▼  View All ${kpis.length} KPIs`}
                </div>
              </PremiumCard>
            </div>
          )}
        </div>

        {/* ══════════════════════════════════════════════════
            PART B — Site Summary
        ══════════════════════════════════════════════════ */}
        {data.site_table?.length > 0 && (() => {
          const g2   = data.grand_totals || {};
          const gtn2 = g2.transfer_net_effect || 0;
          const gtc2 = (g2.non_supplier_cost||0)+(g2.other_cost||0);
          const gInc2= (g2.cheque_received||0)+(g2.income_from_source||0)+(gtn2>0?gtn2:0);
          const gExp2= gtc2+(gtn2<0?Math.abs(gtn2):0);
          const gSt2 = gInc2 - gExp2;

          const DataGrid = ({ items }) => (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '10px 16px' }}>
              {items.map((d, j) => (
                <div key={j} style={j < 6 ? { paddingBottom: 10, borderBottom: '1px solid rgba(255,255,255,0.06)' } : {}}>
                  <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.35)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 3 }}>{d.l}</p>
                  <p style={{ fontSize: 12, fontWeight: 800, color: d.c }}>{formatCurrency(d.v||0)}</p>
                </div>
              ))}
            </div>
          );

          return (
            <div>
              <SectionLabel text="Part B · Site Summary" accent="#fbbf24" />

              {/* Grand Total — GOLD premium card */}
              <div style={{ paddingLeft: 4, paddingRight: 4 }}>
                <PremiumCard
                  gradient="linear-gradient(145deg,#1c0e00 0%,#3d1f00 40%,#5c2e00 70%,#3d1f00 100%)"
                  accentColor="#fbbf24"
                  borderColor="#d97706"
                  cornerSize={12}
                >
                  <div style={{ padding: '20px' }}>
                    {/* Top accent line */}
                    <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 2, background: 'linear-gradient(90deg,#fbbf24,#f59e0b,#d97706,#f59e0b,#fbbf24)', borderRadius: '14px 14px 0 0', zIndex: 3 }} />

                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 18, marginTop: 4 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                        <div style={{
                          width: 42, height: 42, borderRadius: 11, flexShrink: 0,
                          background: 'linear-gradient(135deg,#fbbf24,#d97706)',
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                          borderTop: '1px solid rgba(255,255,255,0.35)',
                          borderBottom: '2px solid rgba(0,0,0,0.4)',
                        }}>
                          <BarChart3 style={{ width: 19, height: 19, color: '#fff' }} />
                        </div>
                        <div>
                          <p style={{ fontSize: 15, fontWeight: 900, color: '#fff' }}>{companyName}</p>
                          <p style={{ fontSize: 9, color: '#fbbf2488', textTransform: 'uppercase', letterSpacing: '0.12em', marginTop: 2 }}>Grand Total · {totalSites} sites · {data.period?.from}–{data.period?.to}</p>
                        </div>
                      </div>
                      {/* Status badge */}
                      <div style={{ textAlign: 'right' }}>
                        <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.3)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 6 }}>Net Status</p>
                        <div style={{
                          display: 'inline-block', padding: '6px 14px', borderRadius: 8,
                          background: gSt2>=0 ? 'rgba(52,211,153,0.15)' : 'rgba(248,113,133,0.15)',
                          border: `1px solid ${gSt2>=0 ? 'rgba(52,211,153,0.4)' : 'rgba(248,113,133,0.4)'}`,
                          borderBottom: `2px solid ${gSt2>=0 ? 'rgba(5,150,105,0.5)' : 'rgba(220,38,38,0.5)'}`,
                          fontSize: 13, fontWeight: 900,
                          color: gSt2>=0 ? '#34d399' : '#fb7185',
                        }}>
                          {formatCurrency(gSt2)}
                        </div>
                      </div>
                    </div>

                    <DataGrid items={[
                      { l:'Bill Value',         v:g2.total_bill_value,   c:'rgba(255,255,255,0.85)' },
                      { l:'Payment to Parties', v:g2.non_supplier_cost,  c:'rgba(255,255,255,0.85)' },
                      { l:'Other Cost',         v:g2.other_cost,         c:'#fbbf24' },
                      { l:'Site Transfer Net',  v:gtn2,                  c:gtn2>0?'#34d399':gtn2<0?'#fb7185':'rgba(255,255,255,0.4)' },
                      { l:'Total Cost',         v:gtc2,                  c:'rgba(255,255,255,0.85)' },
                      { l:'Gross Received',     v:g2.gross_received,     c:'rgba(255,255,255,0.85)' },
                      { l:'Income from Source', v:g2.income_from_source, c:'#34d399' },
                      { l:'Cheque Received',    v:g2.cheque_received,    c:'#22d3ee' },
                      { l:'Retention Money',    v:g2.retention_money,    c:'rgba(255,255,255,0.4)' },
                    ]} />
                  </div>
                </PremiumCard>
              </div>

              {/* Individual site cards */}
              <div style={{ marginTop: 20, display: 'flex', flexDirection: 'column', gap: 20, paddingLeft: 4, paddingRight: 4 }}>
                {data.site_table.map((s, i) => {
                  const tn = s.transfer_net_effect || 0;
                  const tc = (s.non_supplier_cost||0)+(s.other_cost||0);
                  const inc = (s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
                  const exp = tc+(tn<0?Math.abs(tn):0);
                  const st  = inc - exp;
                  const grad = SITE_GRADIENTS[i % SITE_GRADIENTS.length];

                  // Pick a warm accent for each site
                  const SITE_ACCENTS = ['#60a5fa','#fbbf24','#34d399','#c084fc','#fb7185','#2dd4bf','#a78bfa','#f97316'];
                  const siteAccent = SITE_ACCENTS[i % SITE_ACCENTS.length];

                  return (
                    <PremiumCard
                      key={s.site_id}
                      gradient={grad}
                      accentColor={siteAccent}
                      borderColor={siteAccent}
                      cornerSize={10}
                    >
                      <div style={{ padding: '18px' }}>
                        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 14 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                            {/* Diamond site number */}
                            <div style={{
                              width: 34, height: 34, flexShrink: 0,
                              clipPath: 'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                              background: siteAccent,
                              display: 'flex', alignItems: 'center', justifyContent: 'center',
                              fontSize: 12, fontWeight: 900, color: '#000',
                            }}>{s.sl_no || i+1}</div>
                            <div>
                              <p style={{ fontSize: 14, fontWeight: 900, color: '#fff' }}>{s.site_name}</p>
                              {s.is_office && (
                                <span style={{ fontSize: 9, padding: '2px 8px', borderRadius: 4, background: `${siteAccent}25`, color: siteAccent, fontWeight: 700 }}>Office</span>
                              )}
                            </div>
                          </div>

                          {/* Status */}
                          <div style={{ textAlign: 'right' }}>
                            <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.3)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 5 }}>Status</p>
                            <div style={{
                              display: 'inline-block', padding: '5px 10px', borderRadius: 7,
                              background: st>=0 ? 'rgba(52,211,153,0.15)' : 'rgba(248,113,133,0.15)',
                              border: `1px solid ${st>=0 ? 'rgba(52,211,153,0.35)' : 'rgba(248,113,133,0.35)'}`,
                              borderBottom: `2px solid ${st>=0 ? 'rgba(5,150,105,0.4)' : 'rgba(220,38,38,0.4)'}`,
                              fontSize: 12, fontWeight: 900, color: st>=0 ? '#34d399' : '#fb7185',
                            }}>
                              {formatCurrency(st)}
                            </div>
                          </div>
                        </div>

                        <DataGrid items={[
                          { l:'Bill Value',        v:s.total_bill_value,   c:'rgba(255,255,255,0.8)' },
                          { l:'Pmts/Parties',      v:s.non_supplier_cost,  c:'rgba(255,255,255,0.8)' },
                          { l:'Other Cost',        v:s.other_cost,         c:'#fbbf24' },
                          { l:'Transfer Net',      v:tn,                   c:tn>0?'#34d399':tn<0?'#fb7185':'rgba(255,255,255,0.35)' },
                          { l:'Total Cost',        v:tc,                   c:'rgba(255,255,255,0.8)' },
                          { l:'Gross Received',    v:s.gross_received,     c:'rgba(255,255,255,0.8)' },
                          { l:'Income/Source',     v:s.income_from_source, c:'#34d399' },
                          { l:'Cheque Recv',       v:s.cheque_received,    c:'#22d3ee' },
                          { l:'Retention',         v:s.retention_money,    c:'rgba(255,255,255,0.35)' },
                        ]} />
                      </div>
                    </PremiumCard>
                  );
                })}
              </div>

              {/* Formula */}
              <div style={{ marginTop: 20, paddingLeft: 4, paddingRight: 4 }}>
                <PremiumCard
                  gradient="linear-gradient(145deg,#060d1a,#0c1628)"
                  accentColor="rgba(255,255,255,0.2)"
                  borderColor="rgba(255,255,255,0.1)"
                  cornerSize={8}
                >
                  <div style={{ padding: '16px' }}>
                    <p style={{ fontSize: 10, fontWeight: 800, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', display: 'flex', alignItems: 'center', gap: 6, marginBottom: 12 }}>
                      <Shield style={{ width: 12, height: 12 }} />Status Formula
                    </p>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                      <div style={{ padding: 10, borderRadius: 10, background: 'rgba(52,211,153,0.07)', border: '1px solid rgba(52,211,153,0.18)' }}>
                        <p style={{ fontSize: 9, fontWeight: 700, color: '#34d399', marginBottom: 4 }}>Transfer Net GREEN</p>
                        <p style={{ fontFamily: 'monospace', fontSize: 9, color: 'rgba(52,211,153,0.7)', lineHeight: 1.5 }}>Status = (Cheque + IncomeSrc + TransNet) − TotalCost</p>
                      </div>
                      <div style={{ padding: 10, borderRadius: 10, background: 'rgba(248,113,133,0.07)', border: '1px solid rgba(248,113,133,0.18)' }}>
                        <p style={{ fontSize: 9, fontWeight: 700, color: '#fb7185', marginBottom: 4 }}>Transfer Net RED</p>
                        <p style={{ fontFamily: 'monospace', fontSize: 9, color: 'rgba(248,113,133,0.7)', lineHeight: 1.5 }}>Status = (Cheque + IncomeSrc) − (TotalCost + |TransNet|)</p>
                      </div>
                    </div>
                  </div>
                </PremiumCard>
              </div>
            </div>
          );
        })()}

        {/* Footer */}
        <p style={{ textAlign: 'center', fontSize: 9, color: 'rgba(255,255,255,0.18)', textTransform: 'uppercase', letterSpacing: '0.15em', paddingBottom: 8 }}>
          {companyName} · {new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Site Pe
        </p>

      </div>
    </div>
  );
};

export default CompanyReportPage;
