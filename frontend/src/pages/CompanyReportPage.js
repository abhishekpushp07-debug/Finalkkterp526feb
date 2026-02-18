import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { ArrowLeft, BarChart3, Loader2, FileSpreadsheet, FileText, Building2, Calendar, Shield, TrendingUp, TrendingDown, Layers } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CompanyReportPage = () => {
  const navigate = useNavigate();
  const { user, company } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showAllKpis, setShowAllKpis] = useState(false);
  const companyName = company?.name || 'Company';

  useEffect(() => {
    api.get('/api/simple-reports/company/detailed-analysis').then(r => setData(r.data)).catch(() => {}).finally(() => setLoading(false));
  }, []);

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
    // Grand Total row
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

  const exportPDF = () => {
    if (!data) return;
    // Use browser print as PDF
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
    // Grand Total row
    const g = data.grand_totals || {};
    const gtn=g.transfer_net_effect||0; const gtc=(g.non_supplier_cost||0)+(g.other_cost||0);
    const gInc=(g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0);
    const gExp=gtc+(gtn<0?Math.abs(gtn):0); const gSt=gInc-gExp;
    const fmt = v => '₹'+Math.abs(v).toLocaleString('en-IN',{maximumFractionDigits:0})+(v<0?' (-)':'');
    html += `<tr style="background:#1e293b;color:white;font-weight:bold"><td colspan="2">GRAND TOTAL</td><td class="right">${fmt(g.total_bill_value||0)}</td><td class="right">${fmt(g.non_supplier_cost||0)}</td><td class="right">${fmt(g.other_cost||0)}</td><td class="right ${gtn>=0?'':'red'}" style="color:${gtn>=0?'#6ee7b7':'#fca5a5'}">${fmt(gtn)}</td><td class="right">${fmt(gtc)}</td><td class="right">${fmt(g.gross_received||0)}</td><td class="right">${fmt(g.income_from_source||0)}</td><td class="right">${fmt(g.cheque_received||0)}</td><td class="right">${fmt(g.retention_money||0)}</td><td class="right" style="color:${gSt>=0?'#6ee7b7':'#fca5a5'}"><b>${fmt(gSt)}</b></td></tr>`;
    html += '</table><p style="font-size:9px;color:#94a3b8;margin-top:10px">Status: If Transfer Net GREEN → Income=(Cheque+IncomeSrc+TransNet)−TotalCost | If RED → Income=(Cheque+IncomeSrc)−(TotalCost+|TransNet|) | TotalCost=Payments+OtherCost</p></body></html>';
    printWindow.document.write(html);
    printWindow.document.close();
    printWindow.print();
    toast.success('PDF print dialog opened');
  };

  // ─── Design Constants ────────────────────────────────────────────────
  const PAGE_BG    = 'linear-gradient(160deg, #0f766e 0%, #115e59 30%, #134e4a 60%, #0f172a 100%)';
  const DCLIP      = 'polygon(18px 0%, calc(100% - 18px) 0%, 100% 18px, 100% calc(100% - 18px), calc(100% - 18px) 100%, 18px 100%, 0% calc(100% - 18px), 0% 18px)';
  const DCLIP_SM   = 'polygon(14px 0%, calc(100% - 14px) 0%, 100% 14px, 100% calc(100% - 14px), calc(100% - 14px) 100%, 14px 100%, 0% calc(100% - 14px), 0% 14px)';

  // Instagram-grade vibrant gradients for site cards
  const IG_GRADS = [
    'linear-gradient(135deg,#f093fb 0%,#f5576c 100%)',
    'linear-gradient(135deg,#4facfe 0%,#00f2fe 100%)',
    'linear-gradient(135deg,#43e97b 0%,#38f9d7 100%)',
    'linear-gradient(135deg,#fa709a 0%,#fee140 100%)',
    'linear-gradient(135deg,#a18cd1 0%,#fbc2eb 100%)',
    'linear-gradient(135deg,#fda085 0%,#f6d365 100%)',
    'linear-gradient(135deg,#30cfd0 0%,#330867 100%)',
    'linear-gradient(135deg,#fd746c 0%,#ff9068 100%)',
  ];

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center" style={{background: PAGE_BG}}>
      <Loader2 className="w-10 h-10 animate-spin text-teal-300" />
    </div>
  );
  if (!data) return (
    <div className="min-h-screen flex items-center justify-center" style={{background: PAGE_BG}}>
      <p className="text-white/60 text-sm">Failed to load report</p>
    </div>
  );

  const kpis = data.kpis || [];
  const displayed = showAllKpis ? kpis : kpis.slice(0, 8);
  const totalSites = data.site_table?.length || 0;
  const g = data.grand_totals || {};
  const gtn = g.transfer_net_effect || 0;
  const gtc = (g.non_supplier_cost||0)+(g.other_cost||0);
  const gInc = (g.cheque_received||0)+(g.income_from_source||0)+(gtn>0?gtn:0);
  const gExp = gtc+(gtn<0?Math.abs(gtn):0);
  const gStatus = gInc - gExp;

  // Golden-angle hue: every card gets a unique hue (137.508° apart = most distinct spread)
  const getJewelColors = (idx) => {
    const hue = Math.round((idx * 137.508) % 360);
    const hue2 = Math.round((hue + 35) % 360);
    return {
      bg: `linear-gradient(145deg, hsl(${hue},80%,18%) 0%, hsl(${hue2},70%,11%) 100%)`,
      gloss: `linear-gradient(175deg, hsla(${hue},100%,90%,0.13) 0%, transparent 55%)`,
      glow: `drop-shadow(0 16px 24px hsla(${hue},80%,35%,0.55)) drop-shadow(0 4px 8px rgba(0,0,0,0.5))`,
      accent: `hsl(${hue},90%,70%)`,
      badge: `linear-gradient(135deg, hsl(${hue},90%,60%), hsl(${hue2},85%,45%))`,
      border: `linear-gradient(135deg, hsla(${hue},90%,70%,0.6), hsla(${hue2},80%,50%,0.2))`,
    };
  };

  const DIAMOND_CLIP = 'polygon(18px 0%, calc(100% - 18px) 0%, 100% 18px, 100% calc(100% - 18px), calc(100% - 18px) 100%, 18px 100%, 0% calc(100% - 18px), 0% 18px)';
  const SITE_DIAMOND_CLIP = 'polygon(16px 0%, calc(100% - 16px) 0%, 100% 16px, 100% calc(100% - 16px), calc(100% - 16px) 100%, 16px 100%, 0% calc(100% - 16px), 0% 16px)';

  return (
    <div className="space-y-6" data-testid="company-report-page">
      {/* ══════════════════════════════════════════════
          HEADER BANNER — Deep Space Command Center
      ══════════════════════════════════════════════ */}
      <div className="relative rounded-2xl overflow-hidden" style={{background:'linear-gradient(135deg, #020617 0%, #0f172a 40%, #042f2e 80%, #020617 100%)'}}>
        {/* Animated orbs */}
        <div className="absolute top-0 right-0 w-80 h-80 rounded-full pointer-events-none" style={{background:'radial-gradient(circle, rgba(20,184,166,0.15) 0%, transparent 65%)', transform:'translate(25%,-40%)'}} />
        <div className="absolute bottom-0 left-0 w-64 h-64 rounded-full pointer-events-none" style={{background:'radial-gradient(circle, rgba(99,102,241,0.12) 0%, transparent 65%)', transform:'translate(-20%,30%)'}} />
        <div className="absolute top-1/2 left-1/2 w-full h-px pointer-events-none" style={{background:'linear-gradient(90deg, transparent, rgba(20,184,166,0.15), transparent)', transform:'translateY(-50%)'}} />

        <div className="relative p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button onClick={() => navigate('/dashboard')} className="p-2 rounded-xl hover:bg-white/10 transition text-slate-300"><ArrowLeft className="w-5 h-5" /></button>
              {/* Icon with jewel glow */}
              <div className="relative">
                <div className="w-12 h-12 flex items-center justify-center" style={{clipPath:DIAMOND_CLIP, background:'linear-gradient(135deg, #2dd4bf, #0891b2)', filter:'drop-shadow(0 0 12px rgba(45,212,191,0.6))'}}>
                  <BarChart3 className="w-6 h-6 text-white" />
                </div>
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <Building2 className="w-3.5 h-3.5 text-teal-400" />
                  <span className="text-teal-400 text-xs font-semibold tracking-widest uppercase">{companyName}</span>
                </div>
                <h1 className="text-xl font-black text-white tracking-tight">Company Report</h1>
                <p className="text-slate-500 text-xs">40-Point Analysis + Site Summary</p>
              </div>
            </div>

            <div className="flex items-center gap-3 flex-wrap">
              <div className="text-right">
                <div className="flex items-center gap-1.5 text-slate-500 text-[10px] uppercase tracking-wider"><Calendar className="w-3 h-3" />Period</div>
                <p className="text-xs font-bold text-slate-200 mt-0.5">{data.period?.from} → {data.period?.to}</p>
              </div>
              <button onClick={exportCSV} className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-xl border border-teal-500/30 text-teal-300 hover:bg-teal-500/10 transition">
                <FileSpreadsheet className="w-3.5 h-3.5" />Excel
              </button>
              <button onClick={exportPDF} className="flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-xl border border-violet-500/30 text-violet-300 hover:bg-violet-500/10 transition">
                <FileText className="w-3.5 h-3.5" />PDF
              </button>
            </div>
          </div>

          {/* ── Summary Jewel Row ── */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-5 pt-4 border-t border-white/[0.06]">
            {[
              {label:'Total Revenue', value: formatCurrency(g.gross_received||0), color:'text-emerald-400', glow:'rgba(52,211,153,0.3)'},
              {label:'Total Cost',    value: formatCurrency(gtc),                  color:'text-rose-400',    glow:'rgba(251,113,133,0.3)'},
              {label:'Net Status',   value: formatCurrency(gStatus),               color: gStatus>=0?'text-emerald-400':'text-red-400', glow: gStatus>=0?'rgba(52,211,153,0.3)':'rgba(239,68,68,0.3)'},
              {label:'Active Sites', value: String(totalSites),                    color:'text-cyan-400',    glow:'rgba(34,211,238,0.3)'},
            ].map((item, i) => (
              <div key={i} className="relative p-3 rounded-xl" style={{background:'rgba(255,255,255,0.03)', border:'1px solid rgba(255,255,255,0.06)'}}>
                <p className="text-[9px] uppercase tracking-widest text-slate-500 mb-1">{item.label}</p>
                <p className={`text-base font-black ${item.color}`} style={{textShadow:`0 0 20px ${item.glow}`}}>{item.value}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ══════════════════════════════════════════════
          PART A: 40-POINT JEWEL KPI GRID
      ══════════════════════════════════════════════ */}
      <div>
        <div className="flex items-center gap-2 mb-4">
          <div className="w-5 h-5 flex items-center justify-center" style={{clipPath:'polygon(50% 0%,100% 50%,50% 100%,0% 50%)', background:'linear-gradient(135deg,#14b8a6,#0891b2)'}}>
            <Gem className="w-2.5 h-2.5 text-white" />
          </div>
          <h2 className="text-xs font-black text-slate-400 uppercase tracking-widest">Part A: 40-Point Company Analysis</h2>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5 p-1">
          {displayed.map((k, idx) => {
            const jewel = getJewelColors(idx);
            const isNeg = k.type === 'currency' && k.value < 0;
            const displayVal = k.type === 'currency'
              ? formatCurrency(k.value)
              : k.type === 'percent'
              ? `${k.value}%`
              : String(k.value);

            return (
              <div key={k.no} className="relative group" style={{filter: jewel.glow}}>
                {/* Outer border layer — simulated glowing border */}
                <div className="absolute inset-0 rounded-sm" style={{
                  clipPath: DIAMOND_CLIP,
                  background: jewel.border,
                  transform: 'scale(1.015)',
                  zIndex: 0,
                }} />

                {/* Main card body */}
                <div className="relative overflow-hidden" style={{
                  clipPath: DIAMOND_CLIP,
                  background: jewel.bg,
                  zIndex: 1,
                  transform: 'translateY(0px)',
                  transition: 'transform 0.25s ease',
                }}
                  onMouseEnter={e => e.currentTarget.style.transform = 'translateY(-3px)'}
                  onMouseLeave={e => e.currentTarget.style.transform = 'translateY(0px)'}
                >
                  {/* Gloss highlight layer */}
                  <div className="absolute inset-0 pointer-events-none" style={{background: jewel.gloss}} />

                  {/* Scanline texture */}
                  <div className="absolute inset-0 pointer-events-none opacity-[0.03]" style={{backgroundImage:'repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(255,255,255,0.5) 2px, rgba(255,255,255,0.5) 3px)'}} />

                  <div className="relative p-4">
                    {/* Top row: Number badge + label */}
                    <div className="flex items-start justify-between mb-3">
                      <p className="text-[10px] text-white/50 uppercase tracking-widest leading-tight pr-2 flex-1">{k.label}</p>
                      {/* Diamond number badge */}
                      <div className="flex-shrink-0 flex items-center justify-center text-[9px] font-black text-white w-6 h-6" style={{
                        clipPath: 'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                        background: jewel.badge,
                        minWidth: '24px',
                        minHeight: '24px',
                      }}>
                        {k.no}
                      </div>
                    </div>

                    {/* Value */}
                    <p className={`text-lg font-black leading-none ${isNeg ? 'text-red-400' : ''}`} style={{
                      color: isNeg ? '#f87171' : jewel.accent,
                      textShadow: `0 0 18px ${isNeg ? 'rgba(239,68,68,0.5)' : jewel.accent.replace('hsl','hsla').replace(')',',.4)')}`
                    }}>
                      {displayVal}
                    </p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {kpis.length > 8 && (
          <button onClick={() => setShowAllKpis(!showAllKpis)}
            className="mt-4 w-full py-2.5 text-xs font-bold text-teal-400 uppercase tracking-widest border border-teal-500/20 rounded-xl hover:bg-teal-500/10 transition"
            style={{background:'rgba(20,184,166,0.04)'}}>
            {showAllKpis ? `▲ Show Less (8 of ${kpis.length})` : `▼ View All ${kpis.length} KPIs`}
          </button>
        )}
      </div>

      {/* ══════════════════════════════════════════════
          PART B: SITE SUMMARY CARDS
      ══════════════════════════════════════════════ */}
      {data.site_table?.length > 0 && (() => {
        const g2 = data.grand_totals || {};
        const gtn2 = g2.transfer_net_effect || 0;
        const gtc2 = (g2.non_supplier_cost||0) + (g2.other_cost||0);
        const gInc2 = (g2.cheque_received||0) + (g2.income_from_source||0) + (gtn2>0?gtn2:0);
        const gExp2 = gtc2 + (gtn2<0?Math.abs(gtn2):0);
        const gSt2 = gInc2 - gExp2;

        const SITE_COLORS_HUE = [210, 262, 168, 340, 38, 285, 196, 18];

        const SiteCard = ({ s, i, isGrand }) => {
          const tn = isGrand ? gtn2 : (s.transfer_net_effect || 0);
          const tc = isGrand ? gtc2 : ((s.non_supplier_cost||0) + (s.other_cost||0));
          const inc = isGrand ? gInc2 : ((s.cheque_received||0) + (s.income_from_source||0) + (tn>0?tn:0));
          const exp = isGrand ? gExp2 : (tc + (tn<0?Math.abs(tn):0));
          const st = isGrand ? gSt2 : (inc - exp);

          if (isGrand) {
            // Crown Jewel — Grand Total platinum card
            return (
              <div className="relative" style={{filter:'drop-shadow(0 24px 40px rgba(168,85,247,0.35)) drop-shadow(0 8px 16px rgba(0,0,0,0.7))'}}>
                <div className="relative overflow-hidden" style={{
                  clipPath: SITE_DIAMOND_CLIP,
                  background: 'linear-gradient(145deg, #1e1035 0%, #0f172a 35%, #042f2e 70%, #0c0a1a 100%)',
                }}>
                  {/* Gold shimmer border */}
                  <div className="absolute inset-0 pointer-events-none" style={{background:'linear-gradient(145deg, rgba(251,191,36,0.15) 0%, rgba(168,85,247,0.08) 40%, rgba(20,184,166,0.12) 100%)'}} />
                  {/* Top gloss */}
                  <div className="absolute inset-0 pointer-events-none" style={{background:'linear-gradient(180deg, rgba(255,255,255,0.08) 0%, transparent 40%)'}} />

                  <div className="relative p-6">
                    <div className="flex items-start justify-between mb-6">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-12 flex items-center justify-center" style={{clipPath:SITE_DIAMOND_CLIP, background:'linear-gradient(135deg, #fbbf24, #f59e0b, #d97706)', filter:'drop-shadow(0 4px 12px rgba(251,191,36,0.5))'}}>
                          <BarChart3 className="w-6 h-6 text-white" />
                        </div>
                        <div>
                          <p className="text-lg font-black text-white">{companyName}</p>
                          <p className="text-[10px] text-amber-400/70 uppercase tracking-widest">Grand Total · {totalSites} sites · {data.period?.from} – {data.period?.to}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-[9px] text-slate-500 uppercase tracking-widest mb-1.5">Net Status</p>
                        <div className={`px-4 py-2 font-black text-base ${st>=0?'text-emerald-300':'text-red-300'}`} style={{
                          clipPath:'polygon(10px 0%, calc(100% - 10px) 0%, 100% 10px, 100% calc(100% - 10px), calc(100% - 10px) 100%, 10px 100%, 0% calc(100% - 10px), 0% 10px)',
                          background: st>=0 ? 'rgba(16,185,129,0.15)' : 'rgba(239,68,68,0.15)',
                          border: st>=0 ? '1px solid rgba(16,185,129,0.3)' : '1px solid rgba(239,68,68,0.3)',
                        }}>
                          {formatCurrency(st)}
                        </div>
                      </div>
                    </div>

                    <div className="grid grid-cols-3 gap-x-6 gap-y-4">
                      {[
                        {l:'Bill Value',         v:g2.total_bill_value,  c:'text-white',       glow: null},
                        {l:'Payment to Parties', v:g2.non_supplier_cost, c:'text-white',        glow: null},
                        {l:'Other Cost',         v:g2.other_cost,        c:'text-amber-300',    glow:'rgba(251,191,36,0.4)'},
                        {l:'Site Transfer Net',  v:gtn2,                 c:gtn2>0?'text-emerald-400':gtn2<0?'text-red-400':'text-slate-500', glow: gtn2>0?'rgba(52,211,153,0.4)':gtn2<0?'rgba(239,68,68,0.4)':null},
                        {l:'Total Cost',         v:gtc2,                 c:'text-slate-100',    glow: null},
                        {l:'Gross Received',     v:g2.gross_received,    c:'text-slate-100',    glow: null},
                        {l:'Income from Source', v:g2.income_from_source,c:'text-emerald-400',  glow:'rgba(52,211,153,0.4)'},
                        {l:'Cheque Received',    v:g2.cheque_received,   c:'text-cyan-300',     glow:'rgba(34,211,238,0.4)'},
                        {l:'Retention Money',    v:g2.retention_money,   c:'text-slate-500',    glow: null},
                      ].map((d,j) => (
                        <div key={j} className={j<6?'pb-3 border-b border-white/[0.05]':''}>
                          <p className="text-[9px] text-slate-600 uppercase tracking-widest font-medium mb-1">{d.l}</p>
                          <p className={`text-sm font-black ${d.c}`} style={d.glow?{textShadow:`0 0 12px ${d.glow}`}:undefined}>{formatCurrency(d.v||0)}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            );
          }

          const hue = SITE_COLORS_HUE[i % SITE_COLORS_HUE.length];
          return (
            <div className="relative group" style={{filter:`drop-shadow(0 12px 20px hsla(${hue},70%,30%,0.35)) drop-shadow(0 4px 8px rgba(0,0,0,0.6))`}}>
              <div className="relative overflow-hidden" style={{
                clipPath: SITE_DIAMOND_CLIP,
                background: `linear-gradient(145deg, hsl(${hue},55%,12%) 0%, hsl(${hue},45%,8%) 100%)`,
                transition: 'transform 0.25s',
              }}
                onMouseEnter={e => e.currentTarget.style.transform='translateY(-2px)'}
                onMouseLeave={e => e.currentTarget.style.transform='translateY(0)'}
              >
                <div className="absolute inset-0 pointer-events-none" style={{background:`linear-gradient(175deg, hsla(${hue},80%,80%,0.08) 0%, transparent 50%)`}} />
                <div className="relative p-5">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 flex items-center justify-center text-white text-sm font-black" style={{
                        clipPath:'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                        background:`linear-gradient(135deg, hsl(${hue},80%,55%), hsl(${hue},70%,40%))`,
                        filter:`drop-shadow(0 2px 6px hsla(${hue},80%,50%,0.5))`,
                        minWidth:'36px', minHeight:'36px',
                      }}>{s.sl_no || i+1}</div>
                      <div>
                        <p className="text-sm font-black text-white">{s.site_name}</p>
                        {s.is_office && <span className="text-[9px] px-2 py-0.5 rounded-sm font-bold text-amber-300" style={{background:'rgba(251,191,36,0.15)'}}>Office</span>}
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-[9px] text-slate-600 uppercase tracking-wider mb-1">Status</p>
                      <span className={`text-xs font-black px-3 py-1 ${st>=0?'text-emerald-300':'text-red-400'}`} style={{
                        clipPath:'polygon(8px 0%, calc(100% - 8px) 0%, 100% 8px, 100% calc(100% - 8px), calc(100% - 8px) 100%, 8px 100%, 0% calc(100% - 8px), 0% 8px)',
                        background: st>=0 ? 'rgba(16,185,129,0.15)' : 'rgba(239,68,68,0.15)',
                      }}>{formatCurrency(st)}</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-x-4 gap-y-2.5">
                    {[
                      {l:'Bill Value',         v:s.total_bill_value,  c:`hsl(${hue},50%,75%)`},
                      {l:'Pmts to Parties',    v:s.non_supplier_cost, c:'#e2e8f0'},
                      {l:'Other Cost',         v:s.other_cost,        c:'#fcd34d'},
                      {l:'Transfer Net',       v:tn,                  c:tn>0?'#6ee7b7':tn<0?'#f87171':'#64748b'},
                      {l:'Total Cost',         v:tc,                  c:'#e2e8f0'},
                      {l:'Gross Received',     v:s.gross_received,    c:'#e2e8f0'},
                      {l:'Income/Source',      v:s.income_from_source,c:'#6ee7b7'},
                      {l:'Cheque Recv',        v:s.cheque_received,   c:'#67e8f9'},
                      {l:'Retention',          v:s.retention_money,   c:'#94a3b8'},
                    ].map((d,j) => (
                      <div key={j}>
                        <p className="text-[9px] text-slate-600 uppercase tracking-wider">{d.l}</p>
                        <p className="text-xs font-bold mt-0.5" style={{color:d.c}}>{formatCurrency(d.v||0)}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          );
        };

        return (
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-5 h-5 flex items-center justify-center" style={{clipPath:'polygon(50% 0%,100% 50%,50% 100%,0% 50%)', background:'linear-gradient(135deg,#fbbf24,#f59e0b)'}}>
                <Activity className="w-2.5 h-2.5 text-white" />
              </div>
              <h2 className="text-xs font-black text-slate-400 uppercase tracking-widest">Part B: Site Summary</h2>
              <span className="text-[9px] text-slate-600 bg-slate-800 px-2 py-0.5 rounded-full font-bold">{totalSites} sites</span>
            </div>

            <SiteCard isGrand i={-1} s={{}} />

            <div className="space-y-4 mt-4">
              {data.site_table.map((s, i) => <SiteCard key={s.site_id} s={s} i={i} />)}
            </div>

            {/* Formula note */}
            <div className="mt-4 p-4 rounded-xl text-xs space-y-2" style={{background:'rgba(15,23,42,0.7)', border:'1px solid rgba(255,255,255,0.06)'}}>
              <p className="font-bold text-slate-400 flex items-center gap-1.5 uppercase tracking-wider text-[10px]"><Shield className="w-3 h-3 text-teal-500" />Status Formula</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-2">
                <div className="p-2.5 rounded-lg" style={{background:'rgba(16,185,129,0.08)', border:'1px solid rgba(16,185,129,0.15)'}}>
                  <p className="font-semibold text-emerald-400 text-[10px] mb-1">Transfer Net GREEN (income)</p>
                  <p className="font-mono text-[9px] text-emerald-600">Status = (Cheque + IncomeSrc + TransNet) − TotalCost</p>
                </div>
                <div className="p-2.5 rounded-lg" style={{background:'rgba(239,68,68,0.08)', border:'1px solid rgba(239,68,68,0.15)'}}>
                  <p className="font-semibold text-red-400 text-[10px] mb-1">Transfer Net RED (expense)</p>
                  <p className="font-mono text-[9px] text-red-600">Status = (Cheque + IncomeSrc) − (TotalCost + |TransNet|)</p>
                </div>
              </div>
              <p className="text-[9px] text-slate-700">TotalCost = Payments + OtherCost (TransferNet excluded from TotalCost)</p>
            </div>
          </div>
        );
      })()}

      {/* Footer */}
      <div className="text-center py-4 text-[9px] text-slate-700 uppercase tracking-widest">
        {companyName} · Company Report · {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })} · Powered by Site Pe
      </div>
    </div>
  );
};

export default CompanyReportPage;
