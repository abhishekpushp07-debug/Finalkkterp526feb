import React, { useState, useEffect } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { billAPI, formatDate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import { isSettlementParty } from '../components/ledger/settlementParty';
import { useBillTypes } from '../hooks/useMasterTypes';
import { ArrowLeft, Edit, Calendar, MapPin, User, Link2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { BillLineItems } from '../components/BillLineItems';
import { SupplierSettlementPanel } from '../components/SupplierSettlementPanel';
import { BillLiabilityPanel } from '../components/BillLiabilityPanel';
import { ChallanRefsTable } from '../components/entry/ChallanNumbers';
import { SourceChallanDialog } from '../components/entry/SourceChallanDialog';
import { RegisterRefsCard } from '../components/labour/RegisterRefsCard';
import { ScBillFacts } from '../components/labour/subcontract/ScBillFacts';
import { InvoiceGroupCard } from '../components/bills/InvoiceGroupCard';
import { PartyBankCard } from '../components/parties/PartyBankAccounts';
import { ChargeGstNote } from '../components/entry/PricingParts';
import { CheckStatusBadge, RejectedNote } from '../components/checking/CheckStatusBadge';
import { CheckHere } from '../components/checking/CheckHere';
import { goBack } from '../hooks/useListState';
import { BillSourceCard, billSourceUrl } from '../components/trips/BillSourceCard';

const BillDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [bill, setBill] = useState(null);
  const [loading, setLoading] = useState(true);
  const [challanOpen, setChallanOpen] = useState(false);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadBill(); }, [id]);

  const loadBill = async () => {
    try {
      setBill((await billAPI.getBill(id)).data.bill);
    } catch { toast.error('Failed to load bill'); navigate('/bills'); }
    finally { setLoading(false); }
  };

  const { getLabel: dynBillLabel, getStyle: dynBillStyle } = useBillTypes();   // FIX D045: dynamic bill type labels (fallback to hardcoded)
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
    <div className="min-h-screen min-w-0" data-testid="bill-detail-page" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#fce7f3 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl min-w-0 mx-auto px-3 sm:px-4 py-6">
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => goBack(navigate, '/bills')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-800 break-all" data-testid="bill-no">{bill.bill_no}</h1>
            {bill.supplier_invoice_no && <p className="text-sm text-slate-600 break-all" data-testid="bill-supplier-invoice-no">Supplier invoice no: <b className="text-slate-800">{bill.supplier_invoice_no}</b></p>}
            <div className="flex items-center gap-3 mt-1">
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${typeInfo.style}`}>{typeInfo.label}</span>
              <CheckHere module="bills" entry={bill} testId="bill-check-status" onDone={loadBill}><CheckStatusBadge status={bill.checked_status} testId="bill-check-status" /></CheckHere>
            </div>
            <RejectedNote status={bill.checked_status} testId="bill-rejected-note" fix={bill.subcontract_bill ? 'Labour Register → Subcontract mein "Bill badlo" se' : undefined} />
          </div>
        </div>
        <div className="flex items-center gap-2">
          {hasPermission('bill_create') && bill.document_type !== 'site_to_site' && bill.bill_type !== 'site_transfer_bill' && !bill.register_entry_ids?.length && !bill.deal_part_id && !bill.subcontract_bill && !bill.trip_entry_ids?.length && !bill.kiraya_entry_ids?.length && !billSourceUrl(bill) && <Button variant="outline" onClick={() => navigate(`/bills/new?adjustment_of=${id}`)} data-testid="bill-linked-adjustment-button">Linked adjustment</Button>}
          <AttachmentHeartBadge entityType="bill" entityId={id} count={(bill.attachments || []).length} size="md" />
          {hasPermission('bill_edit') && !bill.subcontract_bill && (
            <Button variant="outline" onClick={() => navigate(billSourceUrl(bill) || `/bills/${id}/edit`)} data-testid="edit-bill-btn"><Edit className="w-4 h-4 mr-2" />Edit</Button>
          )}
        </div>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Calendar className="w-4 h-4" />Bill Date</div><p className="font-semibold text-slate-800">{formatDate(bill.bill_date)}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><MapPin className="w-4 h-4" />Site</div><p className="font-semibold text-slate-800">{bill.site_name || '-'}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><User className="w-4 h-4" />Party</div><p className="font-semibold text-slate-800">{bill.party_name || '-'}</p><p className="text-xs text-slate-500 capitalize">{(bill.party_type || '').replaceAll('_', ' ')}</p></div>
        <div className="glass-card p-4"><div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Calendar className="w-4 h-4" />Due Date</div><p className="font-semibold text-slate-800">{bill.due_date ? formatDate(bill.due_date) : 'Not set'}</p></div>
      </div>

      {(bill.party_bank || bill.pay_from_bank_name) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4" data-testid="bill-bank-cards">
          <PartyBankCard bank={bill.party_bank} title="Party ka account (payment yahan jayega)" testId="bill-party-bank" />
          {bill.pay_from_bank_name && (
            <div className="glass-card p-4" data-testid="bill-pay-from">
              <div className="mb-1 text-sm text-slate-500">Company ka account (payment yahan se hoga)</div>
              <p className="break-words font-semibold text-slate-800" data-testid="bill-pay-from-name">{bill.pay_from_bank_name}</p>
            </div>
          )}
        </div>
      )}

      {bill.source_challan_id && (
        <div className="glass-card p-4 border-l-4 border-sky-400 bg-sky-50/50">
          <div className="flex items-center gap-3">
            <Link2 className="w-5 h-5 text-sky-600" />
            <div>
              <p className="text-sm text-slate-500">Converted from Challan</p>
              <button data-testid="bill-source-challan" className="font-semibold text-sky-600 hover:underline break-all text-left" onClick={() => (hasPermission('challan_view') ? navigate(`/challans/${bill.source_challan_id}`) : setChallanOpen(true))}>{bill.source_challan_no || bill.source_challan_id}</button>
              {challanOpen && <SourceChallanDialog billId={id} onClose={() => setChallanOpen(false)} />}
            </div>
          </div>
        </div>
      )}
      {bill.challan_refs?.length > 0 && (
        <div className="glass-card p-4" data-testid="bill-challans-card">
          <h2 className="text-base font-semibold text-slate-800">Challans</h2>
          <ChallanRefsTable refs={bill.challan_refs} testId="bill-challan-refs" />
        </div>
      )}
      {bill.register_refs?.length > 0 && <RegisterRefsCard refs={bill.register_refs} />}
      {bill.trip_refs?.length > 0 && <RegisterRefsCard refs={bill.trip_refs} title="Trip Register trips" path="/trip-register" testId="bill-trip-refs" />}
      {bill.kiraya_refs?.length > 0 && <RegisterRefsCard refs={bill.kiraya_refs} title="Kiraya Register entries" path="/kiraya-register" testId="bill-kiraya-refs" />}
      <ScBillFacts bill={bill} />
      <BillSourceCard bill={bill} />
      {bill.deal_part_id && (
        <div className="glass-card border-l-4 border-indigo-400 bg-indigo-50/40 p-4" data-testid="bill-kist-card">
          <h2 className="text-base font-semibold text-slate-800">Fixed deal ki kist · Hissa: {bill.deal_part_name}</h2>
          <p className="mt-1 text-xs text-slate-600">Yeh bill Labour Register ke deal ke Fixed hisse ki kist hai. Iski line aur rakam deal se aati hai; yahan badalti nahi. <Link to="/labour-register?tab=deals" className="font-semibold text-indigo-800 hover:underline" data-testid="bill-kist-deals-link">Deals dekho</Link></p>
        </div>
      )}
      {bill.invoice_group_id && <InvoiceGroupCard groupId={bill.invoice_group_id} billId={bill.id} />}
      {bill.adjustment_of_bill_id && <button className="text-sm font-medium text-teal-700 underline" data-testid="bill-adjustment-source-link" onClick={() => navigate(`/bills/${bill.adjustment_of_bill_id}`)}>Original invoice · {bill.adjustment_of_bill_id}</button>}
      {bill.adjustment_ids?.length > 0 && <div className="space-y-2 border-y border-slate-200 py-4" data-testid="bill-adjustment-links"><h2 className="text-base font-semibold">Linked adjustments</h2>{bill.adjustment_ids.map((linkedId, index) => <button key={linkedId} data-testid={`bill-adjustment-link-${index}`} className="block text-sm text-teal-700 underline" onClick={() => navigate(`/bills/${linkedId}`)}>Adjustment {index + 1}</button>)}</div>}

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
        <BillLineItems items={bill.line_items || []} />
        <div className="p-4 bg-slate-50 border-t border-slate-100">
          <div className="flex justify-end">
            <div className="w-full sm:w-72 min-w-0 space-y-1.5">
              <div className="flex justify-between text-sm"><span className="text-slate-500">Subtotal</span><span className="font-medium">{formatCurrency(bill.subtotal || bill.total_amount)}</span></div>
              {bill.discount_amount > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Discount {bill.discount_type === 'percent' ? `(${bill.discount_value}%)` : '(Flat)'}</span><span className="font-medium text-red-600">-{formatCurrency(bill.discount_amount)}</span></div>}
              {bill.transport_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Transport/Freight</span><span className="font-medium">+{formatCurrency(bill.transport_charge)}</span></div>}
              {bill.labour_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Labour Charges</span><span className="font-medium">+{formatCurrency(bill.labour_charge)}</span></div>}
              {bill.other_charge > 0 && <div className="flex justify-between text-sm"><span className="text-slate-500">Other Charges</span><span className="font-medium">+{formatCurrency(bill.other_charge)}</span></div>}
              {(bill.gst_amount > 0 || bill.tax_amount > 0) && <div className="flex justify-between text-sm"><span className="text-slate-500">GST/Tax {bill.gst_percent ? `(${bill.gst_percent}%)` : ''}</span><span className="font-medium">+{formatCurrency(bill.gst_amount || bill.tax_amount)}</span></div>}
              <ChargeGstNote doc={bill} testId="bill-charge-gst" />
              <div className="flex flex-wrap gap-2 justify-between text-lg font-bold pt-2 border-t border-slate-200"><span>Grand Total</span><span className="text-pink-600" data-testid="bill-total">{formatCurrency(bill.grand_total ?? bill.total_amount)}</span></div>
            </div>
          </div>
        </div>
      </div>

      {bill.remarks && (
        <div className="glass-card p-6"><h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Remarks</h3><p className="text-slate-700 break-all" data-testid="bill-remarks">{bill.remarks}</p></div>
      )}
      <EntryDocuments module="bills" entityId={id} onChange={loadBill} />
      {isSettlementParty(bill.party_type) && <>
        <BillLiabilityPanel bill={bill} onUpdated={loadBill} />
        <SupplierSettlementPanel partyId={bill.party_id} siteId={bill.site_id} />
      </>}

      <div className="glass-card p-4 text-sm text-slate-500"><p>Created: {formatDate(bill.created_at)}</p></div>
      </div>
    </div>
  );
};

export default BillDetailPage;
