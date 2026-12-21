import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { challanAPI, formatCurrency, formatDate, formatRate } from '../services/api';
import { ArrowLeft, FileText, CheckCircle, ArrowRightCircle, Edit, MapPin, Truck, User, Calendar, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { ChallanConversionDialog } from '../components/ChallanConversionDialog';
import { ChargeGstNote } from '../components/entry/PricingParts';
import { CheckStatusBadge, RejectedNote } from '../components/checking/CheckStatusBadge';
import { CheckHere } from '../components/checking/CheckHere';
import { goBack } from '../hooks/useListState';

const ChallanDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [challan, setChallan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [conversionOpen, setConversionOpen] = useState(false);
  const [approving, setApproving] = useState(false);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadChallan(); }, [id]);

  const loadChallan = async () => {
    try {
      setChallan((await challanAPI.getChallan(id)).data.challan);
    } catch { toast.error('Failed to load challan'); navigate('/challans'); }
    finally { setLoading(false); }
  };

  const handleApprove = async () => {
    setApproving(true);
    try {
      await challanAPI.approveChallan(id);
      toast.success('Challan approved'); loadChallan();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to approve'); }
    finally { setApproving(false); }
  };

  const getStatusStyle = (s) => ({
    draft: 'bg-slate-100 text-slate-700', submitted: 'bg-yellow-100 text-yellow-700',
    office_edited: 'bg-blue-100 text-blue-700', approved: 'bg-emerald-100 text-emerald-700',
    converted: 'bg-sky-100 text-sky-700', rejected: 'bg-red-100 text-red-700'
  }[s] || 'bg-slate-100 text-slate-700');

  if (loading) return <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;
  if (!challan) return null;

  return (
    <div className="-m-3 lg:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#eff6ff 0%,#dbeafe 50%,#f8fafc 100%)' }}>
      {conversionOpen && <ChallanConversionDialog challan={challan} onClose={() => setConversionOpen(false)} onConverted={loadChallan} />}
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => goBack(navigate, '/challans')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-800" data-testid="challan-no">{challan.challan_no}</h1>
            <div className="flex items-center gap-3 mt-1">
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusStyle(challan.status)}`}>{challan.status}</span>
              <CheckHere module="challans" entry={challan} testId="challan-check-status" onDone={loadChallan}><CheckStatusBadge status={challan.checked_status} testId="challan-check-status" /></CheckHere>
            </div>
            <RejectedNote status={challan.checked_status} testId="challan-rejected-note" />
          </div>
        </div>
        <div className="flex items-center gap-2">
          <AttachmentHeartBadge entityType="challan" entityId={id} count={(challan.attachments || []).length} size="md" />
          {hasPermission('challan_edit') && challan.status !== 'converted' && (
            <Button variant="outline" onClick={() => navigate(`/challans/${id}/edit`)} data-testid="edit-challan-btn"><Edit className="w-4 h-4 mr-2" />Edit</Button>
          )}
          {hasPermission('challan_approve') && ['submitted', 'office_edited'].includes(challan.status) && (
            <Button className="bg-emerald-500 hover:bg-emerald-600 text-white" onClick={handleApprove} disabled={approving} data-testid="approve-challan-btn">
              {approving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><CheckCircle className="w-4 h-4 mr-2" />Approve</>}
            </Button>
          )}
          {hasPermission('challan_convert') && ['approved', 'partially_invoiced'].includes(challan.status) && challan.checked_status !== 'rejected' && (
            <Button className="btn-glossy-primary" onClick={() => setConversionOpen(true)} data-testid="convert-challan-btn">
              <ArrowRightCircle className="w-4 h-4 mr-2" />Convert to Bill
            </Button>
          )}
        </div>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><FileText className="w-4 h-4" />Company Challan No</div><p className="font-semibold text-slate-800 break-all" data-testid="challan-company-no">{challan.company_challan_no || '—'}</p><p className="text-xs text-slate-500">Supplier ke kaagaz par likha number</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><FileText className="w-4 h-4" />System Challan No</div><p className="font-semibold text-slate-800 font-mono" data-testid="challan-system-no">{challan.challan_no}</p><p className="text-xs text-slate-500">System ka apna number</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Calendar className="w-4 h-4" />Date</div><p className="font-semibold text-slate-800">{formatDate(challan.challan_date)}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><MapPin className="w-4 h-4" />Site</div><p className="font-semibold text-slate-800">{challan.site_name || '-'}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><User className="w-4 h-4" />Party</div><p className="font-semibold text-slate-800">{challan.party_name || '-'}</p><p className="text-xs text-slate-500 capitalize">{(challan.party_type || '').replace('_', ' ')}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Truck className="w-4 h-4" />Vehicle No</div><p className="font-semibold text-slate-800 break-all" data-testid="challan-vehicle-no">{challan.vehicle_no || '—'}</p></div>
      </div>

      {/* Line Items */}
      <div className="glass-card overflow-hidden">
        <div className="p-4 border-b border-slate-100"><h2 className="text-lg font-semibold text-slate-800">Line Items</h2></div>
        <div className="overflow-x-auto">
          <table className="w-full table-glossy">
            <thead><tr><th>#</th><th>Item</th><th>Unit</th><th className="text-right">Qty</th><th className="text-right">Rate</th><th className="text-right">Amount</th><th>Remarks</th></tr></thead>
            <tbody>
              {(challan.line_items || []).map((item, i) => (
                <tr key={i}>
                  <td className="text-slate-500">{i + 1}</td>
                  <td className="font-medium text-slate-800">{item.item_name}</td>
                  <td>{item.unit}</td>
                  <td className="text-right">{item.quantity}</td>
                  <td className="text-right" data-testid={`challan-line-rate-${i}`}>{formatRate(item.rate)}</td>
                  <td className="text-right font-medium">{formatCurrency(item.amount)}</td>
                  <td className="text-sm text-slate-500">{item.remarks || '-'}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="bg-slate-50"><td colSpan="5" className="text-right font-bold text-slate-700">Subtotal</td><td className="text-right font-bold text-slate-700">{formatCurrency(challan.total_amount)}</td><td></td></tr>
            </tfoot>
          </table>
        </div>
        <div className="p-4 bg-slate-50 border-t border-slate-100">
          <div className="flex justify-end">
            <div className="w-72 space-y-1.5">
              {challan.discount_amount > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Discount {challan.discount_type === 'percent' ? `(${challan.discount_value}%)` : '(Flat)'}</span><span className="font-medium text-red-600">-{formatCurrency(challan.discount_amount)}</span></div>}
              {challan.transport_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Transport/Freight</span><span className="font-medium">+{formatCurrency(challan.transport_charge)}</span></div>}
              {challan.labour_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Labour Charges</span><span className="font-medium">+{formatCurrency(challan.labour_charge)}</span></div>}
              {challan.other_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Other Charges</span><span className="font-medium">+{formatCurrency(challan.other_charge)}</span></div>}
              {(challan.gst_amount > 0) && <div className="flex justify-between text-sm"><span className="text-slate-500">GST {challan.gst_percent ? `(${challan.gst_percent}%)` : ''}</span><span className="font-medium">+{formatCurrency(challan.gst_amount)}</span></div>}
              <ChargeGstNote doc={challan} testId="challan-charge-gst" />
              <div className="flex justify-between text-lg font-bold pt-2 border-t border-slate-200"><span>Grand Total</span><span className="text-pink-600" data-testid="challan-total">{formatCurrency(challan.grand_total ?? challan.total_amount ?? 0)}</span></div>
            </div>
          </div>
        </div>
      </div>

      {/* Remarks & Meta */}
      {challan.remarks && (
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Remarks</h3>
          <p className="text-slate-700">{challan.remarks}</p>
        </div>
      )}

      {challan.bill_ids?.length > 0 && <section className="space-y-3 border-y border-slate-200 py-4" data-testid="receipt-invoice-links"><h2 className="text-base font-semibold">Invoices against this receipt</h2><div className="flex flex-wrap gap-3">{challan.bill_ids.map((billId, index) => <Button key={billId} variant="outline" data-testid={`receipt-invoice-${index}`} onClick={() => navigate(`/bills/${billId}`)}>Invoice {index + 1}</Button>)}</div></section>}
      <EntryDocuments module="challans" entityId={id} onChange={loadChallan} />

      <div className="glass-card p-4 text-sm text-slate-500">
        <p>Created: {formatDate(challan.created_at)} {challan.project_name && `| Project: ${challan.project_name}`}</p>
      </div>
      </div>
    </div>
  );
};

export default ChallanDetailPage;
