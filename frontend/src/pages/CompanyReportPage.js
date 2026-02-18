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

  return (
    /* ═══════════════════════════ PAGE WRAPPER — TEAL BG ═══════════════════════════ */
    <div className="min-h-screen -m-4 sm:-m-6 p-4 sm:p-6" style={{background: PAGE_BG}} data-testid="company-report-page">
      <div className="max-w-4xl mx-auto space-y-5">

        {/* ── HEADER ── Glassmorphism panel ─────────────────────────────── */}
        <div className="relative overflow-hidden p-5" style={{
          clipPath: DCLIP,
          background: 'rgba(255,255,255,0.08)',
          backdropFilter: 'blur(20px)',
          WebkitBackdropFilter: 'blur(20px)',
          borderTop: '1px solid rgba(255,255,255,0.30)',
          borderLeft: '1px solid rgba(255,255,255,0.15)',
          borderRight: '1px solid rgba(255,255,255,0.15)',
          borderBottom: '3px solid rgba(0,0,0,0.15)',
        }}>
          {/* subtle teal shimmer */}
          <div className="absolute inset-0 pointer-events-none" style={{background:'linear-gradient(135deg,rgba(45,212,191,0.12) 0%,transparent 60%)'}} />

          <div className="relative flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button onClick={() => navigate('/dashboard')} className="p-2 rounded-xl text-white/70 hover:text-white hover:bg-white/10 transition">
                <ArrowLeft className="w-4 h-4" />
              </button>
              {/* Diamond icon */}
              <div className="w-11 h-11 flex items-center justify-center flex-shrink-0" style={{
                clipPath: DCLIP_SM,
                background: 'linear-gradient(135deg,#2dd4bf,#0891b2)',
                borderTop: '1px solid rgba(255,255,255,0.4)',
                borderBottom: '2px solid rgba(0,0,0,0.2)',
              }}>
                <BarChart3 className="w-5 h-5 text-white" />
              </div>
              <div>
                <div className="flex items-center gap-1.5 mb-0.5">
                  <Building2 className="w-3 h-3 text-teal-300" />
                  <span className="text-teal-300 text-[10px] font-bold uppercase tracking-widest">{companyName}</span>
                </div>
                <h1 className="text-lg font-black text-white tracking-tight leading-none">Company Report</h1>
                <p className="text-white/40 text-[10px] mt-0.5">40-Point Analysis + Site Summary</p>
              </div>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <div className="text-right mr-1">
                <div className="flex items-center gap-1 text-white/40 text-[9px] uppercase tracking-wider"><Calendar className="w-2.5 h-2.5" />Period</div>
                <p className="text-white text-[11px] font-bold mt-0.5">{data.period?.from} → {data.period?.to}</p>
              </div>
              {/* Glass pill buttons */}
              <button onClick={exportCSV} className="flex items-center gap-1.5 px-3 py-1.5 text-[11px] font-bold text-white rounded-full transition hover:bg-white/20" style={{
                background:'rgba(255,255,255,0.12)',
                borderTop:'1px solid rgba(255,255,255,0.3)',
                borderBottom:'2px solid rgba(0,0,0,0.2)',
                border:'1px solid rgba(255,255,255,0.2)',
              }}>
                <FileSpreadsheet className="w-3.5 h-3.5" />Excel
              </button>
              <button onClick={exportPDF} className="flex items-center gap-1.5 px-3 py-1.5 text-[11px] font-bold text-white rounded-full transition hover:bg-white/20" style={{
                background:'rgba(255,255,255,0.12)',
                border:'1px solid rgba(255,255,255,0.2)',
                borderTop:'1px solid rgba(255,255,255,0.3)',
                borderBottom:'2px solid rgba(0,0,0,0.2)',
              }}>
                <FileText className="w-3.5 h-3.5" />PDF
              </button>
            </div>
          </div>

          {/* Summary metrics row */}
          <div className="relative grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-4" style={{borderTop:'1px solid rgba(255,255,255,0.1)'}}>
            {[
              {label:'Total Revenue', value:formatCurrency(g.gross_received||0), color:'#34d399'},
              {label:'Total Cost',    value:formatCurrency(gtc),                  color:'#f87171'},
              {label:'Net Status',   value:formatCurrency(gStatus),              color: gStatus>=0?'#34d399':'#f87171'},
              {label:'Active Sites', value:String(totalSites),                   color:'#67e8f9'},
            ].map((item,i) => (
              <div key={i}>
                <p className="text-[9px] uppercase tracking-widest text-white/40 mb-1">{item.label}</p>
                <p className="text-base font-black" style={{color:item.color}}>{item.value}</p>
              </div>
            ))}
          </div>
        </div>

        {/* ── PART A: 40-POINT GLASSMORPHISM KPI GRID ───────────────────── */}
        <div>
          <div className="flex items-center gap-2 mb-3 px-1">
            <Layers className="w-3.5 h-3.5 text-teal-300" />
            <p className="text-[10px] font-black text-teal-300 uppercase tracking-widest">Part A: 40-Point Analysis</p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {displayed.map((k, idx) => {
              const isNeg = k.type === 'currency' && k.value < 0;
              const displayVal = k.type === 'currency'
                ? formatCurrency(k.value)
                : k.type === 'percent' ? `${k.value}%` : String(k.value);

              // Vibrant accent colour cycling for the value text + badge
              const ACCENTS = ['#f472b6','#34d399','#60a5fa','#fbbf24','#a78bfa','#f87171','#2dd4bf','#fb923c'];
              const accent = isNeg ? '#f87171' : ACCENTS[idx % ACCENTS.length];

              return (
                <div key={k.no} className="relative overflow-hidden" style={{
                  clipPath: DCLIP,
                  background: 'rgba(255,255,255,0.10)',
                  backdropFilter: 'blur(16px)',
                  WebkitBackdropFilter: 'blur(16px)',
                  borderTop: '1px solid rgba(255,255,255,0.35)',
                  borderLeft: '1px solid rgba(255,255,255,0.15)',
                  borderRight: '1px solid rgba(255,255,255,0.10)',
                  borderBottom: '3px solid rgba(0,0,0,0.15)',
                  transition: 'background 0.2s',
                }}
                  onMouseEnter={e => e.currentTarget.style.background='rgba(255,255,255,0.18)'}
                  onMouseLeave={e => e.currentTarget.style.background='rgba(255,255,255,0.10)'}
                >
                  {/* gloss streak */}
                  <div className="absolute inset-0 pointer-events-none" style={{background:'linear-gradient(175deg,rgba(255,255,255,0.12) 0%,transparent 45%)'}} />

                  <div className="relative p-3.5">
                    {/* Badge + label row */}
                    <div className="flex items-start justify-between gap-2 mb-2.5">
                      <p className="text-[10px] text-white/70 font-semibold leading-tight flex-1">{k.label}</p>
                      {/* Diamond number badge */}
                      <div className="flex-shrink-0 w-5 h-5 flex items-center justify-center text-[9px] font-black text-white" style={{
                        clipPath:'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                        background: accent,
                        minWidth:20, minHeight:20,
                      }}>{k.no}</div>
                    </div>
                    <p className="text-base font-black leading-none" style={{color: accent}}>{displayVal}</p>
                  </div>
                </div>
              );
            })}
          </div>

          {kpis.length > 8 && (
            <button onClick={() => setShowAllKpis(!showAllKpis)}
              className="mt-3 w-full py-2.5 text-[11px] font-bold text-white uppercase tracking-widest transition"
              style={{
                clipPath: DCLIP_SM,
                background: 'rgba(255,255,255,0.10)',
                backdropFilter: 'blur(12px)',
                WebkitBackdropFilter: 'blur(12px)',
                borderTop: '1px solid rgba(255,255,255,0.3)',
                borderBottom: '2px solid rgba(0,0,0,0.15)',
                border: '1px solid rgba(255,255,255,0.15)',
              }}
              onMouseEnter={e => e.currentTarget.style.background='rgba(255,255,255,0.18)'}
              onMouseLeave={e => e.currentTarget.style.background='rgba(255,255,255,0.10)'}
            >
              {showAllKpis ? `▲ Show Less` : `▼ View All ${kpis.length} KPIs`}
            </button>
          )}
        </div>

        {/* ── PART B: SITE SUMMARY ────────────────────────────────────────── */}
        {data.site_table?.length > 0 && (() => {
          const g2   = data.grand_totals || {};
          const gtn2 = g2.transfer_net_effect || 0;
          const gtc2 = (g2.non_supplier_cost||0)+(g2.other_cost||0);
          const gInc2= (g2.cheque_received||0)+(g2.income_from_source||0)+(gtn2>0?gtn2:0);
          const gExp2= gtc2+(gtn2<0?Math.abs(gtn2):0);
          const gSt2 = gInc2 - gExp2;

          return (
            <div>
              <div className="flex items-center gap-2 mb-3 px-1">
                <Building2 className="w-3.5 h-3.5 text-teal-300" />
                <p className="text-[10px] font-black text-teal-300 uppercase tracking-widest">Part B: Site Summary</p>
                <span className="text-[9px] text-white/40 bg-white/10 px-2 py-0.5 rounded-full">{totalSites} sites</span>
              </div>

              {/* ── GRAND TOTAL — Clean Premium White Card ── */}
              <div className="relative overflow-hidden" style={{
                clipPath: DCLIP,
                background: '#ffffff',
                borderTop: '1px solid #e2e8f0',
                borderLeft: '1px solid #f1f5f9',
                borderRight: '1px solid #f1f5f9',
                borderBottom: '4px solid #cbd5e1',
              }}>
                {/* Teal top accent bar */}
                <div className="absolute top-0 left-0 right-0 h-1" style={{background:'linear-gradient(90deg,#14b8a6,#0891b2,#6366f1)'}} />
                {/* Light gloss */}
                <div className="absolute inset-0 pointer-events-none" style={{background:'linear-gradient(180deg,rgba(255,255,255,0.9) 0%,rgba(248,250,252,0.4) 100%)'}} />

                <div className="relative p-5 pt-6">
                  <div className="flex items-start justify-between mb-5">
                    <div className="flex items-center gap-3">
                      <div className="w-11 h-11 flex items-center justify-center" style={{
                        clipPath: DCLIP_SM,
                        background: 'linear-gradient(135deg,#14b8a6,#0891b2)',
                        borderTop: '1px solid rgba(255,255,255,0.6)',
                        borderBottom: '2px solid rgba(0,0,0,0.12)',
                      }}>
                        <BarChart3 className="w-5 h-5 text-white" />
                      </div>
                      <div>
                        <p className="text-base font-black text-slate-900">{companyName}</p>
                        <p className="text-[10px] text-slate-400 uppercase tracking-wider">Grand Total · {totalSites} sites · {data.period?.from}–{data.period?.to}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-1.5">Net Status</p>
                      <div className={`px-3 py-1.5 text-sm font-black ${gSt2>=0?'text-emerald-600':'text-red-500'}`} style={{
                        clipPath:'polygon(10px 0%,calc(100% - 10px) 0%,100% 10px,100% calc(100% - 10px),calc(100% - 10px) 100%,10px 100%,0% calc(100% - 10px),0% 10px)',
                        background: gSt2>=0 ? '#f0fdf4' : '#fff1f2',
                        borderTop: `1px solid ${gSt2>=0?'#bbf7d0':'#fecdd3'}`,
                        borderBottom: `2px solid ${gSt2>=0?'#86efac':'#fda4af'}`,
                      }}>
                        {formatCurrency(gSt2)}
                      </div>
                    </div>
                  </div>

                  {/* Teal separator */}
                  <div className="w-full h-px mb-4" style={{background:'linear-gradient(90deg,#14b8a6,rgba(20,184,166,0.1))'}} />

                  <div className="grid grid-cols-3 gap-x-4 gap-y-4">
                    {[
                      {l:'Bill Value',         v:g2.total_bill_value,  c:'#0f172a', sub:false},
                      {l:'Payment to Parties', v:g2.non_supplier_cost, c:'#0f172a', sub:false},
                      {l:'Other Cost',         v:g2.other_cost,        c:'#d97706', sub:false},
                      {l:'Site Transfer Net',  v:gtn2,                 c:gtn2>0?'#059669':gtn2<0?'#dc2626':'#94a3b8', sub:false},
                      {l:'Total Cost',         v:gtc2,                 c:'#1e293b', sub:false},
                      {l:'Gross Received',     v:g2.gross_received,    c:'#1e293b', sub:false},
                      {l:'Income from Source', v:g2.income_from_source,c:'#059669', sub:false},
                      {l:'Cheque Received',    v:g2.cheque_received,   c:'#0891b2', sub:false},
                      {l:'Retention Money',    v:g2.retention_money,   c:'#64748b', sub:false},
                    ].map((d,j)=>(
                      <div key={j} className={j<6?'pb-3 border-b border-slate-100':''}>
                        <p className="text-[9px] text-slate-400 uppercase tracking-wider font-semibold mb-1">{d.l}</p>
                        <p className="text-sm font-black" style={{color:d.c}}>{formatCurrency(d.v||0)}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* ── INDIVIDUAL SITE CARDS — Instagram vibrant ── */}
              <div className="space-y-3 mt-3">
                {data.site_table.map((s,i) => {
                  const tn = s.transfer_net_effect || 0;
                  const tc = (s.non_supplier_cost||0)+(s.other_cost||0);
                  const inc = (s.cheque_received||0)+(s.income_from_source||0)+(tn>0?tn:0);
                  const exp = tc+(tn<0?Math.abs(tn):0);
                  const st = inc - exp;
                  const grad = IG_GRADS[i % IG_GRADS.length];

                  return (
                    <div key={s.site_id} className="relative overflow-hidden" style={{
                      clipPath: DCLIP,
                      background: grad,
                      borderTop: '1px solid rgba(255,255,255,0.45)',
                      borderLeft: '1px solid rgba(255,255,255,0.25)',
                      borderRight: '1px solid rgba(255,255,255,0.15)',
                      borderBottom: '4px solid rgba(0,0,0,0.18)',
                    }}>
                      {/* Gloss */}
                      <div className="absolute inset-0 pointer-events-none" style={{background:'linear-gradient(180deg,rgba(255,255,255,0.22) 0%,rgba(255,255,255,0.05) 45%,transparent 100%)'}} />

                      <div className="relative p-5">
                        <div className="flex items-start justify-between mb-4">
                          <div className="flex items-center gap-2.5">
                            {/* Site number — diamond badge */}
                            <div className="w-9 h-9 flex items-center justify-center text-xs font-black text-white flex-shrink-0" style={{
                              clipPath:'polygon(50% 0%,100% 50%,50% 100%,0% 50%)',
                              background:'rgba(0,0,0,0.20)',
                              borderTop:'1px solid rgba(255,255,255,0.4)',
                            }}>{s.sl_no || i+1}</div>
                            <div>
                              <p className="text-base font-black text-white drop-shadow-sm">{s.site_name}</p>
                              {s.is_office && (
                                <span className="text-[9px] px-2 py-0.5 rounded-sm font-bold text-white" style={{background:'rgba(0,0,0,0.20)'}}>Office</span>
                              )}
                            </div>
                          </div>
                          {/* Status badge */}
                          <div className="text-right">
                            <p className="text-[9px] text-white/60 uppercase tracking-wider mb-1">Status</p>
                            <span className="text-xs font-black text-white px-3 py-1" style={{
                              clipPath:'polygon(8px 0%,calc(100% - 8px) 0%,100% 8px,100% calc(100% - 8px),calc(100% - 8px) 100%,8px 100%,0% calc(100% - 8px),0% 8px)',
                              background: st>=0 ? 'rgba(0,0,0,0.22)' : 'rgba(0,0,0,0.22)',
                              borderTop:'1px solid rgba(255,255,255,0.35)',
                              borderBottom:'2px solid rgba(0,0,0,0.2)',
                            }}>
                              {formatCurrency(st)}
                            </span>
                          </div>
                        </div>

                        <div className="grid grid-cols-3 gap-x-3 gap-y-2.5">
                          {[
                            {l:'Bill Value',      v:s.total_bill_value},
                            {l:'Pmts/Parties',    v:s.non_supplier_cost},
                            {l:'Other Cost',      v:s.other_cost},
                            {l:'Transfer Net',    v:tn},
                            {l:'Total Cost',      v:tc},
                            {l:'Gross Received',  v:s.gross_received},
                            {l:'Income/Source',   v:s.income_from_source},
                            {l:'Cheque Recv',     v:s.cheque_received},
                            {l:'Retention',       v:s.retention_money},
                          ].map((d,j)=>(
                            <div key={j}>
                              <p className="text-[9px] text-white/60 uppercase tracking-wider">{d.l}</p>
                              <p className="text-xs font-black text-white mt-0.5">{formatCurrency(d.v||0)}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Formula note */}
              <div className="mt-3 p-4" style={{
                clipPath: DCLIP_SM,
                background:'rgba(255,255,255,0.07)',
                backdropFilter:'blur(12px)',
                WebkitBackdropFilter:'blur(12px)',
                borderTop:'1px solid rgba(255,255,255,0.25)',
                borderBottom:'2px solid rgba(0,0,0,0.12)',
                border:'1px solid rgba(255,255,255,0.12)',
              }}>
                <p className="text-[10px] font-black text-white/60 uppercase tracking-widest flex items-center gap-1.5 mb-2">
                  <Shield className="w-3 h-3 text-teal-400" />Status Formula
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <div className="p-2 rounded-lg" style={{background:'rgba(52,211,153,0.12)', border:'1px solid rgba(52,211,153,0.25)'}}>
                    <p className="text-[9px] font-bold text-emerald-300 mb-0.5">Transfer Net GREEN</p>
                    <p className="font-mono text-[9px] text-emerald-400">Status = (Cheque+IncomeSrc+TransNet) − TotalCost</p>
                  </div>
                  <div className="p-2 rounded-lg" style={{background:'rgba(248,113,113,0.12)', border:'1px solid rgba(248,113,113,0.25)'}}>
                    <p className="text-[9px] font-bold text-red-300 mb-0.5">Transfer Net RED</p>
                    <p className="font-mono text-[9px] text-red-400">Status = (Cheque+IncomeSrc) − (TotalCost+|TransNet|)</p>
                  </div>
                </div>
              </div>
            </div>
          );
        })()}

        {/* Footer */}
        <p className="text-center text-[9px] text-white/30 uppercase tracking-widest pb-4">
          {companyName} · Generated {new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · Powered by Site Pe
        </p>

      </div>
    </div>
  );
};

export default CompanyReportPage;
