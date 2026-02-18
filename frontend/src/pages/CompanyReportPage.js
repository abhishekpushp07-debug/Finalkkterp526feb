import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { ArrowLeft, BarChart3, Loader2, FileSpreadsheet, FileText, Building2, Calendar, TrendingUp, TrendingDown, Shield } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CompanyReportPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showAllKpis, setShowAllKpis] = useState(false);
  const companyName = user?.company_name || 'Company';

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

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>;
  if (!data) return <div className="text-center py-20 text-slate-400">Failed to load report</div>;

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
    <div className="space-y-6" data-testid="company-report-page">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-teal-900 rounded-2xl p-6 text-white relative overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-teal-500/10 rounded-full -translate-y-1/2 translate-x-1/2" />
        <div className="absolute bottom-0 left-32 w-40 h-40 bg-cyan-500/10 rounded-full translate-y-1/2" />
        <div className="relative flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button onClick={() => navigate('/dashboard')} className="p-2 hover:bg-white/10 rounded-lg transition"><ArrowLeft className="w-5 h-5" /></button>
            <div className="p-3 rounded-xl bg-gradient-to-br from-teal-400 to-cyan-500 shadow-lg shadow-teal-500/30"><BarChart3 className="w-7 h-7 text-white" /></div>
            <div>
              <div className="flex items-center gap-2 mb-1">
                <Building2 className="w-4 h-4 text-teal-400" />
                <span className="text-teal-300 text-sm font-medium">{companyName}</span>
              </div>
              <h1 className="text-2xl font-black tracking-tight">Company Report</h1>
              <p className="text-slate-400 text-sm">40-Point Analysis + Site Summary</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right mr-4">
              <div className="flex items-center gap-1.5 text-slate-400 text-xs"><Calendar className="w-3.5 h-3.5" />Financial Period</div>
              <p className="text-sm font-semibold text-white mt-0.5">{data.period?.from} → {data.period?.to}</p>
            </div>
            <Button size="sm" variant="outline" onClick={exportCSV} className="border-white/20 text-white hover:bg-white/10"><FileSpreadsheet className="w-4 h-4 mr-1" />Excel</Button>
            <Button size="sm" variant="outline" onClick={exportPDF} className="border-white/20 text-white hover:bg-white/10"><FileText className="w-4 h-4 mr-1" />PDF</Button>
          </div>
        </div>
        {/* Quick summary bar */}
        <div className="relative grid grid-cols-4 gap-4 mt-5 pt-4 border-t border-white/10">
          <div><p className="text-[10px] text-slate-400 uppercase">Total Revenue</p><p className="text-lg font-bold text-emerald-400">{formatCurrency(g.gross_received||0)}</p></div>
          <div><p className="text-[10px] text-slate-400 uppercase">Total Cost</p><p className="text-lg font-bold text-red-400">{formatCurrency(gtc)}</p></div>
          <div><p className="text-[10px] text-slate-400 uppercase">Net Status</p><p className={`text-lg font-bold ${gStatus>=0?'text-emerald-400':'text-red-400'}`}>{formatCurrency(gStatus)}</p></div>
          <div><p className="text-[10px] text-slate-400 uppercase">Sites</p><p className="text-lg font-bold text-cyan-400">{totalSites}</p></div>
        </div>
      </div>

      {/* Part A: KPIs */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <Shield className="w-4 h-4 text-teal-600" />
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wide">Part A: 40-Point Company Analysis</h2>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {displayed.map((k, idx) => {
            const palettes = [
              { bg: 'bg-blue-50', border: 'border-blue-200', num: 'bg-blue-500 text-white', val: 'text-rose-600', label: 'text-blue-600' },
              { bg: 'bg-emerald-50', border: 'border-emerald-200', num: 'bg-emerald-500 text-white', val: 'text-indigo-700', label: 'text-emerald-600' },
              { bg: 'bg-amber-50', border: 'border-amber-200', num: 'bg-amber-500 text-white', val: 'text-teal-700', label: 'text-amber-600' },
              { bg: 'bg-violet-50', border: 'border-violet-200', num: 'bg-violet-500 text-white', val: 'text-orange-600', label: 'text-violet-600' },
              { bg: 'bg-rose-50', border: 'border-rose-200', num: 'bg-rose-500 text-white', val: 'text-blue-700', label: 'text-rose-600' },
              { bg: 'bg-teal-50', border: 'border-teal-200', num: 'bg-teal-500 text-white', val: 'text-purple-700', label: 'text-teal-600' },
              { bg: 'bg-sky-50', border: 'border-sky-200', num: 'bg-sky-500 text-white', val: 'text-emerald-700', label: 'text-sky-600' },
              { bg: 'bg-orange-50', border: 'border-orange-200', num: 'bg-orange-500 text-white', val: 'text-cyan-700', label: 'text-orange-600' },
            ];
            const p = palettes[idx % palettes.length];
            const isNeg = k.type === 'currency' && k.value < 0;
            return (
            <div key={k.no} className={`${p.bg} border ${p.border} rounded-xl p-3.5 hover:shadow-md transition-all`}>
              <div className="flex items-center gap-2 mb-2">
                <span className={`w-5 h-5 rounded-full ${p.num} flex items-center justify-center text-[9px] font-bold`}>{k.no}</span>
                <p className={`text-[11px] ${p.label} font-medium truncate`}>{k.label}</p>
              </div>
              <p className={`text-lg font-black ${isNeg ? 'text-red-600' : p.val}`}>
                {k.type === 'currency' ? formatCurrency(k.value) : k.type === 'percent' ? `${k.value}%` : String(k.value)}
              </p>
            </div>
            );
          })}
        </div>
        {kpis.length > 8 && (
          <button onClick={() => setShowAllKpis(!showAllKpis)} className="mt-2 w-full text-center py-2 text-sm font-medium text-teal-700 bg-teal-50 hover:bg-teal-100 rounded-lg">
            {showAllKpis ? `Show Less (8 of ${kpis.length})` : `View All ${kpis.length} KPIs`}
          </button>
        )}
      </div>

      {/* Part B: Site Summary */}
      {data.site_table?.length > 0 && (() => {
        const maxBill = Math.max(...data.site_table.map(s => s.total_bill_value || 0), 1);
        const maxPay = Math.max(...data.site_table.map(s => s.non_supplier_cost || 0), 1);
        return (
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Building2 className="w-4 h-4 text-teal-600" />
            <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wide">Part B: Site Summary</h2>
            <span className="text-[10px] text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full">{totalSites} sites</span>
          </div>

          {/* Site Cards (visual) */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 mb-4">
            {data.site_table.map((s, i) => {
              const tn = s.transfer_net_effect || 0;
              const tc = (s.non_supplier_cost||0) + (s.other_cost||0);
              const inc = (s.cheque_received||0) + (s.income_from_source||0) + (tn>0?tn:0);
              const exp = tc + (tn<0?Math.abs(tn):0);
              const st = inc - exp;
              const billPct = Math.round((s.total_bill_value||0)/maxBill*100);
              return (
              <div key={s.site_id} className="bg-white rounded-xl border border-slate-200 p-4 hover:shadow-md transition-all">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-white text-sm font-bold ${i===0?'bg-blue-500':'bg-violet-500'}`}>{s.sl_no}</div>
                    <div><p className="font-bold text-slate-800">{s.site_name}</p>{s.is_office && <span className="text-[9px] px-1.5 py-0.5 bg-amber-200 text-amber-800 rounded-full">Office</span>}</div>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-sm font-bold ${st>=0?'bg-emerald-100 text-emerald-700 border border-emerald-200':'bg-red-100 text-red-700 border border-red-200'}`}>{formatCurrency(st)}</span>
                </div>
                <div className="grid grid-cols-3 gap-3 text-xs">
                  <div><p className="text-slate-400 mb-0.5">Bills</p><p className="font-bold text-slate-800">{formatCurrency(s.total_bill_value)}</p>
                    <div className="w-full h-1 bg-slate-100 rounded-full mt-1"><div className="h-full bg-blue-400 rounded-full" style={{width:`${billPct}%`}} /></div></div>
                  <div><p className="text-slate-400 mb-0.5">Payments</p><p className="font-bold text-slate-800">{formatCurrency(s.non_supplier_cost)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Other Cost</p><p className="font-bold text-orange-600">{formatCurrency(s.other_cost)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Transfer Net</p><p className={`font-bold ${tn>0?'text-emerald-600':tn<0?'text-red-600':'text-slate-400'}`}>{formatCurrency(tn)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Gross Recv</p><p className="font-bold text-slate-800">{formatCurrency(s.gross_received)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Income Src</p><p className="font-bold text-emerald-600">{formatCurrency(s.income_from_source)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Cheque</p><p className="font-bold text-slate-800">{formatCurrency(s.cheque_received)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Retention</p><p className="font-bold text-slate-500">{formatCurrency(s.retention_money||0)}</p></div>
                  <div><p className="text-slate-400 mb-0.5">Total Cost</p><p className="font-black text-slate-900">{formatCurrency(tc)}</p></div>
                </div>
              </div>
              );
            })}
          </div>

          {/* Detailed Table */}
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-800 text-white text-[11px]">
                    <th className="p-2.5 text-left w-8">#</th>
                    <th className="p-2.5 text-left">Site Name</th>
                    <th className="p-2.5 text-right">Bill Value</th>
                    <th className="p-2.5 text-right">Payment to Parties</th>
                    <th className="p-2.5 text-right">Other Cost</th>
                    <th className="p-2.5 text-right">Site Transfer Net</th>
                    <th className="p-2.5 text-right bg-slate-700">Total Cost</th>
                    <th className="p-2.5 text-right">Gross Received</th>
                    <th className="p-2.5 text-right">Income from Source</th>
                    <th className="p-2.5 text-right">Cheque Received</th>
                    <th className="p-2.5 text-right">Retention Money</th>
                    <th className="p-2.5 text-center bg-slate-700">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.site_table.map((s, i) => {
                    const tn = s.transfer_net_effect || 0;
                    const tnG = tn > 0;
                    const tnR = tn < 0;
                    const tc = (s.non_supplier_cost || 0) + (s.other_cost || 0);
                    const inc = (s.cheque_received || 0) + (s.income_from_source || 0) + (tnG ? tn : 0);
                    const exp = tc + (tnR ? Math.abs(tn) : 0);
                    const st = inc - exp;
                    return (
                      <tr key={s.site_id} className={`border-b border-slate-100 ${s.is_office ? 'bg-amber-50/50' : i % 2 === 0 ? 'bg-white' : 'bg-slate-50/30'} hover:bg-blue-50/30 transition-colors`}>
                        <td className="p-2.5 text-slate-400 font-mono">{s.sl_no}</td>
                        <td className="p-2.5 font-semibold text-slate-800">{s.site_name}{s.is_office && <span className="ml-1.5 text-[9px] px-1.5 py-0.5 bg-amber-200 text-amber-800 rounded-full font-bold">Office</span>}</td>
                        <td className="p-2.5 text-right font-mono text-slate-700">{formatCurrency(s.total_bill_value)}</td>
                        <td className="p-2.5 text-right font-mono text-slate-700">{formatCurrency(s.non_supplier_cost)}</td>
                        <td className="p-2.5 text-right font-mono text-orange-600">{formatCurrency(s.other_cost)}</td>
                        <td className={`p-2.5 text-right font-mono font-bold ${tnG ? 'text-emerald-600' : tnR ? 'text-red-600' : 'text-slate-400'}`}>{formatCurrency(tn)}</td>
                        <td className="p-2.5 text-right font-mono font-bold text-slate-900 bg-slate-50">{formatCurrency(tc)}</td>
                        <td className="p-2.5 text-right font-mono text-slate-700">{formatCurrency(s.gross_received)}</td>
                        <td className="p-2.5 text-right font-mono text-emerald-600">{formatCurrency(s.income_from_source)}</td>
                        <td className="p-2.5 text-right font-mono text-slate-700">{formatCurrency(s.cheque_received)}</td>
                        <td className="p-2.5 text-right font-mono text-slate-500">{formatCurrency(s.retention_money || 0)}</td>
                        <td className="p-2.5 text-center bg-slate-50">
                          <span className={`inline-block min-w-[80px] px-2.5 py-1 rounded-full text-[11px] font-bold ${st >= 0 ? 'bg-emerald-100 text-emerald-700 border border-emerald-200' : 'bg-red-100 text-red-700 border border-red-200'}`}>
                            {formatCurrency(st)}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
                <tfoot>
                  {(() => {
                    const g = data.grand_totals || {};
                    const gtn = g.transfer_net_effect || 0;
                    const gtc = (g.non_supplier_cost||0) + (g.other_cost||0);
                    const gInc = (g.cheque_received||0) + (g.income_from_source||0) + (gtn>0?gtn:0);
                    const gExp = gtc + (gtn<0?Math.abs(gtn):0);
                    const gSt = gInc - gExp;
                    return (
                    <tr className="bg-gradient-to-r from-slate-800 to-slate-900 text-white font-bold text-xs">
                      <td className="p-3" colSpan="2"><span className="text-sm">GRAND TOTAL</span></td>
                      <td className="p-3 text-right font-mono">{formatCurrency(g.total_bill_value)}</td>
                      <td className="p-3 text-right font-mono">{formatCurrency(g.non_supplier_cost)}</td>
                      <td className="p-3 text-right font-mono text-orange-300">{formatCurrency(g.other_cost)}</td>
                      <td className={`p-3 text-right font-mono font-bold ${gtn>0?'text-emerald-300':gtn<0?'text-red-300':''}`}>{formatCurrency(gtn)}</td>
                      <td className="p-3 text-right font-mono text-white bg-slate-700/50">{formatCurrency(gtc)}</td>
                      <td className="p-3 text-right font-mono">{formatCurrency(g.gross_received)}</td>
                      <td className="p-3 text-right font-mono text-emerald-300">{formatCurrency(g.income_from_source)}</td>
                      <td className="p-3 text-right font-mono">{formatCurrency(g.cheque_received)}</td>
                      <td className="p-3 text-right font-mono text-slate-300">{formatCurrency(g.retention_money||0)}</td>
                      <td className="p-3 text-center bg-slate-700/50"><span className={`inline-block min-w-[80px] px-2.5 py-1 rounded-full text-[11px] font-bold ${gSt>=0?'bg-emerald-500/30 text-emerald-200 border border-emerald-400/30':'bg-red-500/30 text-red-200 border border-red-400/30'}`}>{formatCurrency(gSt)}</span></td>
                    </tr>
                    );
                  })()}
                </tfoot>
              </table>
            </div>
            <div className="px-5 py-4 bg-gradient-to-r from-slate-50 to-teal-50 border-t text-xs text-slate-600 space-y-1.5">
              <p className="font-bold text-slate-700 flex items-center gap-1.5"><Shield className="w-3.5 h-3.5 text-teal-600" />Status Calculation Formula</p>
              <div className="grid grid-cols-2 gap-4 mt-2">
                <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-2.5">
                  <p className="font-semibold text-emerald-800 text-[11px]">If Transfer Net is GREEN (income):</p>
                  <p className="font-mono text-[10px] mt-1 text-emerald-700">Status = (Cheque + Income Src + Transfer Net) − Total Cost</p>
                </div>
                <div className="bg-red-50 border border-red-200 rounded-lg p-2.5">
                  <p className="font-semibold text-red-800 text-[11px]">If Transfer Net is RED (expense):</p>
                  <p className="font-mono text-[10px] mt-1 text-red-700">Status = (Cheque + Income Src) − (Total Cost + |Transfer Net|)</p>
                </div>
              </div>
              <p className="text-[10px] text-slate-400 mt-1">Total Cost = Payment to Parties + Other Cost (Transfer Net NOT included in Total Cost)</p>
            </div>
          </div>
        </div>
        );
      })()}

      {/* Report Footer */}
      <div className="text-center py-4 text-[10px] text-slate-400">
        <p>{companyName} — Company Report generated on {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</p>
        <p className="mt-0.5">Powered by Site Pe</p>
      </div>
    </div>
  );
};

export default CompanyReportPage;
