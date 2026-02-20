import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { siteTransferAPI, formatCurrency, formatDate } from '../services/api';
import {
  ArrowLeft, ArrowLeftRight, Loader2, CheckCircle2, Truck,
  Package, Clock, Lock, AlertTriangle
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import axios from 'axios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const steps = [
  { key: 'requested', label: 'Requested', icon: Clock, color: 'text-amber-600' },
  { key: 'approved', label: 'Approved', icon: CheckCircle2, color: 'text-blue-600' },
  { key: 'dispatched', label: 'Dispatched', icon: Truck, color: 'text-orange-600' },
  { key: 'received', label: 'Received', icon: Package, color: 'text-emerald-600' },
  { key: 'closed', label: 'Closed', icon: Lock, color: 'text-slate-600' },
];

const SiteTransferDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [transfer, setTransfer] = useState(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await siteTransferAPI.get(id);
      setTransfer(res.data.transfer);
    } catch { toast.error('Failed to load transfer'); navigate('/site-transfers'); }
    finally { setLoading(false); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [id]);

  const doAction = async (action, label) => {
    setActing(true);
    try {
      const fn = { approve: siteTransferAPI.approve, dispatch: siteTransferAPI.dispatch, receive: siteTransferAPI.receive, close: siteTransferAPI.close }[action];
      const res = await fn(id);
      toast.success(res.data.message || `${label} successful`);
      load();
    } catch (err) { toast.error(err.response?.data?.detail || `Failed to ${action}`); }
    finally { setActing(false); }
  };

  const doQuickComplete = async () => {
    if (!window.confirm('Quick-Complete will dispatch, receive, create bill, and close this transfer in one step. Continue?')) return;
    setActing(true);
    try {
      const res = await axios.post(`${process.env.REACT_APP_BACKEND_URL}/api/site-transfers/${id}/quick-complete`, {}, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      toast.success(res.data.message || 'Transfer completed!');
      load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Quick-complete failed'); }
    finally { setActing(false); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>;
  if (!transfer) return null;

  const currentIdx = steps.findIndex(s => s.key === transfer.status);

  const nextAction = {
    requested: { action: 'approve', label: 'Approve Transfer', color: 'bg-blue-600 hover:bg-blue-700' },
    approved: { action: 'dispatch', label: 'Dispatch (Stock Out)', color: 'bg-orange-600 hover:bg-orange-700' },
    dispatched: { action: 'receive', label: 'Receive (Stock In)', color: 'bg-emerald-600 hover:bg-emerald-700' },
    received: { action: 'close', label: 'Close Transfer', color: 'bg-slate-700 hover:bg-slate-800' },
  }[transfer.status];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#ccfbf1 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6"> data-testid="site-transfer-detail">
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/site-transfers')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn">
            <ArrowLeft className="w-5 h-5 text-slate-600" />
          </button>
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600">
            <ArrowLeftRight className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">{transfer.transfer_no}</h1>
            <p className="text-sm text-slate-500">{formatDate(transfer.transfer_date)}</p>
          </div>
        </div>
        <div className="flex gap-2">
          {(transfer.status === 'requested' || transfer.status === 'approved') && (
            <Button onClick={doQuickComplete} disabled={acting} className="bg-teal-600 hover:bg-teal-700" data-testid="quick-complete-btn">
              {acting ? <Loader2 className="w-4 h-4 mr-1 animate-spin" /> : <CheckCircle2 className="w-4 h-4 mr-1" />}
              Quick Complete (2-Step)
            </Button>
          )}
          {nextAction && (
            <Button onClick={() => doAction(nextAction.action, nextAction.label)} disabled={acting} className={nextAction.color} data-testid="next-action-btn">
              {acting ? <Loader2 className="w-4 h-4 mr-1 animate-spin" /> : null}
              {nextAction.label}
            </Button>
          )}
        </div>
      </div>

      {/* Status Timeline */}
      <div className="bg-white border border-slate-200 rounded-xl p-6" data-testid="status-timeline">
        <div className="flex items-center justify-between">
          {steps.map((step, idx) => {
            const done = idx <= currentIdx;
            const Icon = step.icon;
            return (
              <React.Fragment key={step.key}>
                <div className="flex flex-col items-center gap-1.5">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${done ? 'bg-teal-100' : 'bg-slate-100'}`}>
                    <Icon className={`w-5 h-5 ${done ? step.color : 'text-slate-400'}`} />
                  </div>
                  <span className={`text-xs font-medium ${done ? 'text-slate-800' : 'text-slate-400'}`}>{step.label}</span>
                </div>
                {idx < steps.length - 1 && (
                  <div className={`flex-1 h-0.5 mx-2 ${idx < currentIdx ? 'bg-teal-400' : 'bg-slate-200'}`} />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Transfer Info */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-6">
          <h3 className="font-semibold text-slate-700 mb-3">Source</h3>
          <p className="text-lg font-bold text-slate-900" data-testid="source-site">{transfer.source_site_name}</p>
          {transfer.dispatched_at && <p className="text-xs text-slate-500 mt-1">Dispatched: {formatDate(transfer.dispatched_at)}</p>}
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-6">
          <h3 className="font-semibold text-slate-700 mb-3">Destination</h3>
          <p className="text-lg font-bold text-slate-900" data-testid="dest-site">{transfer.destination_site_name}</p>
          {transfer.received_at && <p className="text-xs text-slate-500 mt-1">Received: {formatDate(transfer.received_at)}</p>}
        </div>
      </div>

      {/* Meta Info */}
      <div className="bg-white border border-slate-200 rounded-xl p-6">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
          <div><span className="text-slate-500 block text-xs">Vehicle</span><span className="font-medium text-slate-800">{transfer.vehicle_no || '-'}</span></div>
          <div><span className="text-slate-500 block text-xs">Challan</span><span className="font-medium text-slate-800">{transfer.challan_id ? 'Created' : 'Pending'}</span></div>
          <div><span className="text-slate-500 block text-xs">Bill</span><span className="font-medium text-slate-800">{transfer.bill_id ? 'Created' : 'Pending'}</span></div>
          <div><span className="text-slate-500 block text-xs">Remarks</span><span className="font-medium text-slate-800">{transfer.remarks || '-'}</span></div>
        </div>
      </div>

      {/* Line Items */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-200">
          <h3 className="font-semibold text-slate-700">Line Items ({(transfer.line_items || []).length})</h3>
        </div>
        <table className="w-full text-sm" data-testid="line-items-table">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50">
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">#</th>
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">Item</th>
              <th className="text-left py-2.5 px-4 text-xs font-semibold text-slate-500">Unit</th>
              <th className="text-right py-2.5 px-4 text-xs font-semibold text-slate-500">Qty</th>
              <th className="text-right py-2.5 px-4 text-xs font-semibold text-slate-500">Rate</th>
              <th className="text-right py-2.5 px-4 text-xs font-semibold text-slate-500">Amount</th>
            </tr>
          </thead>
          <tbody>
            {(transfer.line_items || []).map((li, i) => (
              <tr key={i} className="border-b border-slate-100">
                <td className="py-2.5 px-4 text-slate-400">{i + 1}</td>
                <td className="py-2.5 px-4 font-medium text-slate-800">{li.item_name}</td>
                <td className="py-2.5 px-4 text-slate-600">{li.unit}</td>
                <td className="py-2.5 px-4 text-right text-slate-700">{li.quantity}</td>
                <td className="py-2.5 px-4 text-right text-slate-700">{formatCurrency(li.rate)}</td>
                <td className="py-2.5 px-4 text-right font-semibold text-slate-900">{formatCurrency(li.amount)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="bg-slate-50">
              <td colSpan={5} className="py-3 px-4 text-right font-semibold text-slate-700">Total</td>
              <td className="py-3 px-4 text-right font-bold text-lg text-slate-900" data-testid="total-amount">{formatCurrency(transfer.total_amount)}</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
      </div>
    </div>
  );
};

export default SiteTransferDetailPage;
