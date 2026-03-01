import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { billAPI, formatCurrency, formatDate } from '../services/api';
import { useBillTypes } from '../hooks/useMasterTypes';
import { 
  ArrowLeft, Edit, Calendar, MapPin, User, FileText, Link2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import AttachmentManager from '../components/AttachmentManager';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const BillDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [bill, setBill] = useState(null);
  const [loading, setLoading] = useState(true);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadBill(); }, [id]);

  const loadBill = async () => {
    try {
      const res = await billAPI.getBill(id);
      setBill(res.data.bill);
    } catch { toast.error('Failed to load bill'); navigate('/bills'); }
    finally { setLoading(false); }
  };

  // FIX D045: Dynamic bill type labels using hook (fallback to hardcoded)
  const { getLabel: dynBillLabel, getStyle: dynBillStyle } = useBillTypes();
  const getTypeBadge = (t) => ({
    supplier_bill: { style: 'bg-sky-100 text-sky-700', label: 'Supplier Bill' },
    subcontractor_bill: { style: 'bg-pink-100 text-pink-700', label: 'Subcontractor Bill' },
    labour_bill: { style: 'bg-emerald-100 text-emerald-700', label: 'Labour Bill' },
    staff_claim: { style: 'bg-yellow-100 text-yellow-700', label: 'Staff Claim' },
    office_expense: { style: 'bg-slate-100 text-slate-700', label: 'Office Expense' },
    site_transfer_bill: { style: 'bg-orange-100 text-orange-700', label: 'Site Transfer' },
  }[t] || { style: dynBillStyle(t), label: dynBillLabel(t) });

  if (loading) return <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;
  if (!bill) return null;

  const typeInfo = getTypeBadge(bill.bill_type);

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#fce7f3 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => navigate('/bills')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-800" data-testid="bill-no">{bill.bill_no}</h1>
            <div className="flex items-center gap-3 mt-1">
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${typeInfo.style}`}>{typeInfo.label}</span>
              <span className={bill.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>{bill.checked_status}</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <AttachmentHeartBadge entityType="bill" entityId={id} count={(bill.attachments || []).length} size="md" />
          {hasPermission('bill_edit') && (
            <Button variant="outline" onClick={() => navigate(`/bills/${id}/edit`)} data-testid="edit-bill-btn"><Edit className="w-4 h-4 mr-2" />Edit</Button>
          )}
        </div>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Calendar className="w-4 h-4" />Bill Date</div><p className="font-semibold text-slate-800">{formatDate(bill.bill_date)}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><MapPin className="w-4 h-4" />Site</div><p className="font-semibold text-slate-800">{bill.site_name || '-'}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><User className="w-4 h-4" />Party</div><p className="font-semibold text-slate-800">{bill.party_name || '-'}</p><p className="text-xs text-slate-500 capitalize">{(bill.party_type || '').replace('_', ' ')}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Calendar className="w-4 h-4" />Due Date</div><p className="font-semibold text-slate-800">{bill.due_date ? formatDate(bill.due_date) : 'Not set'}</p></div>
      </div>

      {bill.source_challan_id && (
        <div className="glass-card p-4 border-l-4 border-sky-400 bg-sky-50/50">
          <div className="flex items-center gap-3">
            <Link2 className="w-5 h-5 text-sky-600" />
            <div>
              <p className="text-sm text-slate-500">Converted from Challan</p>
              <button className="font-semibold text-sky-600 hover:underline" onClick={() => navigate(`/challans/${bill.source_challan_id}`)}>{bill.source_challan_no || bill.source_challan_id}</button>
            </div>
          </div>
        </div>
      )}

      {bill.document_type === 'site_to_site' && (
        <div className="glass-card p-4 border-l-4 border-orange-400 bg-orange-50/50">
          <div className="flex items-center gap-3">
            <MapPin className="w-5 h-5 text-orange-600" />
            <div>
              <p className="text-sm text-slate-500">Site-to-Site Transfer</p>
              <p className="font-semibold text-slate-800">From: {bill.source_site_name || bill.source_site_id || 'Source'} → To: {bill.destination_site_name || bill.site_name || 'Destination'}</p>
              {bill.transfer_id && <button className="text-sm text-orange-600 hover:underline mt-1" onClick={() => navigate(`/site-transfers/${bill.transfer_id}`)}>View Transfer Details</button>}
            </div>
          </div>
        </div>
      )}

      {/* Line Items */}
      <div className="glass-card overflow-hidden">
        <div className="p-4 border-b border-slate-100"><h2 className="text-lg font-semibold text-slate-800">Line Items</h2></div>
        <div className="overflow-x-auto">
          <table className="w-full table-glossy">
            <thead><tr><th>#</th><th>Item</th><th>Unit</th><th className="text-right">Qty</th><th className="text-right">Rate</th><th className="text-right">Amount</th><th className="text-right">Tax %</th><th className="text-right">Tax</th><th className="text-right">Total</th></tr></thead>
            <tbody>
              {(bill.line_items || []).map((item, i) => (
                <tr key={i}>
                  <td className="text-slate-500">{i + 1}</td>
                  <td className="font-medium text-slate-800">{item.item_name}</td>
                  <td>{item.unit || '-'}</td>
                  <td className="text-right">{item.quantity}</td>
                  <td className="text-right">{formatCurrency(item.rate)}</td>
                  <td className="text-right">{formatCurrency(item.amount)}</td>
                  <td className="text-right">{item.tax_percent || 0}%</td>
                  <td className="text-right">{formatCurrency(item.tax_amount || 0)}</td>
                  <td className="text-right font-medium">{formatCurrency(item.total_amount || item.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="p-4 bg-slate-50 border-t border-slate-100">
          <div className="flex justify-end">
            <div className="w-72 space-y-1.5">
              <div className="flex justify-between text-sm"><span className="text-slate-500">Subtotal</span><span className="font-medium">{formatCurrency(bill.subtotal || bill.total_amount)}</span></div>
              {bill.discount_amount > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Discount {bill.discount_type === 'percent' ? `(${bill.discount_value}%)` : '(Flat)'}</span><span className="font-medium text-red-600">-{formatCurrency(bill.discount_amount)}</span></div>}
              {bill.transport_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Transport/Freight</span><span className="font-medium">+{formatCurrency(bill.transport_charge)}</span></div>}
              {bill.labour_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Labour Charges</span><span className="font-medium">+{formatCurrency(bill.labour_charge)}</span></div>}
              {bill.other_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Other Charges</span><span className="font-medium">+{formatCurrency(bill.other_charge)}</span></div>}
              {(bill.gst_amount > 0 || bill.tax_amount > 0) && <div className="flex justify-between text-sm"><span className="text-slate-500">GST/Tax {bill.gst_percent ? `(${bill.gst_percent}%)` : ''}</span><span className="font-medium">+{formatCurrency(bill.gst_amount || bill.tax_amount)}</span></div>}
              <div className="flex justify-between text-lg font-bold pt-2 border-t border-slate-200"><span>Grand Total</span><span className="text-pink-600" data-testid="bill-total">{formatCurrency(bill.grand_total || bill.total_amount)}</span></div>
            </div>
          </div>
        </div>
      </div>

      {bill.remarks && (
        <div className="glass-card p-6"><h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Remarks</h3><p className="text-slate-700">{bill.remarks}</p></div>
      )}
      <AttachmentManager module="bills" entityId={id} attachments={bill.attachments || []} onUpdate={loadBill} />

      <div className="glass-card p-4 text-sm text-slate-500"><p>Created: {formatDate(bill.created_at)}</p></div>
      </div>
    </div>
  );
};

export default BillDetailPage;
