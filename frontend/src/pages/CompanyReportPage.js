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

const CompanyReportPage = () => {
  const navigate = useNavigate();
  const { company } = useAuth();
  const [data, setData]           = useState(null);
  const [loading, setLoading]     = useState(true);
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
    const pw=window.open('','_blank');
    const fmt=v=>'₹'+Math.abs(v).toLocaleString('en-IN',{maximumFractionDigits:0})+(v<0?' (-)':'');
    let h='<html><head><title>Company Report</title><style>body{font-family:Arial;padding:20px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ddd;padding:6px;font-size:11px}th{background:#1e293b;color:white}.r{text-align:right}.g{color:#059669}.red{color:#dc2626}h1{font-size:18px}h2{font-size:14px;margin-top:16px}</style></head><body>';
    h+=`<h1>Company Report</h1><p>${data.period?.from} → ${data.period?.to}</p><h2>Part A</h2><div style="display:flex;flex-wrap:wrap;gap:8px">`;
    data.kpis.forEach(k=>{const v=k.type==='currency'?'₹'+Math.abs(k.value).toLocaleString('en-IN')+(k.value<0?' (-)':''):k.type==='percent'?k.value+'%':k.value;h+=`<div style="border:1px solid #e2e8f0;padding:8px;border-radius:6px;min-width:130px"><div style="font-size:9px;color:#64748b">#${k.no} ${k.label}</div><div style="font-weight:bold">${v}</div></div>`;});
    h+='</div><h2>Part B</h2><table><tr><th>#</th><th>Site</th><th class="r">Bills</th><th class="r">Pmts</th><th class="r">OtherCost</th><th class="r">TransNet</th><th class="r">TotalCost</th><th class="r">GrossRecv</th><th class="r">IncomeSrc</th><th class="r">Cheque</th><th class="r">Retention</th><th class="r">Status</th></tr>';
    data.site_table.forEach(s=>{const tn=s.transfer_net_effect||0,tc=(s.non_supplier_cost||0)+(s.other_cost||0),inc=(s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0),exp=tc+(tn<0?Math.abs(tn):0),st=inc-exp;h+=`<tr><td>${s.sl_no}</td><td>${s.site_name}</td><td class="r">${fmt(s.total_bill_value)}</td><td class="r">${fmt(s.non_supplier_cost)}</td><td class="r">${fmt(s.other_cost)}</td><td class="r ${tn>=0?'g':'red'}">${fmt(tn)}</td><td class="r">${fmt(tc)}</td><td class="r">${fmt(s.gross_received)}</td><td class="r g">${fmt(s.income_from_source)}</td><td class="r">${fmt(s.cheque_received)}</td><td class="r">${fmt(s.retention_money||0)}</td><td class="r ${st>=0?'g':'red'}">${fmt(st)}</td></tr>`;});
    pw.document.write(h+'</table></body></html>');pw.document.close();pw.print();
    toast.success('PDF dialog opened');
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
          <p style={{ fontSize: 12, fontWeight: 800, color: d.c || textColor }}>{formatCurrency(d.v || 0)}</p>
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
              const pal = KPI_PALETTE[idx % KPI_PALETTE.length];
              const isNeg = k.type === 'currency' && k.value < 0;
              const valColor = isNeg ? '#dc2626' : pal.accent;
              const displayVal = k.type === 'currency'
                ? formatCurrency(k.value)
                : k.type === 'percent' ? `${k.value}%` : String(k.value);

              return (
                <FloatCard key={k.no} bg={pal.bg} accent={pal.accent} shadow={pal.shadow}>
                  <div style={{ padding: '14px' }}>
                    {/* Badge row */}
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 6, marginBottom: 10 }}>
                      <p style={{ fontSize: 10, fontWeight: 600, color: '#475569', lineHeight: 1.4, flex: 1 }}>{k.label}</p>
                      {/* Number badge — small filled pill */}
                      <span style={{
                        flexShrink: 0, minWidth: 20, height: 20, borderRadius: 6, padding: '0 5px',
                        background: pal.accent, color: '#fff', fontSize: 9, fontWeight: 900,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        boxShadow: `0 2px 6px rgba(${pal.shadow},0.35)`,
                      }}>{k.no}</span>
                    </div>
                    <p style={{ fontSize: 16, fontWeight: 900, color: valColor, letterSpacing: '-0.02em', lineHeight: 1 }}>
                      {displayVal}
                    </p>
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
                          <MetricGrid rows={[
                            { l:'Bill Value',      v:s.total_bill_value,   c:'#1e293b' },
                            { l:'Pmts/Parties',    v:s.non_supplier_cost,  c:'#1e293b' },
                            { l:'Other Cost',      v:s.other_cost,         c:'#d97706' },
                            { l:'Transfer Net',    v:tn,                   c:tn>0?'#059669':tn<0?'#dc2626':'#94a3b8' },
                            { l:'Total Cost',      v:tc,                   c:'#1e293b' },
                            { l:'Gross Received',  v:s.gross_received,     c:'#1e293b' },
                            { l:'Income/Source',   v:s.income_from_source, c:'#059669' },
                            { l:'Cheque Recv',     v:s.cheque_received,    c:'#0284c7' },
                            { l:'Retention',       v:s.retention_money,    c:'#94a3b8' },
                          ]} />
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
