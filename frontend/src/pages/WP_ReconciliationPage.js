import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Loader2, CheckCircle, AlertTriangle, XCircle } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { Textarea } from '../components/ui/textarea';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_ReconciliationPage = () => {
  const { siteId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [month, setMonth] = useState('');
  const [showReconcile, setShowReconcile] = useState(null);
  const [reason, setReason] = useState('');

  const load = async () => {
    setLoading(true);
    try { const r = await api.get(`/api/work-programme/sites/${siteId}/reconciliation${month ? `?month_label=${month}` : ''}`); setData(r.data); }
    catch (Exception) { toast.error('Failed'); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [siteId, month]);

  const reconcile = async () => {
    await api.post(`/api/work-programme/achieved/${showReconcile}/reconcile`, { reason, notes: '' });
    toast.success('Reconciled'); setShowReconcile(null); setReason(''); load();
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }} data-testid="wp-reconciliation">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">Reconciliation</h1><p className="text-sm text-slate-500">Match achieved materials to inventory</p></div>
        <Input type="month" value={month} onChange={e => setMonth(e.target.value)} className="w-40 ml-auto" placeholder="Filter month" />
      </div>
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : data && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500">Total Items</p><p className="text-2xl font-bold">{data.total_items}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500">Reconciled</p><p className="text-2xl font-bold text-emerald-600">{data.reconciled}</p></div>
            <div className="glass-card p-4 text-center"><p className="text-xs text-slate-500">Unreconciled</p><p className="text-2xl font-bold text-amber-600">{data.unreconciled}</p></div>
            <div className="glass-card p-4 text-center border-2 border-violet-200"><p className="text-xs text-slate-500">% Done</p><p className="text-2xl font-bold text-violet-600">{data.percent_reconciled}%</p></div>
          </div>
          {data.unreconciled_items?.length > 0 && (
            <div className="glass-card overflow-hidden">
              <div className="p-4 border-b"><h3 className="font-bold">Unreconciled Items</h3></div>
              <table className="w-full text-sm">
                <thead className="bg-slate-50"><tr><th className="p-2 text-left">Item</th><th className="p-2 text-right">Achieved</th><th className="p-2 text-right">Variance %</th><th className="p-2">Status</th><th className="p-2"></th></tr></thead>
                <tbody>{data.unreconciled_items.map(a => (
                  <tr key={a.id} className="border-b border-slate-50">
                    <td className="p-2 font-medium">{a.item_name}</td>
                    <td className="p-2 text-right">{a.achieved_qty} {a.unit}</td>
                    <td className={`p-2 text-right font-bold ${Math.abs(a.variance_pct) > 5 ? 'text-red-600' : 'text-slate-600'}`}>{a.variance_pct}%</td>
                    <td className="p-2">{Math.abs(a.variance_pct) > 5 ? <AlertTriangle className="w-4 h-4 text-amber-500" /> : <CheckCircle className="w-4 h-4 text-emerald-500" />}</td>
                    <td className="p-2"><Button size="sm" variant="outline" onClick={() => setShowReconcile(a.id)}>Reconcile</Button></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
          {data.unreconciled_items?.length === 0 && data.total_items > 0 && (
            <div className="glass-card p-8 text-center"><CheckCircle className="w-12 h-12 mx-auto text-emerald-500 mb-2" /><p className="font-bold text-emerald-700">All items reconciled!</p></div>
          )}
        </>
      )}
      <Dialog open={!!showReconcile} onOpenChange={() => setShowReconcile(null)}>
        <DialogContent><DialogHeader><DialogTitle>Reconcile Item</DialogTitle></DialogHeader>
          <Textarea value={reason} onChange={e => setReason(e.target.value)} placeholder="Reason for variance (waste, theft, error, approved)" rows={3} />
          <DialogFooter><Button variant="outline" onClick={() => setShowReconcile(null)}>Cancel</Button><Button onClick={reconcile} disabled={!reason}>Reconcile</Button></DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};
export default WP_ReconciliationPage;
