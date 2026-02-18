import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { ArrowLeft, BarChart3, Loader2, FileSpreadsheet, FileText, Building2,
         Calendar, Shield, X, Info, Database, Layers, TrendingUp, TrendingDown } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// ── Card palette: light vibrant backgrounds + matching accent/shadow colours ──
const KPI_PALETTE = [
  { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', accent: '#16a34a', shadow: '34,197,94'  },  // emerald
  { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe)', accent: '#2563eb', shadow: '59,130,246' },  // blue
  { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe)', accent: '#7c3aed', shadow: '124,58,237' }, // violet
  { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7)', accent: '#d97706', shadow: '245,158,11' }, // amber
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', accent: '#0d9488', shadow: '20,184,166' }, // teal
  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6)', accent: '#e11d48', shadow: '244,63,94'  }, // rose
  { bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff)', accent: '#a21caf', shadow: '192,38,211' }, // fuchsia
  { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe)', accent: '#0284c7', shadow: '14,165,233' }, // sky
];

const SITE_PALETTE = [
  { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#e0e7ff)', accent: '#3b82f6', shadow: '59,130,246' },
  { bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff,#ede9fe)', accent: '#9333ea', shadow: '147,51,234' },
  { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fef3c7)', accent: '#ea580c', shadow: '234,88,12'  },
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#d1fae5)', accent: '#059669', shadow: '5,150,105'  },
  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fce7f3)', accent: '#e11d48', shadow: '225,29,72'  },
  { bg: 'linear-gradient(145deg,#fefce8,#fef9c3,#fef3c7)', accent: '#ca8a04', shadow: '202,138,4'  },
];

// ── The elevated card ── rounded corners, light bg, strong 3D float shadow ──
const FloatCard = ({ children, bg, accent, shadow, className = '', style = {}, onClick }) => (
  <div
    className={className}
    onClick={onClick}
    style={{
      position: 'relative',
      borderRadius: 18,
      background: bg,
      // TOP highlight = bright edge, gives the raised-surface look
      borderTop: '1.5px solid rgba(255,255,255,0.95)',
      borderLeft: '1px solid rgba(255,255,255,0.7)',
      borderRight: '1px solid rgba(255,255,255,0.4)',
      // BOTTOM edge = depth shadow, makes it look thick/elevated
      borderBottom: `3px solid rgba(${shadow},0.22)`,
      // Box shadow = the card physically floating above the page
      boxShadow: [
        `0 2px 4px rgba(${shadow},0.10)`,
        `0 8px 20px rgba(${shadow},0.14)`,
        `0 20px 48px rgba(${shadow},0.10)`,
        `0 1px 0 rgba(255,255,255,0.9) inset`,
      ].join(','),
      overflow: 'hidden',
      transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
      cursor: onClick ? 'pointer' : 'default',
      ...style,
    }}
    onMouseEnter={e => {
      e.currentTarget.style.transform = 'translateY(-4px) scale(1.012)';
      e.currentTarget.style.boxShadow = [
        `0 4px 8px rgba(${shadow},0.13)`,
        `0 16px 36px rgba(${shadow},0.20)`,
        `0 32px 64px rgba(${shadow},0.12)`,
        `0 1px 0 rgba(255,255,255,0.9) inset`,
      ].join(',');
    }}
    onMouseLeave={e => {
      e.currentTarget.style.transform = 'translateY(0) scale(1)';
      e.currentTarget.style.boxShadow = [
        `0 2px 4px rgba(${shadow},0.10)`,
        `0 8px 20px rgba(${shadow},0.14)`,
        `0 20px 48px rgba(${shadow},0.10)`,
        `0 1px 0 rgba(255,255,255,0.9) inset`,
      ].join(',');
    }}
  >
    {/* subtle inner gloss streak at top */}
    <div style={{
      position: 'absolute', top: 0, left: 0, right: 0, height: 48, pointerEvents: 'none',
      background: 'linear-gradient(180deg,rgba(255,255,255,0.55) 0%,transparent 100%)',
      borderRadius: '18px 18px 0 0',
    }} />
    {/* accent colour shimmer top-right */}
    <div style={{
      position: 'absolute', top: 0, right: 0, width: 100, height: 100, pointerEvents: 'none',
      background: `radial-gradient(circle at top right, rgba(${shadow},0.12) 0%, transparent 70%)`,
    }} />
    <div style={{ position: 'relative', zIndex: 2 }}>{children}</div>
  </div>
);

// ── Group colour map ─────────────────────────────────────────────────────────
const GROUP_STYLES = {
  Revenue:   { accent: '#059669', shadow: '5,150,105',   bg: 'linear-gradient(135deg,#f0fdf4,#dcfce7)',   icon: '💰' },
  Bills:     { accent: '#dc2626', shadow: '220,38,38',   bg: 'linear-gradient(135deg,#fff1f2,#ffe4e6)',   icon: '🧾' },
  Payments:  { accent: '#2563eb', shadow: '37,99,235',   bg: 'linear-gradient(135deg,#eff6ff,#dbeafe)',   icon: '💸' },
  Cost:      { accent: '#d97706', shadow: '217,119,6',   bg: 'linear-gradient(135deg,#fffbeb,#fef3c7)',   icon: '📊' },
  Profit:    { accent: '#7c3aed', shadow: '124,58,237',  bg: 'linear-gradient(135deg,#f5f3ff,#ede9fe)',   icon: '📈' },
  Dues:      { accent: '#e11d48', shadow: '225,29,72',   bg: 'linear-gradient(135deg,#fff1f2,#ffe4e6)',   icon: '⏳' },
  Salary:    { accent: '#0891b2', shadow: '8,145,178',   bg: 'linear-gradient(135deg,#f0f9ff,#e0f2fe)',   icon: '👷' },
  Analysis:  { accent: '#0d9488', shadow: '13,148,136',  bg: 'linear-gradient(135deg,#f0fdfa,#ccfbf1)',   icon: '🔍' },
  Finance:   { accent: '#ca8a04', shadow: '202,138,4',   bg: 'linear-gradient(135deg,#fefce8,#fef9c3)',   icon: '🏦' },
  Income:    { accent: '#16a34a', shadow: '22,163,74',   bg: 'linear-gradient(135deg,#f0fdf4,#dcfce7)',   icon: '✨' },
  Materials: { accent: '#9333ea', shadow: '147,51,234',  bg: 'linear-gradient(135deg,#fdf4ff,#fae8ff)',   icon: '🧱' },
  Suppliers: { accent: '#0f766e', shadow: '15,118,110',  bg: 'linear-gradient(135deg,#f0fdfa,#ccfbf1)',   icon: '🏭' },
};

// ── KPI Drilldown Modal ───────────────────────────────────────────────────────
const KpiModal = ({ kpi, onClose }) => {
  if (!kpi) return null;
  const gs = GROUP_STYLES[kpi.group] || GROUP_STYLES.Analysis;
  const d  = kpi.details || {};
  const isNeg = kpi.type === 'currency' && kpi.value < 0;
  const valColor = isNeg ? '#dc2626' : gs.accent;
  const displayVal = kpi.type === 'currency'
    ? formatCurrency(kpi.value)
    : kpi.type === 'percent' ? `${kpi.value}%`
    : String(kpi.value);

  const Section = ({ icon, title, children, accent }) => (
    <div style={{ borderRadius: 14, overflow: 'hidden', border: `1px solid rgba(${gs.shadow},0.14)`, marginBottom: 12 }}>
      <div style={{ padding: '10px 16px', background: `rgba(${gs.shadow},0.07)`, display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{ fontSize: 14 }}>{icon}</span>
        <p style={{ fontSize: 11, fontWeight: 800, color: accent || gs.accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0 }}>{title}</p>
      </div>
      <div style={{ padding: '12px 16px', background: '#fff' }}>{children}</div>
    </div>
  );

  return (
    <div style={{
      position: 'fixed', inset: 0, zIndex: 9999,
      background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)',
      display: 'flex', alignItems: 'flex-end', justifyContent: 'center',
      padding: '0 0 0 0',
    }} onClick={onClose}>
      <div
        onClick={e => e.stopPropagation()}
        style={{
          width: '100%', maxWidth: 520, maxHeight: '90vh',
          background: '#f8fafc', borderRadius: '24px 24px 0 0',
          overflow: 'hidden', display: 'flex', flexDirection: 'column',
          boxShadow: '0 -8px 48px rgba(0,0,0,0.18)',
          animation: 'slideUp 0.28s cubic-bezier(.4,0,.2,1)',
        }}
      >
        <style>{`@keyframes slideUp { from { transform: translateY(60px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }`}</style>

        {/* ── Modal Header ── */}
        <div style={{ padding: '20px 20px 16px', background: gs.bg, borderBottom: `2px solid rgba(${gs.shadow},0.12)`, flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
            <div style={{ flex: 1, paddingRight: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                <span style={{ fontSize: 16 }}>{gs.icon}</span>
                <span style={{ fontSize: 10, fontWeight: 800, color: gs.accent, textTransform: 'uppercase', letterSpacing: '0.12em' }}>{kpi.group}</span>
                <span style={{ fontSize: 10, color: '#94a3b8', background: '#f1f5f9', padding: '1px 7px', borderRadius: 20, fontWeight: 700 }}>#{kpi.no}</span>
              </div>
              <p style={{ fontSize: 14, fontWeight: 900, color: '#0f172a', margin: '0 0 8px', lineHeight: 1.3 }}>{kpi.label}</p>
              <p style={{ fontSize: 22, fontWeight: 900, color: valColor, margin: 0, letterSpacing: '-0.02em' }}>{displayVal}</p>
            </div>
            <button onClick={onClose} style={{ padding: 8, borderRadius: 10, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', flexShrink: 0 }}>
              <X style={{ width: 16, height: 16, color: '#64748b' }} />
            </button>
          </div>
          {/* Drag handle */}
          <div style={{ width: 36, height: 4, borderRadius: 2, background: 'rgba(0,0,0,0.12)', margin: '12px auto 0' }} />
        </div>

        {/* ── Scrollable content ── */}
        <div style={{ overflowY: 'auto', flex: 1, padding: '16px' }}>

          {/* What is this */}
          {d.note && (
            <Section icon="💡" title="What is this?">
              <p style={{ fontSize: 13, color: '#475569', lineHeight: 1.6, margin: 0 }}>{d.note}</p>
            </Section>
          )}

          {/* Formula */}
          {d.formula && (
            <Section icon="🧮" title="Formula">
              <div style={{ fontFamily: 'monospace', fontSize: 12, color: gs.accent, background: `rgba(${gs.shadow},0.06)`, padding: '10px 12px', borderRadius: 8, lineHeight: 1.7 }}>
                {d.formula}
              </div>
            </Section>
          )}

          {/* Data Source */}
          {d.data_source && (
            <Section icon="🗄️" title="Data Source">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Database style={{ width: 14, height: 14, color: gs.accent, flexShrink: 0 }} />
                <p style={{ fontSize: 13, color: '#475569', margin: 0 }}>{d.data_source}</p>
              </div>
            </Section>
          )}

          {/* Extra sections (formula breakdown, etc.) */}
          {(d.extra_sections || []).map((sec, si) => (
            <Section key={si} icon="📋" title={sec.title}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                {(sec.rows || []).map((row, ri) => {
                  const isTotal = row.label?.startsWith('=') || row.label?.startsWith('TOTAL') || row.label?.includes('TOTAL') || row.label?.includes('PROFIT') || row.label?.includes('EXPENSE');
                  const rVal = typeof row.value === 'number'
                    ? (Math.abs(row.value) > 1 || row.value === 0 ? formatCurrency(row.value) : row.value)
                    : String(row.value);
                  const rColor = typeof row.value === 'number'
                    ? (row.value < 0 ? '#dc2626' : row.value > 0 ? '#059669' : '#94a3b8')
                    : gs.accent;
                  return (
                    <div key={ri} style={{
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                      padding: '8px 10px', borderRadius: 8,
                      background: isTotal ? `rgba(${gs.shadow},0.08)` : 'transparent',
                      borderTop: isTotal ? `1px solid rgba(${gs.shadow},0.15)` : 'none',
                      marginTop: isTotal ? 6 : 0,
                    }}>
                      <p style={{ fontSize: 12, color: isTotal ? '#0f172a' : '#64748b', fontWeight: isTotal ? 800 : 500, margin: 0 }}>{row.label?.replace(/^= /, '')}</p>
                      <p style={{ fontSize: 13, fontWeight: 800, color: isTotal ? gs.accent : rColor, margin: 0 }}>{rVal}</p>
                    </div>
                  );
                })}
              </div>
            </Section>
          ))}

          {/* Site Breakdown */}
          {(d.site_breakdown || []).length > 0 && (
            <Section icon="🏗️" title="Site-wise Breakdown">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {d.site_breakdown.map((s, si) => {
                  const total = d.site_breakdown.reduce((a, b) => a + (b.value || 0), 0);
                  const pct = total !== 0 ? Math.abs(Math.round((s.value / total) * 100)) : 0;
                  const sColor = (s.value || 0) < 0 ? '#dc2626' : gs.accent;
                  return (
                    <div key={si}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                        <p style={{ fontSize: 12, fontWeight: 700, color: '#374151', margin: 0 }}>{s.site}</p>
                        <p style={{ fontSize: 13, fontWeight: 900, color: sColor, margin: 0 }}>{formatCurrency(s.value || 0)}</p>
                      </div>
                      {/* Progress bar */}
                      <div style={{ height: 5, borderRadius: 3, background: '#f1f5f9', overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${pct}%`, borderRadius: 3, background: `rgba(${gs.shadow},0.5)`, transition: 'width 0.6s' }} />
                      </div>
                    </div>
                  );
                })}
                {/* Reconciliation */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 10px', borderRadius: 8, background: `rgba(${gs.shadow},0.08)`, marginTop: 8, borderTop: `1px solid rgba(${gs.shadow},0.15)` }}>
                  <p style={{ fontSize: 11, fontWeight: 800, color: '#0f172a', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>✓ Total</p>
                  <p style={{ fontSize: 13, fontWeight: 900, color: gs.accent, margin: 0 }}>
                    {formatCurrency(d.site_breakdown.reduce((a, b) => a + (b.value || 0), 0))}
                  </p>
                </div>
              </div>
            </Section>
          )}

          {/* Filters applied */}
          <Section icon="🔎" title="Filters Applied">
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {['All Active Sites', `Period: ${d.formula ? '(current FY)' : ''}`, 'Excludes: Site-to-Site Transfer Bills'].map((tag, ti) => (
                <span key={ti} style={{ fontSize: 10, padding: '3px 9px', borderRadius: 20, background: `rgba(${gs.shadow},0.10)`, color: gs.accent, fontWeight: 700 }}>{tag}</span>
              ))}
            </div>
          </Section>

        </div>
      </div>
    </div>
  );
};

const CompanyReportPage = () => {
  const navigate = useNavigate();
  const { company } = useAuth();
  const [data, setData]           = useState(null);
  const [loading, setLoading]     = useState(true);
  const [selectedKpi, setSelectedKpi] = useState(null);
  const [showAllKpis, setShowAll] = useState(false);
  const companyName = company?.name || 'Company';

  useEffect(() => {
    api.get('/api/simple-reports/company/detailed-analysis')
      .then(r => setData(r.data)).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const exportCSV = () => {
    if (!data) return;
    const headers = ['#','Site','Bill Value','Payments','Other Cost','Transfer Net','Total Cost','Gross Recv','Income Src','Cheque','Retention','Status'];
    const rows = data.site_table.map(s => {
      const tn=s.transfer_net_effect||0,tc=(s.non_supplier_cost||0)+(s.other_cost||0);
      const inc=(s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0),exp=tc+(tn<0?Math.abs(tn):0);
      return [s.sl_no,s.site_name,s.total_bill_value,s.non_supplier_cost,s.other_cost,tn,tc,s.gross_received,s.income_from_source,s.cheque_received,s.retention_money||0,inc-exp];
    });
    let csv = 'Company Report\n\nPart A\nNo,Label,Value\n';
    csv += data.kpis.map(k=>[`#${k.no}`,k.label,k.value].join(',')).join('\n');
    csv += '\n\nPart B\n'+headers.join(',')+'\n'+rows.map(r=>r.join(',')).join('\n');
    const gt=data.grand_totals||{},gtn2=gt.transfer_net_effect||0,gtc2=(gt.non_supplier_cost||0)+(gt.other_cost||0);
    const gI=(gt.cheque_received||0)+(gt.income_from_source||0)+(gtn2>0?gtn2:0),gE=gtc2+(gtn2<0?Math.abs(gtn2):0);
    csv+=`\n,GRAND TOTAL,${gt.total_bill_value||0},${gt.non_supplier_cost||0},${gt.other_cost||0},${gtn2},${gtc2},${gt.gross_received||0},${gt.income_from_source||0},${gt.cheque_received||0},${gt.retention_money||0},${gI-gE}`;
    const blob=new Blob([csv],{type:'text/csv'}),url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download=`Company_Report_${new Date().toISOString().slice(0,10)}.csv`;a.click();URL.revokeObjectURL(url);
    toast.success('Exported');
  };

  const exportPDF = () => {
    if (!data) return;
    const fmt = v => '₹' + Math.abs(v || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 }) + (v < 0 ? ' (-)' : '');
    const g2 = data.grand_totals || {};
    const gtn2 = g2.transfer_net_effect || 0;
    const gtc2 = (g2.non_supplier_cost||0) + (g2.other_cost||0);
    const gInc2 = (g2.cheque_received||0) + (g2.income_from_source||0) + (gtn2>0?gtn2:0);
    const gExp2 = gtc2 + (gtn2<0?Math.abs(gtn2):0);
    const gSt2 = gInc2 - gExp2;

    const KPI_COLORS = ['#f0fdf4','#eff6ff','#f5f3ff','#fffbeb','#f0fdfa','#fff1f2','#fdf4ff','#f0f9ff'];
    const KPI_ACCENTS = ['#16a34a','#2563eb','#7c3aed','#d97706','#0d9488','#e11d48','#a21caf','#0284c7'];
    const SITE_COLORS = ['#eff6ff','#fdf4ff','#fff7ed','#f0fdfa','#fff1f2','#fefce8'];
    const SITE_BORDERS = ['#93c5fd','#d8b4fe','#fdba74','#6ee7b7','#fda4af','#fde047'];

    let kpiHtml = (data.kpis || []).map((k, i) => {
      const bg = KPI_COLORS[i % KPI_COLORS.length];
      const ac = KPI_ACCENTS[i % KPI_ACCENTS.length];
      const v = k.type==='currency' ? fmt(k.value) : k.type==='percent' ? k.value+'%' : String(k.value);
      const valColor = (k.type==='currency' && k.value < 0) ? '#dc2626' : ac;
      return `<div style="background:${bg};border:1px solid ${ac}30;border-radius:12px;padding:12px;border-bottom:3px solid ${ac}40;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;">
          <p style="font-size:9px;color:#64748b;font-weight:600;margin:0;line-height:1.4;flex:1">${k.label}</p>
          <span style="background:${ac};color:#fff;font-size:8px;font-weight:900;padding:2px 5px;border-radius:5px;min-width:18px;text-align:center">${k.no}</span>
        </div>
        <p style="font-size:15px;font-weight:900;color:${valColor};margin:0">${v}</p>
      </div>`;
    }).join('');

    let siteHtml = (data.site_table || []).map((s, i) => {
      const tn = s.transfer_net_effect || 0;
      const tc = (s.non_supplier_cost||0)+(s.other_cost||0);
      const inc = (s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
      const exp = tc+(tn<0?Math.abs(tn):0);
      const st = inc - exp;
      const bg = SITE_COLORS[i % SITE_COLORS.length];
      const bd = SITE_BORDERS[i % SITE_BORDERS.length];
      const rows = [
        ['Bill Value','#7c3aed',s.total_bill_value],['Pmts/Parties','#0891b2',s.non_supplier_cost],
        ['Other Cost','#d97706',s.other_cost],['Transfer Net',tn>0?'#059669':tn<0?'#dc2626':'#94a3b8',tn],
        ['Total Cost','#e11d48',tc],['Gross Received','#059669',s.gross_received],
        ['Income/Source','#16a34a',s.income_from_source],['Cheque Recv','#0284c7',s.cheque_received],
        ['Retention','#f59e0b',s.retention_money],
      ];
      return `<div style="background:${bg};border:1.5px solid ${bd};border-radius:14px;padding:16px;border-bottom:3px solid ${bd};border-left:4px solid ${bd};">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
          <div style="display:flex;align-items:center;gap:10px;">
            <div style="background:${bd};color:#fff;width:30px;height:30px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:13px;flex-shrink:0;">${s.sl_no||i+1}</div>
            <strong style="font-size:14px;color:#0f172a">${s.site_name}</strong>
          </div>
          <div style="background:${st>=0?'#f0fdf4':'#fff1f2'};border:1px solid ${st>=0?'#bbf7d0':'#fecdd3'};padding:5px 12px;border-radius:8px;font-weight:900;font-size:13px;color:${st>=0?'#059669':'#dc2626'}">${fmt(st)}</div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px 10px;">
          ${rows.map((r,j) => `<div style="${j<6?'padding-bottom:7px;border-bottom:1px solid rgba(0,0,0,0.06)':''}"><p style="font-size:8px;color:#94a3b8;text-transform:uppercase;letter-spacing:0.07em;margin:0 0 2px">${r[0]}</p><p style="font-size:11px;font-weight:800;color:${r[1]};margin:0">${fmt(r[2])}</p></div>`).join('')}
        </div>
      </div>`;
    }).join('');

    const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Company Report — ${companyName}</title>
    <style>
      *{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
      body{font-family:-apple-system,BlinkMacSystemFont,'Inter',Arial,sans-serif;margin:0;padding:0;background:linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%);min-height:100vh}
      .wrap{max-width:800px;margin:0 auto;padding:24px}
      .header{background:#fff;border-radius:16px;padding:20px;margin-bottom:24px;border:1px solid #e2e8f0;border-bottom:3px solid #e2e8f0}
      .print-btn{background:#0d9488;color:#fff;border:none;padding:10px 20px;border-radius:8px;font-size:12px;font-weight:700;cursor:pointer;margin-bottom:16px}
      .print-btn:hover{background:#0f766e}
      @media print{.print-btn{display:none}body{background:#f8fafc}}
      h1{font-size:22px;font-weight:900;color:#0f172a;margin:0}
      .meta{font-size:10px;color:#94a3b8;margin-top:4px}
      .summary{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-top:16px;padding-top:14px;border-top:1px solid #f1f5f9}
      .sum-box{padding:10px 12px;border-radius:10px}
      .sum-label{font-size:9px;color:#94a3b8;text-transform:uppercase;letter-spacing:0.1em;margin:0 0 3px}
      .sum-val{font-size:16px;font-weight:900;margin:0}
      .section-title{font-size:11px;font-weight:800;color:#94a3b8;letter-spacing:0.12em;text-transform:uppercase;margin:24px 0 14px}
      .kpi-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
      .site-list{display:flex;flex-direction:column;gap:14px}
    </style></head>
    <body><div class="wrap">
      <button class="print-btn" onclick="window.print()">🖨️ Save as PDF</button>
      <div class="header">
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:14px">
          <div style="width:40px;height:40px;border-radius:10px;background:linear-gradient(135deg,#14b8a6,#0891b2);display:flex;align-items:center;justify-content:center">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/></svg>
          </div>
          <div>
            <p style="font-size:10px;color:#0d9488;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;margin:0 0 2px">${companyName}</p>
            <h1>Company Report</h1>
            <p class="meta">40-Point Analysis · Site Summary · ${data.period?.from} → ${data.period?.to}</p>
          </div>
        </div>
        <div class="summary">
          <div class="sum-box" style="background:rgba(5,150,105,0.06);border:1px solid rgba(5,150,105,0.15)"><p class="sum-label">Total Revenue</p><p class="sum-val" style="color:#059669">${fmt(g2.gross_received||0)}</p></div>
          <div class="sum-box" style="background:rgba(220,38,38,0.06);border:1px solid rgba(220,38,38,0.15)"><p class="sum-label">Total Cost</p><p class="sum-val" style="color:#dc2626">${fmt(gtc2)}</p></div>
          <div class="sum-box" style="background:rgba(${gSt2>=0?'5,150,105':'220,38,38'},0.06);border:1px solid rgba(${gSt2>=0?'5,150,105':'220,38,38'},0.15)"><p class="sum-label">Net Status</p><p class="sum-val" style="color:${gSt2>=0?'#059669':'#dc2626'}">${fmt(gSt2)}</p></div>
          <div class="sum-box" style="background:rgba(2,132,199,0.06);border:1px solid rgba(2,132,199,0.15)"><p class="sum-label">Active Sites</p><p class="sum-val" style="color:#0284c7">${data.site_table?.length||0}</p></div>
        </div>
      </div>
      <p class="section-title">Part A · 40-Point Analysis</p>
      <div class="kpi-grid">${kpiHtml}</div>
      <p class="section-title">Part B · Site Summary</p>
      <div class="site-list">${siteHtml}</div>
      <p style="text-align:center;font-size:9px;color:#cbd5e1;text-transform:uppercase;letter-spacing:0.15em;margin-top:24px">${companyName} · ${new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Site Pe</p>
    </div></body></html>`;

    const pw = window.open('', '_blank');
    if (!pw) { toast.error('Pop-up blocked — allow pop-ups and try again'); return; }
    pw.document.write(html);
    pw.document.close();
    toast.success('PDF report opened in new tab');
  };

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>;
  if (!data)   return <div className="text-center py-20 text-slate-400">Failed to load report</div>;

  const kpis      = data.kpis || [];
  const displayed = showAllKpis ? kpis : kpis.slice(0, 8);
  const totalSites= data.site_table?.length || 0;
  const g         = data.grand_totals || {};
  const gtn       = g.transfer_net_effect || 0;
  const gtc       = (g.non_supplier_cost||0)+(g.other_cost||0);
  const gInc      = (g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0);
  const gExp      = gtc+(gtn<0?Math.abs(gtn):0);
  const gStatus   = gInc - gExp;

  const Label = ({ text }) => (
    <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', marginBottom: 20 }}>
      {text}
    </p>
  );

  const MetricGrid = ({ rows, textColor = '#1e293b' }) => (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '12px 10px' }}>
      {rows.map((d, j) => (
        <div key={j} style={j < 6 ? { paddingBottom: 10, borderBottom: '1px solid rgba(0,0,0,0.06)' } : {}}>
          <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.09em', marginBottom: 3, fontWeight: 600 }}>{d.l}</p>
          <p style={{ fontSize: 12, fontWeight: 800, color: d.c || textColor }}>{d.disp !== undefined ? d.disp : formatCurrency(d.v || 0)}</p>
        </div>
      ))}
    </div>
  );

  return (
    // Light neutral page background so light cards contrast and float
    <div
      className="-m-4 sm:-m-6 min-h-screen"
      style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }}
      data-testid="company-report-page"
    >
      {/* KPI Drilldown Modal */}
      {selectedKpi && <KpiModal kpi={selectedKpi} onClose={() => setSelectedKpi(null)} />}
      <div className="max-w-2xl mx-auto px-4 py-6 space-y-8">

        {/* ═══ HEADER ══════════════════════════════════════════════════ */}
        <FloatCard
          bg="linear-gradient(145deg,#ffffff,#f8fafc)"
          accent="#0d9488"
          shadow="20,184,166"
        >
          <div style={{ padding: '20px' }}>
            <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12, marginBottom: 20 }}>
              {/* Left: back + icon + title */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <button
                  onClick={() => navigate('/dashboard')}
                  style={{ padding: 8, borderRadius: 10, background: '#f1f5f9', border: '1px solid #e2e8f0', color: '#64748b', cursor: 'pointer' }}
                >
                  <ArrowLeft style={{ width: 15, height: 15 }} />
                </button>

                <div style={{
                  width: 44, height: 44, borderRadius: 12, flexShrink: 0,
                  background: 'linear-gradient(135deg,#14b8a6,#0891b2)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  boxShadow: '0 4px 14px rgba(20,184,166,0.35), 0 1px 0 rgba(255,255,255,0.6) inset',
                }}>
                  <BarChart3 style={{ width: 20, height: 20, color: '#fff' }} />
                </div>

                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5, marginBottom: 2 }}>
                    <Building2 style={{ width: 11, height: 11, color: '#0d9488' }} />
                    <span style={{ fontSize: 10, fontWeight: 700, color: '#0d9488', letterSpacing: '0.1em', textTransform: 'uppercase' }}>{companyName}</span>
                  </div>
                  <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', letterSpacing: '-0.02em', lineHeight: 1 }}>Company Report</h1>
                  <p style={{ fontSize: 10, color: '#94a3b8', marginTop: 3 }}>40-Point Analysis · Site Summary</p>
                </div>
              </div>

              {/* Right: period + export */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                <div style={{ textAlign: 'right', marginRight: 4 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 4, color: '#94a3b8', fontSize: 9, marginBottom: 3, textTransform: 'uppercase', letterSpacing: '0.1em' }}>
                    <Calendar style={{ width: 10, height: 10 }} />Period
                  </div>
                  <p style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>{data.period?.from} → {data.period?.to}</p>
                </div>

                {[{ lbl: 'Excel', icon: <FileSpreadsheet style={{ width: 13, height: 13 }} />, fn: exportCSV, clr: '5,150,105',   txt: '#059669' },
                  { lbl: 'PDF',   icon: <FileText       style={{ width: 13, height: 13 }} />, fn: exportPDF, clr: '124,58,237',  txt: '#7c3aed' }].map(btn => (
                  <button key={btn.lbl} onClick={btn.fn} style={{
                    display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px',
                    fontSize: 11, fontWeight: 700, color: btn.txt, borderRadius: 10, cursor: 'pointer',
                    background: `rgba(${btn.clr},0.08)`,
                    border: `1px solid rgba(${btn.clr},0.25)`,
                    boxShadow: `0 2px 8px rgba(${btn.clr},0.12), 0 1px 0 rgba(255,255,255,0.8) inset`,
                  }}>{btn.icon}{btn.lbl}</button>
                ))}
              </div>
            </div>

            {/* Summary row */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: 12, paddingTop: 16, borderTop: '1px solid #f1f5f9' }}>
              {[
                { label: 'Total Revenue', value: formatCurrency(g.gross_received||0), color: '#059669', shadow: '5,150,105' },
                { label: 'Total Cost',    value: formatCurrency(gtc),                  color: '#dc2626', shadow: '220,38,38' },
                { label: 'Net Status',   value: formatCurrency(gStatus),              color: gStatus>=0?'#059669':'#dc2626', shadow: gStatus>=0?'5,150,105':'220,38,38' },
                { label: 'Active Sites', value: String(totalSites),                   color: '#0284c7', shadow: '2,132,199' },
              ].map((item, i) => (
                <div key={i} style={{
                  padding: '12px 14px', borderRadius: 12,
                  background: `rgba(${item.shadow},0.05)`,
                  border: `1px solid rgba(${item.shadow},0.12)`,
                  boxShadow: `0 2px 8px rgba(${item.shadow},0.08), 0 1px 0 rgba(255,255,255,0.9) inset`,
                }}>
                  <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 4 }}>{item.label}</p>
                  <p style={{ fontSize: 17, fontWeight: 900, color: item.color, letterSpacing: '-0.02em' }}>{item.value}</p>
                </div>
              ))}
            </div>
          </div>
        </FloatCard>

        {/* ═══ PART A — 40-Point KPI CARDS ════════════════════════════ */}
        <div>
          <Label text="Part A · 40-Point Analysis" />

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: '18px 14px' }}>
            {displayed.map((k, idx) => {
              const gs = GROUP_STYLES[k.group] || {};
              const pal = KPI_PALETTE[idx % KPI_PALETTE.length];
              const isNeg = k.type === 'currency' && k.value < 0;
              const cardAccent = gs.accent || pal.accent;
              const cardBg = gs.bg || pal.bg;
              const cardShadow = pal.shadow;
              const valColor = isNeg ? '#dc2626' : cardAccent;
              const displayVal = k.type === 'currency'
                ? formatCurrency(k.value)
                : k.type === 'percent' ? `${k.value}%` : String(k.value);

              return (
                <FloatCard key={k.no} bg={cardBg} accent={cardAccent} shadow={cardShadow}
                  style={{ cursor: 'pointer' }} onClick={() => setSelectedKpi(k)}>
                  <div style={{ padding: '14px' }}>
                    {/* Badge row */}
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 6, marginBottom: 10 }}>
                      <p style={{ fontSize: 10, fontWeight: 600, color: '#475569', lineHeight: 1.4, flex: 1 }}>{k.label}</p>
                      {/* Number badge — small filled pill */}
                      <span style={{
                        flexShrink: 0, minWidth: 20, height: 20, borderRadius: 6, padding: '0 5px',
                        background: cardAccent, color: '#fff', fontSize: 9, fontWeight: 900,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        boxShadow: `0 2px 6px rgba(${cardShadow},0.35)`,
                      }}>{k.no}</span>
                    </div>
                    <p style={{ fontSize: 16, fontWeight: 900, color: valColor, letterSpacing: '-0.02em', lineHeight: 1 }}>
                      {displayVal}
                    </p>
                    {/* Tap hint */}
                    <p style={{ fontSize: 9, color: `rgba(${cardShadow},0.5)`, marginTop: 6, fontWeight: 600 }}>Tap for details →</p>
                  </div>
                </FloatCard>
              );
            })}
          </div>

          {kpis.length > 8 && (
            <FloatCard
              bg="linear-gradient(145deg,#f8fafc,#f1f5f9)"
              accent="#0d9488"
              shadow="20,184,166"
              style={{ marginTop: 16, textAlign: 'center' }}
              onClick={() => setShowAll(!showAllKpis)}
            >
              <div style={{ padding: '11px', fontSize: 11, fontWeight: 800, color: '#0d9488', letterSpacing: '0.1em', textTransform: 'uppercase' }}>
                {showAllKpis ? '▲ Show Less' : `▼ View All ${kpis.length} KPIs`}
              </div>
            </FloatCard>
          )}
        </div>

        {/* ═══ PART B — Site Summary ═══════════════════════════════════ */}
        {data.site_table?.length > 0 && (() => {
          const g2   = data.grand_totals || {};
          const gtn2 = g2.transfer_net_effect || 0;
          const gtc2 = (g2.non_supplier_cost||0)+(g2.other_cost||0);
          const gInc2= (g2.cheque_received||0)+(g2.income_from_source||0)+(gtn2>0?gtn2:0);
          const gExp2= gtc2+(gtn2<0?Math.abs(gtn2):0);
          const gSt2 = gInc2 - gExp2;

          return (
            <div>
              <Label text="Part B · Site Summary" />

              {/* Grand Total — white premium card with teal accent */}
              <FloatCard
                bg="linear-gradient(145deg,#ffffff,#f0fdfa)"
                accent="#0d9488"
                shadow="20,184,166"
              >
                <div style={{ padding: '20px' }}>
                  {/* teal left accent bar */}
                  <div style={{ position: 'absolute', left: 0, top: 20, bottom: 20, width: 4, borderRadius: '0 4px 4px 0', background: 'linear-gradient(180deg,#14b8a6,#0891b2)' }} />

                  <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 18, paddingLeft: 10 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      <div style={{
                        width: 42, height: 42, borderRadius: 11, flexShrink: 0,
                        background: 'linear-gradient(135deg,#14b8a6,#0891b2)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        boxShadow: '0 4px 14px rgba(20,184,166,0.35)',
                      }}>
                        <BarChart3 style={{ width: 19, height: 19, color: '#fff' }} />
                      </div>
                      <div>
                        <p style={{ fontSize: 15, fontWeight: 900, color: '#0f172a' }}>{companyName}</p>
                        <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginTop: 2 }}>Grand Total · {totalSites} sites · {data.period?.from}–{data.period?.to}</p>
                      </div>
                    </div>

                    <div style={{ textAlign: 'right' }}>
                      <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 6 }}>Net Status</p>
                      <div style={{
                        display: 'inline-block', padding: '7px 14px', borderRadius: 10,
                        background: gSt2>=0 ? '#f0fdf4' : '#fff1f2',
                        border: `1px solid ${gSt2>=0 ? '#bbf7d0' : '#fecdd3'}`,
                        boxShadow: `0 2px 8px rgba(${gSt2>=0?'5,150,105':'220,38,38'},0.12)`,
                        fontSize: 14, fontWeight: 900,
                        color: gSt2>=0 ? '#059669' : '#dc2626',
                      }}>{formatCurrency(gSt2)}</div>
                    </div>
                  </div>

                  <div style={{ paddingLeft: 10 }}>
                    <MetricGrid rows={[
                      { l:'Bill Value',         v:g2.total_bill_value,   c:'#1e293b' },
                      { l:'Payment to Parties', v:g2.non_supplier_cost,  c:'#1e293b' },
                      { l:'Other Cost',         v:g2.other_cost,         c:'#d97706' },
                      { l:'Site Transfer Net',  v:gtn2,                  c:gtn2>0?'#059669':gtn2<0?'#dc2626':'#94a3b8' },
                      { l:'Total Cost',         v:gtc2,                  c:'#1e293b' },
                      { l:'Gross Received',     v:g2.gross_received,     c:'#1e293b' },
                      { l:'Income from Source', v:g2.income_from_source, c:'#059669' },
                      { l:'Cheque Received',    v:g2.cheque_received,    c:'#0284c7' },
                      { l:'Retention Money',    v:g2.retention_money,    c:'#94a3b8' },
                    ]} />
                  </div>
                </div>
              </FloatCard>

              {/* Individual site cards */}
              <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 16 }}>
                {data.site_table.map((s, i) => {
                  const tn = s.transfer_net_effect || 0;
                  const tc = (s.non_supplier_cost||0)+(s.other_cost||0);
                  const inc = (s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
                  const exp = tc+(tn<0?Math.abs(tn):0);
                  const st  = inc - exp;
                  const pal = SITE_PALETTE[i % SITE_PALETTE.length];

                  return (
                    <FloatCard key={s.site_id} bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
                      <div style={{ padding: '18px' }}>
                        {/* Coloured left accent bar */}
                        <div style={{ position: 'absolute', left: 0, top: 16, bottom: 16, width: 4, borderRadius: '0 4px 4px 0', background: pal.accent }} />

                        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 14, paddingLeft: 10 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                            <div style={{
                              width: 36, height: 36, borderRadius: 10, flexShrink: 0,
                              background: pal.accent,
                              display: 'flex', alignItems: 'center', justifyContent: 'center',
                              fontSize: 13, fontWeight: 900, color: '#fff',
                              boxShadow: `0 4px 12px rgba(${pal.shadow},0.35)`,
                            }}>{s.sl_no || i+1}</div>
                            <div>
                              <p style={{ fontSize: 14, fontWeight: 900, color: '#0f172a' }}>{s.site_name}</p>
                              {s.is_office && (
                                <span style={{ fontSize: 9, padding: '2px 7px', borderRadius: 5, background: `rgba(${pal.shadow},0.12)`, color: pal.accent, fontWeight: 700 }}>Office</span>
                              )}
                            </div>
                          </div>

                          <div style={{ textAlign: 'right' }}>
                            <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 5 }}>Status</p>
                            <div style={{
                              display: 'inline-block', padding: '6px 12px', borderRadius: 9,
                              background: st>=0 ? '#f0fdf4' : '#fff1f2',
                              border: `1px solid ${st>=0 ? '#bbf7d0' : '#fecdd3'}`,
                              boxShadow: `0 2px 8px rgba(${st>=0?'5,150,105':'220,38,38'},0.10)`,
                              fontSize: 13, fontWeight: 900, color: st>=0 ? '#059669' : '#dc2626',
                            }}>{formatCurrency(st)}</div>
                          </div>
                        </div>

                        <div style={{ paddingLeft: 10 }}>
                          {(() => {
                            const totalExp = s.total_bill_value + tc + (tn < 0 ? Math.abs(tn) : 0);
                            const grossPct = s.cheque_received ? ((st * 100) / s.cheque_received).toFixed(1) : '0.0';
                            const purchPct = s.cheque_received ? ((s.total_bill_value * 100) / s.cheque_received).toFixed(1) : '0.0';
                            const grossPctNum = parseFloat(grossPct);
                            const purchPctNum = parseFloat(purchPct);
                            return (
                              <MetricGrid rows={[
                                { l:'Bill Value',      v:s.total_bill_value,   c:'#7c3aed' },
                                { l:'Pmts/Parties',    v:s.non_supplier_cost,  c:'#0891b2' },
                                { l:'Other Cost',      v:s.other_cost,         c:'#d97706' },
                                { l:'Transfer Net',    v:tn,                   c:tn>0?'#059669':tn<0?'#dc2626':'#94a3b8' },
                                { l:'Total Cost',      v:tc,                   c:'#e11d48' },
                                { l:'Gross Received',  v:s.gross_received,     c:'#059669' },
                                { l:'Income/Source',   v:s.income_from_source, c:'#16a34a' },
                                { l:'Cheque Recv',     v:s.cheque_received,    c:'#0284c7' },
                                { l:'Retention',       v:s.retention_money,    c:'#f59e0b' },
                                { l:'Total Expense',   v:totalExp,             c:'#dc2626' },
                                { l:'Gross Profit %',  v:grossPctNum, disp:`${grossPct}%`, c: grossPctNum >= 0 ? '#059669' : '#dc2626' },
                                { l:'Purchase %',      v:purchPctNum, disp:`${purchPct}%`, c: purchPctNum <= 100 ? '#7c3aed' : '#dc2626' },
                              ]} />
                            );
                          })()}
                        </div>
                      </div>
                    </FloatCard>
                  );
                })}
              </div>

              {/* Formula */}
              <FloatCard
                bg="linear-gradient(145deg,#f8fafc,#f1f5f9)"
                accent="#64748b"
                shadow="100,116,139"
                style={{ marginTop: 16 }}
              >
                <div style={{ padding: '16px' }}>
                  <p style={{ fontSize: 10, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', display: 'flex', alignItems: 'center', gap: 6, marginBottom: 12 }}>
                    <Shield style={{ width: 12, height: 12 }} />Status Formula
                  </p>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                    <div style={{ padding: 10, borderRadius: 10, background: '#f0fdf4', border: '1px solid #bbf7d0' }}>
                      <p style={{ fontSize: 9, fontWeight: 700, color: '#059669', marginBottom: 4 }}>Transfer Net GREEN</p>
                      <p style={{ fontFamily: 'monospace', fontSize: 9, color: '#16a34a', lineHeight: 1.6 }}>Status = (Cheque + IncomeSrc + TransNet) − TotalCost</p>
                    </div>
                    <div style={{ padding: 10, borderRadius: 10, background: '#fff1f2', border: '1px solid #fecdd3' }}>
                      <p style={{ fontSize: 9, fontWeight: 700, color: '#dc2626', marginBottom: 4 }}>Transfer Net RED</p>
                      <p style={{ fontFamily: 'monospace', fontSize: 9, color: '#dc2626', lineHeight: 1.6 }}>Status = (Cheque + IncomeSrc) − (TotalCost + |TransNet|)</p>
                    </div>
                  </div>
                </div>
              </FloatCard>
            </div>
          );
        })()}

        <p style={{ textAlign: 'center', fontSize: 9, color: '#cbd5e1', textTransform: 'uppercase', letterSpacing: '0.15em', paddingBottom: 8 }}>
          {companyName} · {new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Site Pe
        </p>
      </div>
    </div>
  );
};

export default CompanyReportPage;
