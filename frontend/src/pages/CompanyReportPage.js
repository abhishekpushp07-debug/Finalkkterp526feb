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

// ─── Rainbow helpers ─────────────────────────────────────────────────────────
const STOPS = [
  'rgba(255,0,128,0.22)',
  'rgba(255,100,0,0.20)',
  'rgba(255,230,0,0.18)',
  'rgba(0,220,100,0.20)',
  'rgba(0,160,255,0.22)',
  'rgba(120,0,255,0.22)',
  'rgba(255,0,220,0.20)',
];

const rainbowGrad = (angle = 135) =>
  `linear-gradient(${angle}deg, ${STOPS.join(', ')}), rgba(255,255,255,0.08)`;

const rainbowBorderGrad = (angle = 135) =>
  `linear-gradient(${angle}deg, #ff0080, #ff6400, #ffe600, #00dc64, #00a0ff, #7800ff, #ff00dc, #ff0080)`;

// Reusable outward-diamond-corner card
const GlassCard = ({ children, idx = 0, className = '', style = {}, grand = false }) => {
  const angle = grand ? 90 : (idx * 45) % 360;
  const dSize = grand ? 14 : 12;
  const cornerStyle = {
    position: 'absolute',
    width: dSize,
    height: dSize,
    transform: 'rotate(45deg)',
    background: grand
      ? `linear-gradient(${angle}deg, #ff0080, #ff6400, #ffe600, #00dc64, #00a0ff, #7800ff, #ff00dc)`
      : rainbowBorderGrad(angle),
    zIndex: 20,
  };

  const cardBg = grand
    ? 'rgba(255,255,255,0.88)'
    : `linear-gradient(${angle}deg, ${STOPS.join(', ')}), rgba(255,255,255,0.10)`;

  return (
    <div
      className={`relative ${className}`}
      style={{ overflow: 'visible', position: 'relative', ...style }}
    >
      {/* ── Outward diamond tips at all 4 corners ── */}
      <div style={{ ...cornerStyle, top: -dSize / 2, left: -dSize / 2 }} />
      <div style={{ ...cornerStyle, top: -dSize / 2, right: -dSize / 2 }} />
      <div style={{ ...cornerStyle, bottom: -dSize / 2, left: -dSize / 2 }} />
      <div style={{ ...cornerStyle, bottom: -dSize / 2, right: -dSize / 2 }} />

      {/* ── Rainbow 1-px glowing border wrapper ── */}
      <div style={{
        position: 'absolute', inset: 0,
        background: rainbowBorderGrad(angle),
        borderRadius: 16,
        padding: 1.5,
        zIndex: 1,
      }}>
        <div style={{ background: 'transparent', borderRadius: 14.5, width: '100%', height: '100%' }} />
      </div>

      {/* ── Main glass body ── */}
      <div
        style={{
          position: 'relative',
          zIndex: 10,
          borderRadius: 14,
          background: cardBg,
          backdropFilter: 'blur(20px)',
          WebkitBackdropFilter: 'blur(20px)',
          borderTop: '1.5px solid rgba(255,255,255,0.65)',
          borderLeft: '1px solid rgba(255,255,255,0.30)',
          borderRight: '1px solid rgba(255,255,255,0.20)',
          borderBottom: `3px solid rgba(0,0,0,${grand ? 0.06 : 0.10})`,
          overflow: 'hidden',
        }}
      >
        {/* Top gloss streak */}
        <div style={{
          position: 'absolute', top: 0, left: 0, right: 0, height: 40,
          background: 'linear-gradient(180deg,rgba(255,255,255,0.18) 0%,transparent 100%)',
          pointerEvents: 'none', zIndex: 1,
        }} />
        {/* Rainbow shimmer streak (diagonal) */}
        <div style={{
          position: 'absolute', top: 0, right: 0, width: '50%', height: '50%',
          background: `radial-gradient(ellipse at top right, hsla(${angle},100%,80%,0.12) 0%, transparent 70%)`,
          pointerEvents: 'none', zIndex: 1,
        }} />
        <div style={{ position: 'relative', zIndex: 2 }}>
          {children}
        </div>
      </div>
    </div>
  );
};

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

  // ── Export CSV ──────────────────────────────────────────────────────────────
  const exportCSV = () => {
    if (!data) return;
    const headers = ['#','Site','Bill Value','Payment to Parties','Other Cost','Site Transfer Net','Total Cost','Gross Received','Income from Source','Cheque Received','Retention Money','Status'];
    const rows = data.site_table.map(s => {
      const tn=s.transfer_net_effect||0; const tc=(s.non_supplier_cost||0)+(s.other_cost||0);
      const inc=(s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
      const exp=tc+(tn<0?Math.abs(tn):0);
      return [s.sl_no,s.site_name,s.total_bill_value,s.non_supplier_cost,s.other_cost,tn,tc,s.gross_received,s.income_from_source,s.cheque_received,s.retention_money||0,inc-exp];
    });
    const kpiRows = data.kpis.map(k => [`#${k.no}`,k.label,k.value]);
    let csv = 'Company Report - 40 Point Analysis\n\nPart A: KPIs\nNo,Label,Value\n';
    csv += kpiRows.map(r => r.join(',')).join('\n');
    csv += '\n\nPart B: Site Summary\n' + headers.join(',') + '\n';
    csv += rows.map(r => r.join(',')).join('\n');
    const gt = data.grand_totals || {};
    const gtn2=gt.transfer_net_effect||0; const gtc2=(gt.non_supplier_cost||0)+(gt.other_cost||0);
    const gInc2=(gt.cheque_received||0)+(gt.income_from_source||0)+(gtn2>0?gtn2:0);
    const gExp2=gtc2+(gtn2<0?Math.abs(gtn2):0);
    csv += `\n,GRAND TOTAL,${gt.total_bill_value||0},${gt.non_supplier_cost||0},${gt.other_cost||0},${gtn2},${gtc2},${gt.gross_received||0},${gt.income_from_source||0},${gt.cheque_received||0},${gt.retention_money||0},${gInc2-gExp2}`;
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url;
    a.download = `Company_Report_${new Date().toISOString().slice(0,10)}.csv`;
    a.click(); URL.revokeObjectURL(url);
    toast.success('Excel/CSV exported');
  };

  // ── Export PDF ──────────────────────────────────────────────────────────────
  const exportPDF = () => {
    if (!data) return;
    const printWindow = window.open('', '_blank');
    let html = '<html><head><title>Company Report</title><style>body{font-family:Arial,sans-serif;padding:20px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ddd;padding:6px 8px;font-size:11px}th{background:#1e293b;color:white;text-align:left}.right{text-align:right}.green{color:#059669}.red{color:#dc2626}h1{font-size:18px}h2{font-size:14px;margin-top:20px}.kpi{display:inline-block;border:1px solid #e2e8f0;border-radius:8px;padding:8px 12px;margin:4px;min-width:150px}.kpi-label{font-size:9px;color:#64748b}.kpi-value{font-size:13px;font-weight:bold}</style></head><body>';
    html += `<h1>Company Report — 40-Point Analysis + Site Summary</h1><p style="color:#94a3b8;font-size:11px">Period: ${data.period?.from} → ${data.period?.to}</p>`;
    html += '<h2>Part A: 40-Point KPIs</h2><div>';
    data.kpis.forEach(k => {
      const val = k.type==='currency' ? '₹'+Math.abs(k.value).toLocaleString('en-IN')+(k.value<0?' (-)':'') : k.type==='percent' ? k.value+'%' : k.value;
      html += `<div class="kpi"><div class="kpi-label">#${k.no} ${k.label}</div><div class="kpi-value">${val}</div></div>`;
    });
    html += '</div><h2>Part B: Site Summary</h2><table><tr><th>#</th><th>Site</th><th class="right">Bills</th><th class="right">Payments</th><th class="right">Other Cost</th><th class="right">Transfer Net</th><th class="right">Total Cost</th><th class="right">Gross Recv</th><th class="right">Income Src</th><th class="right">Cheque</th><th class="right">Retention</th><th class="right">Status</th></tr>';
    data.site_table.forEach(s => {
      const tn=s.transfer_net_effect||0; const tc=(s.non_supplier_cost||0)+(s.other_cost||0);
      const inc=(s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
      const exp=tc+(tn<0?Math.abs(tn):0); const st=inc-exp;
      const fmt = v => '₹'+Math.abs(v).toLocaleString('en-IN',{maximumFractionDigits:0})+(v<0?' (-)':'');
      html += `<tr><td>${s.sl_no}</td><td>${s.site_name}</td><td class="right">${fmt(s.total_bill_value)}</td><td class="right">${fmt(s.non_supplier_cost)}</td><td class="right">${fmt(s.other_cost)}</td><td class="right ${tn>=0?'green':'red'}">${fmt(tn)}</td><td class="right"><b>${fmt(tc)}</b></td><td class="right">${fmt(s.gross_received)}</td><td class="right green">${fmt(s.income_from_source)}</td><td class="right">${fmt(s.cheque_received)}</td><td class="right">${fmt(s.retention_money||0)}</td><td class="right ${st>=0?'green':'red'}"><b>${fmt(st)}</b></td></tr>`;
    });
    const g = data.grand_totals || {};
    const gtn=g.transfer_net_effect||0; const gtc=(g.non_supplier_cost||0)+(g.other_cost||0);
    const gInc=(g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0);
    const gExp=gtc+(gtn<0?Math.abs(gtn):0); const gSt=gInc-gExp;
    const fmt2 = v => '₹'+Math.abs(v).toLocaleString('en-IN',{maximumFractionDigits:0})+(v<0?' (-)':'');
    html += `<tr style="background:#1e293b;color:white;font-weight:bold"><td colspan="2">GRAND TOTAL</td><td class="right">${fmt2(g.total_bill_value||0)}</td><td class="right">${fmt2(g.non_supplier_cost||0)}</td><td class="right">${fmt2(g.other_cost||0)}</td><td class="right">${fmt2(gtn)}</td><td class="right">${fmt2(gtc)}</td><td class="right">${fmt2(g.gross_received||0)}</td><td class="right">${fmt2(g.income_from_source||0)}</td><td class="right">${fmt2(g.cheque_received||0)}</td><td class="right">${fmt2(g.retention_money||0)}</td><td class="right">${fmt2(gSt)}</td></tr>`;
    html += '</table></body></html>';
    printWindow.document.write(html);
    printWindow.document.close();
    printWindow.print();
    toast.success('PDF print dialog opened');
  };

  if (loading) return (
    <div className="flex justify-center py-20">
      <Loader2 className="w-8 h-8 animate-spin text-teal-500" />
    </div>
  );
  if (!data) return (
    <div className="text-center py-20 text-slate-400">Failed to load report</div>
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

  return (
    /* Transparent wrapper — glass cards float on the app's white background */
    <div className="space-y-8 py-2" data-testid="company-report-page" style={{ background: 'transparent' }}>

      {/* ══════════════════════════════════════════════════════════
          HEADER — Large rainbow glass card
      ══════════════════════════════════════════════════════════ */}
      <GlassCard idx={0} grand>
        <div className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-3">
              <button onClick={() => navigate('/dashboard')}
                className="p-2 rounded-xl text-slate-600 hover:text-slate-900 transition"
                style={{ background: 'rgba(255,255,255,0.5)', border: '1px solid rgba(255,255,255,0.8)' }}>
                <ArrowLeft className="w-4 h-4" />
              </button>

              {/* Rainbow-border icon badge */}
              <div style={{ padding: 2, borderRadius: 14, background: rainbowBorderGrad(135) }}>
                <div className="w-10 h-10 rounded-xl flex items-center justify-center"
                  style={{ background: 'rgba(255,255,255,0.9)' }}>
                  <BarChart3 className="w-5 h-5 text-slate-800" />
                </div>
              </div>

              <div>
                <div className="flex items-center gap-1.5 mb-0.5">
                  <Building2 className="w-3 h-3 text-slate-500" />
                  <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest">{companyName}</span>
                </div>
                <h1 className="text-lg font-black text-slate-900 tracking-tight leading-none">Company Report</h1>
                <p className="text-slate-400 text-[10px] mt-0.5">40-Point Analysis + Site Summary</p>
              </div>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <div className="text-right mr-1">
                <div className="flex items-center gap-1 text-slate-400 text-[9px] uppercase tracking-wider mb-0.5">
                  <Calendar className="w-2.5 h-2.5" />Period
                </div>
                <p className="text-slate-700 text-[11px] font-bold">{data.period?.from} → {data.period?.to}</p>
              </div>
              {/* Glass pill buttons */}
              {[{ label:'Excel', icon:<FileSpreadsheet className="w-3.5 h-3.5" />, fn: exportCSV },
                { label:'PDF',   icon:<FileText className="w-3.5 h-3.5" />,         fn: exportPDF }].map(btn => (
                <button key={btn.label} onClick={btn.fn}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-[11px] font-bold text-slate-700 rounded-full transition"
                  style={{ background: 'rgba(255,255,255,0.6)', border: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '2px solid rgba(0,0,0,0.08)' }}
                  onMouseEnter={e => e.currentTarget.style.background='rgba(255,255,255,0.85)'}
                  onMouseLeave={e => e.currentTarget.style.background='rgba(255,255,255,0.6)'}
                >
                  {btn.icon}{btn.label}
                </button>
              ))}
            </div>
          </div>

          {/* Summary row — 4 mini stats */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3" style={{ borderTop: '1px solid rgba(0,0,0,0.05)', paddingTop: 14 }}>
            {[
              { label: 'Total Revenue', value: formatCurrency(g.gross_received||0), color: '#059669' },
              { label: 'Total Cost',    value: formatCurrency(gtc),                  color: '#dc2626' },
              { label: 'Net Status',   value: formatCurrency(gStatus),              color: gStatus>=0 ? '#059669' : '#dc2626' },
              { label: 'Active Sites', value: String(totalSites),                   color: '#0891b2' },
            ].map((item, i) => (
              <div key={i}>
                <p className="text-[9px] uppercase tracking-widest text-slate-400 mb-1">{item.label}</p>
                <p className="text-base font-black" style={{ color: item.color }}>{item.value}</p>
              </div>
            ))}
          </div>
        </div>
      </GlassCard>

      {/* ══════════════════════════════════════════════════════════
          PART A — 40 Rainbow Glass KPI Cards
      ══════════════════════════════════════════════════════════ */}
      <div>
        <div className="flex items-center gap-2 mb-5 px-1">
          {/* Rainbow label badge */}
          <div style={{ padding: '1px 2px', borderRadius: 8, background: rainbowBorderGrad(135) }}>
            <div className="px-2.5 py-1 rounded-md" style={{ background: 'rgba(255,255,255,0.92)' }}>
              <p className="text-[10px] font-black text-slate-700 uppercase tracking-widest">Part A · 40-Point Analysis</p>
            </div>
          </div>
        </div>

        {/* Cards grid — extra margin so outward corners don't clip */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-x-6 gap-y-8 px-2">
          {displayed.map((k, idx) => {
            const isNeg = k.type === 'currency' && k.value < 0;
            const displayVal = k.type === 'currency'
              ? formatCurrency(k.value)
              : k.type === 'percent' ? `${k.value}%` : String(k.value);

            // Value colours cycle through rainbow accents
            const VAL_COLORS = ['#e11d48','#ea580c','#ca8a04','#16a34a','#0284c7','#7c3aed','#db2777','#0891b2'];
            const valColor = isNeg ? '#dc2626' : VAL_COLORS[idx % VAL_COLORS.length];

            return (
              <GlassCard key={k.no} idx={idx}
                style={{ transition: 'transform 0.25s' }}
              >
                <div className="p-3.5">
                  <div className="flex items-start justify-between gap-1 mb-2.5">
                    <p className="text-[10px] text-slate-600 font-semibold leading-tight flex-1">{k.label}</p>
                    {/* Diamond number badge */}
                    <div className="flex-shrink-0 w-5 h-5 flex items-center justify-center text-[9px] font-black text-white"
                      style={{
                        clipPath: 'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                        background: rainbowBorderGrad((idx * 45) % 360),
                        minWidth: 20, minHeight: 20,
                      }}>{k.no}</div>
                  </div>
                  <p className="text-base font-black leading-none" style={{ color: valColor }}>
                    {displayVal}
                  </p>
                </div>
              </GlassCard>
            );
          })}
        </div>

        {kpis.length > 8 && (
          <div className="mt-6 px-2">
            <GlassCard idx={4} style={{ cursor: 'pointer' }}>
              <button
                onClick={() => setShowAllKpis(!showAllKpis)}
                className="w-full py-2.5 text-[11px] font-black text-slate-700 uppercase tracking-widest"
              >
                {showAllKpis ? '▲ Show Less' : `▼ View All ${kpis.length} KPIs`}
              </button>
            </GlassCard>
          </div>
        )}
      </div>

      {/* ══════════════════════════════════════════════════════════
          PART B — Grand Total + Site Cards
      ══════════════════════════════════════════════════════════ */}
      {data.site_table?.length > 0 && (() => {
        const g2   = data.grand_totals || {};
        const gtn2 = g2.transfer_net_effect || 0;
        const gtc2 = (g2.non_supplier_cost||0)+(g2.other_cost||0);
        const gInc2= (g2.cheque_received||0)+(g2.income_from_source||0)+(gtn2>0?gtn2:0);
        const gExp2= gtc2+(gtn2<0?Math.abs(gtn2):0);
        const gSt2 = gInc2 - gExp2;

        const MetricRow = ({ items, dark = false }) => (
          <div className="grid grid-cols-3 gap-x-4 gap-y-3">
            {items.map((d, j) => (
              <div key={j} className={j < 6 ? 'pb-3' : ''}
                style={j < 6 ? { borderBottom: `1px solid ${dark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.05)'}` } : {}}>
                <p className={`text-[9px] uppercase tracking-wider font-semibold mb-1 ${dark ? 'text-white/50' : 'text-slate-400'}`}>{d.l}</p>
                <p className="text-sm font-black" style={{ color: d.c }}>{formatCurrency(d.v||0)}</p>
              </div>
            ))}
          </div>
        );

        return (
          <div>
            <div className="flex items-center gap-2 mb-5 px-1">
              <div style={{ padding: '1px 2px', borderRadius: 8, background: rainbowBorderGrad(225) }}>
                <div className="px-2.5 py-1 rounded-md" style={{ background: 'rgba(255,255,255,0.92)' }}>
                  <p className="text-[10px] font-black text-slate-700 uppercase tracking-widest">Part B · Site Summary</p>
                </div>
              </div>
              <span className="text-[9px] text-slate-400 font-bold">{totalSites} sites</span>
            </div>

            {/* ── Grand Total — Premium White Glass ── */}
            <div className="px-2">
              <GlassCard idx={10} grand>
                <div className="p-5">
                  {/* Rainbow strip at top */}
                  <div className="absolute top-0 left-0 right-0 h-1 rounded-t-xl"
                    style={{ background: rainbowBorderGrad(90), zIndex: 3 }} />

                  <div className="flex items-start justify-between mb-5 mt-1">
                    <div className="flex items-center gap-3">
                      <div style={{ padding: 2, borderRadius: 12, background: rainbowBorderGrad(135) }}>
                        <div className="w-10 h-10 rounded-xl flex items-center justify-center"
                          style={{ background: 'rgba(255,255,255,0.95)' }}>
                          <BarChart3 className="w-5 h-5 text-slate-800" />
                        </div>
                      </div>
                      <div>
                        <p className="text-base font-black text-slate-900">{companyName}</p>
                        <p className="text-[9px] text-slate-400 uppercase tracking-widest">Grand Total · {totalSites} sites · {data.period?.from}–{data.period?.to}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-1.5">Net Status</p>
                      <div style={{
                        padding: '1px',
                        borderRadius: 10,
                        background: gSt2>=0
                          ? 'linear-gradient(135deg,#34d399,#059669)'
                          : 'linear-gradient(135deg,#f87171,#dc2626)',
                        display:'inline-block',
                      }}>
                        <div className={`px-3 py-1.5 rounded-[9px] text-sm font-black ${gSt2>=0?'text-emerald-700':'text-red-700'}`}
                          style={{ background: gSt2>=0 ? '#f0fdf4' : '#fff1f2' }}>
                          {formatCurrency(gSt2)}
                        </div>
                      </div>
                    </div>
                  </div>

                  <MetricRow items={[
                    {l:'Bill Value',         v:g2.total_bill_value,   c:'#0f172a'},
                    {l:'Payment to Parties', v:g2.non_supplier_cost,  c:'#0f172a'},
                    {l:'Other Cost',         v:g2.other_cost,         c:'#d97706'},
                    {l:'Site Transfer Net',  v:gtn2,                  c:gtn2>0?'#059669':gtn2<0?'#dc2626':'#94a3b8'},
                    {l:'Total Cost',         v:gtc2,                  c:'#1e293b'},
                    {l:'Gross Received',     v:g2.gross_received,     c:'#1e293b'},
                    {l:'Income from Source', v:g2.income_from_source, c:'#059669'},
                    {l:'Cheque Received',    v:g2.cheque_received,    c:'#0891b2'},
                    {l:'Retention Money',    v:g2.retention_money,    c:'#64748b'},
                  ]} />
                </div>
              </GlassCard>
            </div>

            {/* ── Individual Site Cards — Rainbow Glass ── */}
            <div className="space-y-6 mt-6 px-2">
              {data.site_table.map((s, i) => {
                const tn = s.transfer_net_effect || 0;
                const tc = (s.non_supplier_cost||0)+(s.other_cost||0);
                const inc = (s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
                const exp = tc+(tn<0?Math.abs(tn):0);
                const st  = inc - exp;

                return (
                  <GlassCard key={s.site_id} idx={i + 12}>
                    <div className="p-5">
                      <div className="flex items-start justify-between mb-4">
                        <div className="flex items-center gap-2.5">
                          {/* Outward diamond site number */}
                          <div className="w-9 h-9 flex items-center justify-center text-xs font-black text-white flex-shrink-0"
                            style={{
                              clipPath: 'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                              background: rainbowBorderGrad(((i + 12) * 45) % 360),
                              minWidth: 36, minHeight: 36,
                            }}>{s.sl_no || i+1}</div>
                          <div>
                            <p className="text-sm font-black text-slate-900">{s.site_name}</p>
                            {s.is_office && (
                              <span className="text-[9px] px-2 py-0.5 rounded font-bold text-slate-600"
                                style={{ background: 'rgba(0,0,0,0.07)' }}>Office</span>
                            )}
                          </div>
                        </div>
                        <div className="text-right">
                          <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-1">Status</p>
                          <div style={{
                            padding: '1px',
                            borderRadius: 8,
                            background: st>=0
                              ? 'linear-gradient(135deg,#34d399,#059669)'
                              : 'linear-gradient(135deg,#f87171,#dc2626)',
                            display: 'inline-block',
                          }}>
                            <div className={`px-2.5 py-1 rounded-[7px] text-xs font-black ${st>=0?'text-emerald-700':'text-red-700'}`}
                              style={{ background: st>=0 ? '#f0fdf4' : '#fff1f2' }}>
                              {formatCurrency(st)}
                            </div>
                          </div>
                        </div>
                      </div>

                      <MetricRow items={[
                        {l:'Bill Value',        v:s.total_bill_value,   c:'#1e293b'},
                        {l:'Pmts/Parties',      v:s.non_supplier_cost,  c:'#1e293b'},
                        {l:'Other Cost',        v:s.other_cost,         c:'#d97706'},
                        {l:'Transfer Net',      v:tn,                   c:tn>0?'#059669':tn<0?'#dc2626':'#94a3b8'},
                        {l:'Total Cost',        v:tc,                   c:'#1e293b'},
                        {l:'Gross Received',    v:s.gross_received,     c:'#1e293b'},
                        {l:'Income/Source',     v:s.income_from_source, c:'#059669'},
                        {l:'Cheque Recv',       v:s.cheque_received,    c:'#0891b2'},
                        {l:'Retention',         v:s.retention_money,    c:'#64748b'},
                      ]} />
                    </div>
                  </GlassCard>
                );
              })}
            </div>

            {/* Formula */}
            <div className="mt-6 px-2">
              <GlassCard idx={99}>
                <div className="p-4">
                  <p className="text-[10px] font-black text-slate-600 uppercase tracking-widest flex items-center gap-1.5 mb-3">
                    <Shield className="w-3 h-3 text-slate-500" />Status Formula
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <div className="p-2.5 rounded-xl" style={{ background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)' }}>
                      <p className="text-[9px] font-bold text-emerald-700 mb-1">Transfer Net GREEN</p>
                      <p className="font-mono text-[9px] text-emerald-600">Status = (Cheque+IncomeSrc+TransNet) − TotalCost</p>
                    </div>
                    <div className="p-2.5 rounded-xl" style={{ background: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.2)' }}>
                      <p className="text-[9px] font-bold text-red-700 mb-1">Transfer Net RED</p>
                      <p className="font-mono text-[9px] text-red-600">Status = (Cheque+IncomeSrc) − (TotalCost+|TransNet|)</p>
                    </div>
                  </div>
                </div>
              </GlassCard>
            </div>
          </div>
        );
      })()}

      {/* Footer */}
      <p className="text-center text-[9px] text-slate-400 uppercase tracking-widest pb-2">
        {companyName} · Generated {new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Powered by Site Pe
      </p>
    </div>
  );
};

export default CompanyReportPage;
