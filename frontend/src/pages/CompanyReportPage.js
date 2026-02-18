import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, BarChart3, Loader2, FileSpreadsheet, FileText, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CompanyReportPage = () => {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showAllKpis, setShowAllKpis] = useState(false);

  useEffect(() => {
    api.get('/api/simple-reports/company/detailed-analysis').then(r => setData(r.data)).catch(() => {}).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>;
  if (!data) return <div className="text-center py-20 text-slate-400">Failed to load report</div>;

  const kpis = data.kpis || [];
  const displayed = showAllKpis ? kpis : kpis.slice(0, 8);

  return (
    <div className="space-y-5" data-testid="company-report-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => navigate('/dashboard')}><ArrowLeft className="w-5 h-5" /></Button>
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600"><BarChart3 className="w-6 h-6 text-white" /></div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Company Report</h1>
            <p className="text-sm text-slate-500">40-Point Analysis + Site Summary</p>
          </div>
        </div>
        <span className="text-xs text-slate-400 bg-slate-100 px-3 py-1 rounded-full">{data.period?.from} → {data.period?.to}</span>
      </div>

      {/* Part A: KPIs */}
      <div>
        <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wide mb-3">Part A: 40-Point Company Analysis</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {displayed.map(k => (
            <div key={k.no} className="bg-white rounded-xl border border-slate-200 p-3 hover:shadow-sm transition-shadow">
              <div className="flex items-center gap-1.5 mb-1">
                <span className="text-[10px] font-bold text-slate-300">#{k.no}</span>
                <p className="text-[10px] text-slate-500 truncate">{k.label}</p>
              </div>
              <p className={`text-sm font-bold ${k.type === 'currency' && k.value < 0 ? 'text-red-600' : k.color === 'green' ? 'text-emerald-600' : k.color === 'red' ? 'text-red-600' : 'text-slate-900'}`}>
                {k.type === 'currency' ? formatCurrency(k.value) : k.type === 'percent' ? `${k.value}%` : String(k.value)}
              </p>
            </div>
          ))}
        </div>
        {kpis.length > 8 && (
          <button onClick={() => setShowAllKpis(!showAllKpis)} className="mt-2 w-full text-center py-2 text-sm font-medium text-teal-700 bg-teal-50 hover:bg-teal-100 rounded-lg">
            {showAllKpis ? `Show Less (8 of ${kpis.length})` : `View All ${kpis.length} KPIs`}
          </button>
        )}
      </div>

      {/* Part B: Site Summary */}
      {data.site_table?.length > 0 && (
        <div>
          <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wide mb-3">Part B: Site Summary (12-Column)</h2>
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-800 text-white">
                    <th className="p-2 text-left">#</th>
                    <th className="p-2 text-left">Site Name</th>
                    <th className="p-2 text-right">Bill Value</th>
                    <th className="p-2 text-right">Payment to Parties</th>
                    <th className="p-2 text-right">Other Cost</th>
                    <th className="p-2 text-right">Site Transfer Net</th>
                    <th className="p-2 text-right font-bold">Total Cost</th>
                    <th className="p-2 text-right">Gross Received</th>
                    <th className="p-2 text-right">Income from Source</th>
                    <th className="p-2 text-right">Cheque Received</th>
                    <th className="p-2 text-right">Retention Money</th>
                    <th className="p-2 text-center">Status</th>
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
                      <tr key={s.site_id} className={`border-b border-slate-100 ${s.is_office ? 'bg-amber-50' : i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}`}>
                        <td className="p-2 text-slate-500">{s.sl_no}</td>
                        <td className="p-2 font-medium text-slate-800">{s.site_name}{s.is_office && <span className="ml-1 text-[10px] px-1.5 py-0.5 bg-amber-200 text-amber-800 rounded">Office</span>}</td>
                        <td className="p-2 text-right font-mono">{formatCurrency(s.total_bill_value)}</td>
                        <td className="p-2 text-right font-mono">{formatCurrency(s.non_supplier_cost)}</td>
                        <td className="p-2 text-right font-mono text-orange-700">{formatCurrency(s.other_cost)}</td>
                        <td className={`p-2 text-right font-mono font-semibold ${tnG ? 'text-emerald-600' : tnR ? 'text-red-600' : ''}`}>{formatCurrency(tn)}</td>
                        <td className="p-2 text-right font-mono font-bold">{formatCurrency(tc)}</td>
                        <td className="p-2 text-right font-mono">{formatCurrency(s.gross_received)}</td>
                        <td className="p-2 text-right font-mono text-emerald-700">{formatCurrency(s.income_from_source)}</td>
                        <td className="p-2 text-right font-mono">{formatCurrency(s.cheque_received)}</td>
                        <td className="p-2 text-right font-mono">{formatCurrency(s.retention_money || 0)}</td>
                        <td className="p-2 text-center">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${st >= 0 ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'}`}>
                            {formatCurrency(st)}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="px-4 py-3 bg-slate-50 border-t text-[10px] text-slate-500 space-y-1">
              <p className="font-semibold text-slate-600">Status Calculation Formula:</p>
              <p>If Transfer Net GREEN: Status = (Cheque + Income from Source + Transfer Net) − Total Cost</p>
              <p>If Transfer Net RED: Status = (Cheque + Income from Source) − (Total Cost + |Transfer Net|)</p>
              <p>Total Cost = Payment to Parties + Other Cost (Transfer Net NOT included)</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CompanyReportPage;
