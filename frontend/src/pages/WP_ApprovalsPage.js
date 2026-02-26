import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Loader2, CheckCircle, XCircle, Clock } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_ApprovalsPage = () => {
  const navigate = useNavigate();
  const [approvals, setApprovals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [remarks, setRemarks] = useState({});

  const load = async () => { setLoading(true); try { const r = await api.get('/api/work-programme/approvals?status=pending'); setApprovals(r.data.approvals || []); } catch (Exception) {} finally { setLoading(false); } };
  useEffect(() => { load(); }, []);

  const decide = async (id, status) => {
    await api.post(`/api/work-programme/approvals/${id}/decide`, { status, remarks: remarks[id] || '' });
    toast.success(`Approval ${status}`); load();
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }} data-testid="wp-approvals">
      <div className="flex items-center gap-3"><Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">WP Approvals</h1><p className="text-sm text-slate-500">{approvals.length} pending</p></div></div>
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : approvals.length === 0 ? (
        <div className="glass-card p-12 text-center"><CheckCircle className="w-12 h-12 mx-auto text-emerald-500 mb-2" /><p className="font-bold text-emerald-700">No pending approvals</p></div>
      ) : approvals.map(a => (
        <div key={a.id} className="glass-card p-4 space-y-3">
          <div className="flex items-center justify-between"><div>
            <p className="font-bold text-slate-800 capitalize">{a.entity_type.replace(/_/g, ' ')}</p>
            <p className="text-xs text-slate-500">{a.requested_at?.slice(0, 16).replace('T', ' ')}</p></div>
            <Clock className="w-5 h-5 text-amber-500" /></div>
          {a.reason && <p className="text-sm text-slate-600 bg-slate-50 p-2 rounded">{a.reason}</p>}
          <Textarea value={remarks[a.id] || ''} onChange={e => setRemarks(prev => ({...prev, [a.id]: e.target.value}))} placeholder="Remarks (optional)" rows={2} />
          <div className="flex gap-2"><Button onClick={() => decide(a.id, 'approved')} className="bg-emerald-600 hover:bg-emerald-700"><CheckCircle className="w-4 h-4 mr-1" />Approve</Button>
            <Button variant="outline" onClick={() => decide(a.id, 'rejected')} className="text-red-600 border-red-200"><XCircle className="w-4 h-4 mr-1" />Reject</Button></div>
        </div>
      ))}
    </div>
  );
};
export default WP_ApprovalsPage;
