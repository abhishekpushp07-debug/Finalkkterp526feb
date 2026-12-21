import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { paymentAPI, formatDate } from '../services/api';
import { formatLedgerMoney as formatCurrency } from '../components/ledger/ledgerFormat';
import { isSettlementParty } from '../components/ledger/settlementParty';
import { ArrowLeft, Edit, MapPin, User, Calendar, Landmark, Banknote, Loader2, FileText, Undo2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { SupplierSettlementPanel } from '../components/SupplierSettlementPanel';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { CashWalletCard } from '../components/wallet/CashWalletCard';
import { PartyBankCard } from '../components/parties/PartyBankAccounts';
import { CancelPaymentDialog } from '../components/wallet/CancelPaymentDialog';
import { PaymentCancelState } from '../components/wallet/PaymentCancelState';
import { usePaymentTypes } from '../hooks/useMasterTypes';
import { TdsPartsCard } from '../components/payments/TdsPartsCard';
import { TdsChip, kindOf } from '../components/payments/TdsChip';
import { purposeText } from '../components/payments/PaymentPurposePick';
import { CheckStatusBadge, RejectedNote } from '../components/checking/CheckStatusBadge';
import { CheckHere } from '../components/checking/CheckHere';
import { goBack } from '../hooks/useListState';
import { taxPeriodLabel } from '../components/tax/taxPeriod';

const PaymentDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [payment, setPayment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [cancelOpen, setCancelOpen] = useState(false);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadPayment(); }, [id]);

  const loadPayment = async () => {
    try {
      const res = await paymentAPI.getPayment(id);
      setPayment(res.data.payment);
    } catch { 
      toast.error('Failed to load payment'); 
      navigate('/payments'); 
    }
    finally { setLoading(false); }
  };

  const { getLabel: paymentTypeLabel } = usePaymentTypes();
  const getPaymentTypeBadge = (type) => {
    const labels = {
      supplier_payment: { label: 'Supplier Payment', color: 'bg-blue-100 text-blue-700' },
      subcontractor_payment: { label: 'Subcontractor', color: 'bg-purple-100 text-purple-700' },
      labour_payment: { label: 'Labour Payment', color: 'bg-orange-100 text-orange-700' },
      staff_salary: { label: 'Staff Salary', color: 'bg-emerald-100 text-emerald-700' },
      staff_advance: { label: 'Staff Advance', color: 'bg-yellow-100 text-yellow-700' },
      staff_reimbursement: { label: 'Reimbursement', color: 'bg-pink-100 text-pink-700' },
      interest_payment: { label: 'Interest Payment', color: 'bg-red-100 text-red-700' },
      loan_repayment: { label: 'Loan Repayment', color: 'bg-slate-100 text-slate-700' }
    };
    return labels[type] || { label: paymentTypeLabel(type), color: 'bg-slate-100 text-slate-700' };
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
      </div>
    );
  }

  if (!payment) return null;

  const typeBadge = getPaymentTypeBadge(payment.payment_type);
  const locked = payment.reversal_id || payment.source_module === 'payment_reversal';
  const canCancel = hasPermission('payment_edit') && !locked && !payment.source_module && !payment.salary_slip_id && Number(payment.amount) > 0 && payment.checked_status !== 'rejected';

  return (
    <div className="min-h-screen min-w-0 w-full" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      {/* Header */}
      <div className="flex items-center justify-between page-header">
        <div className="flex items-center gap-4 min-w-0">
          <Button variant="ghost" onClick={() => goBack(navigate, '/payments')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
          <div className="min-w-0">
            <h1 className="text-2xl font-bold text-slate-800" data-testid="payment-no">
              {payment.payment_no}
            </h1>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 mt-1">
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${typeBadge.color}`}>
                {typeBadge.label}
              </span>
              {kindOf(payment) !== 'payment' && <TdsChip kind={kindOf(payment)} testId="payment-kind-chip" />}
              {purposeText(payment) && <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800" data-testid="payment-purpose-chip">{purposeText(payment)}</span>}
              <CheckHere module="payments" entry={payment} testId="payment-check-status" onDone={loadPayment}><CheckStatusBadge status={payment.checked_status} testId="payment-check-status" /></CheckHere>
            </div>
            <RejectedNote status={payment.checked_status} testId="payment-rejected-note" />
          </div>
        </div>
        <div className="flex items-center gap-2">
          <AttachmentHeartBadge entityType="payment" entityId={id} count={(payment.attachments || []).length} size="md" />
          {hasPermission('payment_edit') && !locked && (
            <Button variant="outline" onClick={() => navigate(`/payments/${id}/edit`)} data-testid="edit-payment-btn">
              <Edit className="w-4 h-4 mr-2" />Edit
            </Button>
          )}
          {canCancel && (
            <Button variant="outline" className="border-red-200 text-red-700 hover:bg-red-50" onClick={() => setCancelOpen(true)} data-testid="cancel-payment-btn">
              <Undo2 className="w-4 h-4 mr-2" />Cancel
            </Button>
          )}
        </div>
      </div>
      <PaymentCancelState payment={payment} />
      <CancelPaymentDialog payment={payment} open={cancelOpen} onClose={() => setCancelOpen(false)} onDone={() => { setCancelOpen(false); loadPayment(); }} />

      {/* Amount Hero */}
      <div className="glass-card p-6 bg-gradient-to-r from-emerald-50 to-teal-50">
        <div className="flex items-center justify-between hero-row">
          <div>
            <p className="text-sm text-slate-500 mb-1">{kindOf(payment) === 'payment_tds' ? 'Total credited to party' : kindOf(payment) === 'tds_only' ? 'Individual TDS to Govt' : 'Payment Amount'}</p>
            <p className="text-4xl font-bold text-emerald-600 hero-amount" data-testid="payment-amount">
              {formatCurrency(payment.amount)}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {payment.is_cash ? (
              <div className="flex items-center gap-2 px-4 py-2 bg-amber-100 rounded-lg">
                <Banknote className="w-5 h-5 text-amber-600" />
                <span className="font-medium text-amber-700">Cash Payment</span>
              </div>
            ) : (
              <div className="flex items-center gap-2 px-4 py-2 bg-sky-100 rounded-lg">
                <Landmark className="w-5 h-5 text-sky-600" />
                <span className="font-medium text-sky-700">Bank Transfer</span>
              </div>
            )}
          </div>
        </div>
      </div>

      <TdsPartsCard payment={payment} />

      {/* Info Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <Calendar className="w-4 h-4" />Date
          </div>
          <p data-testid="payment-date" className="font-semibold text-slate-800">{formatDate(payment.payment_date)}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <MapPin className="w-4 h-4" />Site
          </div>
          <p data-testid="payment-site-name" className="font-semibold text-slate-800 break-words">{payment.site_name || '-'}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
            <User className="w-4 h-4" />Party
          </div>
          <p data-testid="payment-party-name" className="font-semibold text-slate-800 break-words">{payment.party_name || '-'}</p>
        </div>
        {payment.is_cash && <CashWalletCard source={payment} testId="payment-cash-wallet" />}
        {!payment.is_cash && (
          <div className="glass-card p-4">
            <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
              <Landmark className="w-4 h-4" />Bank
            </div>
            <p data-testid="payment-bank-name" className="font-semibold text-slate-800 break-words">{payment.bank_name || '-'}</p>
            {payment.cheque_no && (
              <p className="text-xs text-slate-500">Cheque: {payment.cheque_no}</p>
            )}
          </div>
        )}
        {kindOf(payment) !== 'tds_only' && <PartyBankCard bank={payment.party_bank} title="Party ka account (paisa yahan gaya)" testId="payment-party-bank" />}
        {payment.tax_period && (
          <div className="glass-card p-4 border border-emerald-200" data-testid="payment-tax-card">
            <div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Landmark className="w-4 h-4" />Tax period</div>
            <p data-testid="payment-tax-period" className="font-semibold text-emerald-800 break-words">{taxPeriodLabel(payment)}</p>
            {payment.reference_no && <p className="text-xs text-slate-500 break-words" data-testid="payment-tax-challan">Challan / UTR: {payment.reference_no}</p>}
          </div>
        )}
      </div>

      {/* Bill Reference */}
      {payment.bill_id && (
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <FileText className="w-5 h-5 text-sky-500" />
            <h3 className="font-semibold text-slate-800">Bill Reference</h3>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-sky-600">{payment.bill_no || 'Bill Linked'}</p>
              <p className="text-sm text-slate-500">Against Bill Amount: {formatCurrency(payment.bill_amount || 0)}</p>
            </div>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={() => navigate(`/bills/${payment.bill_id}`)}
            >
              View Bill
            </Button>
          </div>
        </div>
      )}

      {/* Remarks */}
      {payment.remarks && (
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-slate-500 uppercase mb-2">Remarks</h3>
          <p className="text-slate-700">{payment.remarks}</p>
        </div>
      )}

      {/* Attachments */}
      {isSettlementParty(payment.party_type) && kindOf(payment) !== 'tds_only' && !['advance', 'deposit'].includes(payment.payment_purpose) && <SupplierSettlementPanel key={payment.reversal_id || 'live'} partyId={payment.party_id} siteId={payment.site_id} payment={payment} onUpdated={loadPayment} />}
      <EntryDocuments module="payments" entityId={id} onChange={loadPayment} />

      {/* Meta Info */}
      <div className="glass-card p-4 text-sm text-slate-500">
        <p>Created: {formatDate(payment.created_at)} {payment.created_by_name && `by ${payment.created_by_name}`}</p>
        {payment.checked_by_name && <p>Checked by: {payment.checked_by_name} on {formatDate(payment.checked_at)}</p>}
      </div>
      </div>
    </div>
  );
};

export default PaymentDetailPage;
