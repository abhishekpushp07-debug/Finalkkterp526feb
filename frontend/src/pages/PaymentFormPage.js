import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { paymentAPI, bankAPI, billAPI, partyTypeAPI, formatCurrency } from '../services/api';
import { usePaymentTypes } from '../hooks/useMasterTypes';
import { ArrowLeft, Save, Loader2, Banknote, Plus, Link2, Wallet } from 'lucide-react';
import PreSubmitAttachments, { uploadQueuedFiles } from '../components/PreSubmitAttachments';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Switch } from '../components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { SmartPartySelector } from '../components/SmartSelectors';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { LoanPaymentSplit } from '../components/LoanPaymentSplit';
import { tradePaymentType } from '../components/ledger/tradePaymentType';
import { isSettlementParty } from '../components/ledger/settlementParty';
import { CashElsewhereNote } from '../components/payments/CashElsewhereNote';
import { PartyBankSelect } from '../components/parties/PartyBankAccounts';
import { todayIST } from '../utils/istDate';
import { PaymentKindPicker } from '../components/payments/PaymentKindPicker';
import { TdsAmountFields, kindTotal } from '../components/payments/TdsAmountFields';
import { BillTdsNote } from '../components/payments/BillTdsNote';
import { DealPick } from '../components/labour/subcontract/DealPick';
import { PaymentPurposePick, purposeApplies, purposePayload, needsReturnDate } from '../components/payments/PaymentPurposePick';
import { TaxPeriodField, useTaxPrefill } from '../components/tax/TaxPaymentFields';

const API = process.env.REACT_APP_BACKEND_URL;

const PaymentFormPage = () => {
  const { id } = useParams();
  const isEdit = !!id;
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const linkedBillId = searchParams.get('bill_id');
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [loadingData, setLoadingData] = useState(isEdit);
  const [banks, setBanks] = useState([]);
  const [pendingBills, setPendingBills] = useState([]);
  const [heldRetention, setHeldRetention] = useState(0);
  const [paymentTypes, setPaymentTypes] = useState([]);
  const [newTypeDialogOpen, setNewTypeDialogOpen] = useState(false);
  const [newTypeForm, setNewTypeForm] = useState({ name: '', code: '' });
  const [savingType, setSavingType] = useState(false);
  const [queuedFiles, setQueuedFiles] = useState([]);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [payPartyTypes, setPayPartyTypes] = useState([]);
  // Cross-module linking state
  const [linkedLoans, setLinkedLoans] = useState([]);
  const [linkedSlips, setLinkedSlips] = useState([]);
  const [crossLinkLoading, setCrossLinkLoading] = useState(false);
  const [saveError, setSaveError] = useState('');
  const hadReturnDate = useRef(false);   // R-BUG-178: an EMD / Security that had a return date cannot lose it in the editor
  const [formData, setFormData] = useState({
    payment_date: todayIST(), payment_type: '',
    site_id: '', party_id: '', party_type: 'supplier', bank_account_id: '',
    is_cash: false, amount: 0, reference_no: '', bill_references: [], remarks: '', party_bank_account_id: '',
    source_loan_id: '', source_salary_slip_id: '', loan_allocation_principal: '', loan_allocation_interest: '',
    payment_kind: isEdit ? 'payment' : '', party_part: '', tds_amount: '', tds_challan_no: '', sc_deal_id: '',
    payment_purpose: 'payment', deposit_kind: '', tax_period: '', expected_return_date: ''
  });
  useTaxPrefill(isEdit ? '' : searchParams.get('tax'), setFormData);
  const [keptPartyBank, setKeptPartyBank] = useState(null);
  const [wasCash, setWasCash] = useState(false);   // only an old cash payment may stay cash

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadInitialData(); if (isEdit) loadPayment(); partyTypeAPI.list().then(r => setPayPartyTypes(r.data?.party_types || [])).catch(() => {}); }, []);

  const loadInitialData = async () => {
    try {
      const [bRes, ptRes] = await Promise.all([
        bankAPI.getBankAccounts(),
        axios.get(`${API}/api/payment-types`, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } })
      ]);
      setBanks(bRes.data.bank_accounts || bRes.data.accounts || []);
      setPaymentTypes(ptRes.data.payment_types || []);
      if (!isEdit && !linkedBillId) setFormData(previous => ({ ...previous, payment_type: tradePaymentType(ptRes.data.payment_types || [], previous.party_type) }));
    } catch {}
  };

  const loadPayment = async () => {
    try {
      const res = await paymentAPI.getPayment(id);
      const p = res.data.payment;
      const pt = p.party_type || 'supplier';
      setFormData({
        payment_date: p.payment_date ?? '', payment_type: p.payment_type ?? 'supplier_payment',
        site_id: p.site_id ?? '', party_id: p.party_id ?? '', party_type: pt,
        party_name: p.party_name ?? '',
        bank_account_id: p.bank_account_id ?? '', is_cash: p.is_cash ?? false,
        amount: p.amount ?? 0, reference_no: p.reference_no ?? '',
        bill_references: p.bill_references ?? [], remarks: p.remarks ?? '', party_bank_account_id: p.party_bank?.id ?? '',
        payment_kind: p.payment_kind || 'payment', party_part: p.party_amount ?? '', tds_amount: p.tds_amount ?? '', tds_challan_no: p.tds_challan_no ?? '', sc_deal_id: p.sc_deal_id ?? '',
        payment_purpose: p.payment_purpose || 'payment', deposit_kind: p.deposit_kind || '', tax_period: p.tax_period || '', expected_return_date: p.expected_return_date || ''
      });
      hadReturnDate.current = Boolean(p.expected_return_date);
      setKeptPartyBank(p.party_bank || null);
      setWasCash(!!p.is_cash);
    } catch { toast.error('Failed to load payment'); navigate('/payments'); }
    finally { setLoadingData(false); }
  };

  // FIX D020: Use dynamic payment type to party type mapping from hook
  const { getPartyType: hookGetPartyType } = usePaymentTypes();
  const handleTypeChange = (type) => {
    // Radix's hidden native select can report '' while its options are still mounting; never clear the chosen type.
    if (!type) return;
    if (type === '__new__') {
      setNewTypeDialogOpen(true);
      return;
    }
    const pt = paymentTypes.find(p => p.code === type);
    const partyTypeMap = { supplier_payment: 'supplier', subcontractor_payment: 'subcontractor', labour_payment: 'labour_contractor', staff_salary: 'staff', staff_advance: 'staff', staff_reimbursement: 'staff', loan_repayment: 'lender' };
    let targetPartyType = partyTypeMap[type] || hookGetPartyType(type) || (pt?.applicable_party_types?.[0]) || 'supplier';
    setFormData({ ...formData, payment_type: type, party_type: targetPartyType, party_id: '', party_bank_account_id: '',
      source_loan_id: '', source_salary_slip_id: '', bill_references: [], loan_allocation_principal: '', loan_allocation_interest: '' });
    setLinkedLoans([]); setLinkedSlips([]); setPendingBills([]); setHeldRetention(0);
  };

  const handleCreateNewType = async () => {
    if (!newTypeForm.name) { toast.error('Name required'); return; }
    const code = newTypeForm.code || newTypeForm.name.toLowerCase().replace(/\s+/g, '_');
    setSavingType(true);
    try {
      await axios.post(`${API}/api/payment-types`, { name: newTypeForm.name, code, applicable_party_types: [], is_active: true }, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
      toast.success(`Payment type "${newTypeForm.name}" created`);
      setNewTypeDialogOpen(false);
      setNewTypeForm({ name: '', code: '' });
      // Reload payment types
      const ptRes = await axios.get(`${API}/api/payment-types`, { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
      setPaymentTypes(ptRes.data.payment_types || []);
      setFormData(prev => ({ ...prev, payment_type: code }));
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to create'); }
    finally { setSavingType(false); }
  };

  const handlePartyChange = async (partyId) => {
    setFormData(prev => ({ ...prev, party_id: partyId, party_bank_account_id: '', source_loan_id: '', source_salary_slip_id: '',
      bill_references: [], loan_allocation_principal: '', loan_allocation_interest: '' }));
    setLinkedLoans([]); setLinkedSlips([]);
    try {
      if (partyId && isSettlementParty(formData.party_type)) {
        const r = await axios.get(`${API}/api/supplier-settlements/${partyId}`, { params: { site_id: formData.site_id || undefined, limit: 100 } });
        setPendingBills((r.data.bills || []).filter(b => b.payable_now > 0).map(b => ({ ...b, total_amount: b.payable_now })));
        setHeldRetention((r.data.bills || []).reduce((t, b) => t + (b.retention_held || 0), 0));
      } else { setPendingBills([]); setHeldRetention(0); }
    } catch { setPendingBills([]); setHeldRetention(0); }

    // Cross-module linking: fetch active loans / pending slips
    if (!partyId) return;
    const token = localStorage.getItem('token');
    const headers = { Authorization: `Bearer ${token}` };
    setCrossLinkLoading(true);
    try {
      if (formData.party_type === 'lender') {
        const res = await axios.get(`${API}/api/loans-v2/by-party/${partyId}`, { headers });
        setLinkedLoans(res.data.loans || []);
      } else if (formData.party_type === 'staff') {
        const res = await axios.get(`${API}/api/salary-v2/pending-slips-by-party/${partyId}`, { headers });
        setLinkedSlips(res.data.slips || []);
      }
    } catch {}
    finally { setCrossLinkLoading(false); }
  };

  const slipHasTds = linkedSlips.some(s => s.id === formData.source_salary_slip_id && s.salary_tds > 0);  // TDS is never cut twice on one slip
  const plainOnly = ['staff_advance', 'loan_repayment'].includes(formData.payment_type) || !!formData.source_loan_id || formData.is_cash;
  const lenderNeedsLoan = formData.party_type === 'lender' && !!formData.party_id && !formData.source_loan_id;   // Kharcha Pocket 5
  const showPurpose = purposeApplies(formData.party_type) && !formData.source_loan_id && !formData.source_salary_slip_id;
  const purposeLock = showPurpose && formData.payment_purpose !== 'payment';   // Advance / Jama: no bill, no TDS-only; Jama: no TDS
  const taxParty = formData.party_type === 'tax_office';   // 1E.3: a Tax Office takes only a plain Payment
  const kindLocks = taxParty ? { payment_tds: 'Tax payment: sirf Payment', tds_only: 'Tax payment: sirf Payment' }
    : purposeLock ? { tds_only: 'Advance / Jama: Only Individual TDS nahi', ...(formData.payment_purpose === 'deposit' ? { payment_tds: 'Jama par Individual TDS nahi' } : {}) }
    : plainOnly ? { payment_tds: 'Loan, staff advance aur cash: sirf Payment', tds_only: 'Loan, staff advance aur cash: sirf Payment' }
    : linkedBillId ? { tds_only: 'Bill se judi payment me Only Individual TDS nahi' }
      : slipHasTds ? { payment_tds: "Is slip par Salary TDS kata hai; woh 'Deposit Salary TDS' se jama hota hai" } : {};
  const kind = formData.payment_kind;
  const billDue = isEdit ? 0 : pendingBills.filter(b => (formData.bill_references || []).includes(b.id)).reduce((sum, b) => sum + (Number(b.total_amount) || 0), 0);
  const changeKind = (next) => setFormData(prev => {
    if (next === prev.payment_kind) return prev;
    if (next === 'payment') return { ...prev, payment_kind: next, amount: prev.payment_kind ? kindTotal(prev) : prev.amount, tds_amount: '', party_part: '' };
    if (next === 'payment_tds') return { ...prev, payment_kind: next, party_part: prev.payment_kind === 'tds_only' ? (Number(prev.party_part) > 0 ? prev.party_part : '') : (prev.amount || '') };
    return { ...prev, payment_kind: next, bill_references: [], source_salary_slip_id: '', source_loan_id: '', party_bank_account_id: '' };
  });
  useEffect(() => { if (kindLocks[formData.payment_kind]) setFormData(prev => ({ ...prev, payment_kind: 'payment', amount: kindTotal(prev), tds_amount: '', party_part: '' })); },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [plainOnly, linkedBillId, slipHasTds, formData.payment_kind, purposeLock, formData.payment_purpose, taxParty]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaveError('');
    if (!kind) { toast.error('Payment kind chuniye: Payment, Payment + Individual TDS ya Only Individual TDS'); return; }
    const total = kindTotal(formData);
    const tds = Number(formData.tds_amount) || 0;
    if (!formData.site_id) { toast.error('Select a site'); return; }
    if (!formData.party_id) { toast.error('Select a party'); return; }
    if (!formData.is_cash && !formData.bank_account_id) { toast.error('Company ka bank account chuniye'); return; }
    if (kind === 'payment_tds' && !(Number(formData.party_part) > 0)) { toast.error('Paid to party must be greater than 0'); return; }
    if (kind !== 'payment' && !(tds > 0)) { toast.error('Individual TDS to Govt must be greater than 0'); return; }
    if (kind !== 'payment' && !formData.tds_challan_no.trim()) { toast.error('Individual TDS challan no. is required'); return; }
    if (total <= 0) { toast.error('Enter valid amount'); return; }
    if (!paymentTypes.some(type => type.is_active !== false && type.code === formData.payment_type)) { toast.error('Choose an active payment type'); return; }
    if (showPurpose && formData.payment_purpose === 'deposit' && !formData.deposit_kind) { toast.error('Jama kis cheez ka hai chuniye'); return; }
    if (showPurpose && (!isEdit || hadReturnDate.current) && needsReturnDate(formData)) { toast.error('EMD / Security jama par wapsi ki ummeed ki tareekh bhariye'); return; }
    if (taxParty && !formData.tax_period) { toast.error('Tax payment ka FY / mahina chuniye'); return; }
    if (taxParty && !formData.reference_no.trim()) { toast.error('Tax payment ka Challan / UTR likhiye'); return; }
    setLoading(true);
    try {
      const { party_part, ...rest } = formData;
      const submitData = { ...rest, amount: total,
        tds_amount: kind === 'payment' ? null : tds, tds_challan_no: kind === 'payment' ? null : formData.tds_challan_no.trim(),
        party_bank_account_id: formData.is_cash || kind === 'tds_only' ? null : (formData.party_bank_account_id || null),
        source_loan_id: formData.source_loan_id || null,
        source_salary_slip_id: formData.source_salary_slip_id || null,
        loan_allocation_principal: formData.source_loan_id ? Number(formData.loan_allocation_principal) : null,
        loan_allocation_interest: formData.source_loan_id ? Number(formData.loan_allocation_interest) : null,
        sc_deal_id: formData.sc_deal_id || null, tax_period: taxParty ? formData.tax_period : null,
        ...(showPurpose ? purposePayload(formData.party_type, formData) : { payment_purpose: 'payment', deposit_kind: null }),
        ...(purposeLock ? { bill_references: [] } : {})
      };
      let entityId = id;
      if (isEdit) { await paymentAPI.updatePayment(id, submitData); toast.success('Payment updated!'); }
      else {
        const res = await paymentAPI.createPayment(submitData);
        entityId = res.data?.payment?.id || res.data?.id;
        const linkMsg = formData.source_loan_id ? ' (Linked to Loan)' : formData.source_salary_slip_id ? ' (Linked to Salary Slip)' : '';
        toast.success(`${kind === 'payment' ? 'Payment' : kind === 'tds_only' ? 'Only Individual TDS' : 'Payment + Individual TDS'} created!${linkMsg}`);
      }

      if (queuedFiles.length > 0 && entityId) {
        setUploadProgress({ current: 0, total: queuedFiles.length });
        const result = await uploadQueuedFiles('payments', entityId, queuedFiles, (cur, tot) => {
          setUploadProgress({ current: cur, total: tot });
        });
        if (result.failed > 0) toast.warning(`${result.success} photos uploaded, ${result.failed} failed`);
        else if (result.success > 0) toast.success(`${result.success} photos attached`);
      }
      navigate('/payments');
    } catch (e) {
      const detail = e.response?.data?.detail;
      const message = typeof detail === 'string' ? detail : Array.isArray(detail)
        ? detail.map(row => row.msg).join('; ') : 'Payment could not be saved';
      setSaveError(message); toast.error(message);
    }
    finally { setLoading(false); setUploadProgress(null); }
  };

  useEffect(() => {
    if (isEdit || !linkedBillId) return;
    let alive = true;
    setLoadingData(true);
    Promise.all([billAPI.getBill(linkedBillId), axios.get(`${API}/api/supplier-settlements/bills/${linkedBillId}/position`), axios.get(`${API}/api/payment-types`)])
      .then(([billResult, positionResult, typesResult]) => {
        if (!alive) return;
        const b = billResult.data.bill;
        const position = positionResult.data;
        const types = typesResult.data.payment_types || [];
        const type = tradePaymentType(types, b.party_type);
        if (!type) throw new Error('Choose an active trade payment type in Payments');
        setPaymentTypes(types);
        const dates = [todayIST(), b.bill_date, ...(position.retention_events || []).filter(e => e.amount > 0).map(e => e.effective_date)];
        setFormData(previous => ({ ...previous, payment_type: type, party_type: b.party_type, party_id: b.party_id,
          party_name: b.party_name, site_id: b.site_id, amount: position.position.payable_now,
          party_bank_account_id: b.party_bank?.id || '', bank_account_id: b.pay_from_bank_account_id || previous.bank_account_id,
          payment_date: dates.sort().at(-1), bill_references: [b.id] }));
        setKeptPartyBank(b.party_bank || null);
        setPendingBills([{ ...b, total_amount: position.position.payable_now }]);
      })
      .catch(() => alive && setSaveError('Linked invoice could not be loaded'))
      .finally(() => alive && setLoadingData(false));
    return () => { alive = false; };
  }, [isEdit, linkedBillId]);

  if (loadingData) return <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;

  return (
    <div className="min-w-0 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }} data-testid="payment-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/payments')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-2xl font-bold text-slate-800">{isEdit ? 'Edit Payment' : 'New Payment'}</h1><p className="text-slate-500">{isEdit ? 'Update payment voucher' : 'Create a payment voucher'}</p></div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6 mt-4">
        <PaymentKindPicker value={kind} onChange={changeKind} locked={kindLocks} />
        {!kind && <p className="text-sm text-slate-500 px-1" data-testid="payment-kind-hint">Kind chunte hi uska form khulega.</p>}
        {kind && <>
        {isEdit && <div className="border-l-4 border-amber-400 bg-amber-50 p-4">
          <label htmlFor="payment-correction-reason" className="mb-2 block text-sm font-medium">Correction reason</label>
          <Input id="payment-correction-reason" data-testid="payment-correction-reason" required minLength={3} maxLength={500} value={formData.correction_reason || ''} onChange={e => setFormData({ ...formData, correction_reason: e.target.value })} />
          <p className="mt-2 text-xs text-amber-900" data-testid="payment-rechecking-notice">Saved corrections require checking again.</p>
        </div>}
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2"><Label>Payment Type *</Label>
              <Select value={formData.payment_type} onValueChange={handleTypeChange}><SelectTrigger data-testid="payment-type"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {paymentTypes.filter(p => p.is_active).map(p => <SelectItem data-testid={`payment-type-option-${p.code}`} key={p.code} value={p.code}>{p.name}</SelectItem>)}
                  {paymentTypes.length === 0 && <><SelectItem data-testid="payment-type-option-supplier_payment" value="supplier_payment">Supplier Payment</SelectItem><SelectItem data-testid="payment-type-option-subcontractor_payment" value="subcontractor_payment">Subcontractor Payment</SelectItem><SelectItem data-testid="payment-type-option-labour_payment" value="labour_payment">Labour Payment</SelectItem></>}
                  <SelectItem data-testid="payment-type-add-new-option" value="__new__" className="text-sky-600 font-semibold border-t mt-1 pt-1">+ Add New Type</SelectItem>
                </SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Payment Date *</Label><Input type="date" entry value={formData.payment_date} onChange={(e) => setFormData({ ...formData, payment_date: e.target.value })} className="input-glossy" required data-testid="payment-date" /></div>
            <div className="space-y-2"><Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}><SelectTrigger data-testid="payment-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem data-testid={`payment-site-option-${s.id}`} key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Party Type *</Label>
              <Select value={formData.party_type} onValueChange={(v) => setFormData({ ...formData, party_type: v, party_id: '', party_name: '', party_bank_account_id: '' })}>
                <SelectTrigger data-testid="payment-party-type"><SelectValue placeholder="Select party type" /></SelectTrigger>
                <SelectContent>
                  {payPartyTypes.map(pt => <SelectItem data-testid={`payment-party-type-option-${pt.code}`} key={pt.code} value={pt.code}>{pt.label}</SelectItem>)}
                </SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Party *</Label>
              <SmartPartySelector
                partyType={formData.party_type || 'supplier'}
                value={formData.party_id}
                initialLabel={formData.party_name}
                onChange={(id) => handlePartyChange(id || '')}
                onPartySelect={(party) => setFormData(prev => ({ ...prev, party_name: party?.name ?? '' }))}
                placeholder="Search party..."
                testId="payment-party"
              /></div>
            <DealPick siteId={formData.site_id} partyId={formData.party_id} value={formData.sc_deal_id} className="md:col-span-2"
              onChange={v => setFormData(prev => ({ ...prev, sc_deal_id: v }))} testId="payment-deal" />
            {showPurpose && kind !== 'tds_only' && <PaymentPurposePick className="md:col-span-2" value={formData.payment_purpose} depositKind={formData.deposit_kind}
              returnDate={formData.expected_return_date} minDate={formData.payment_date} onChange={v => setFormData(prev => ({ ...prev, ...v }))} />}
            {taxParty && <TaxPeriodField partyId={formData.party_id} value={formData.tax_period} onChange={v => setFormData(prev => ({ ...prev, tax_period: v }))} />}

            {/* Quick Note — visible in payment list without clicking */}
            <div className="space-y-2 md:col-span-2">
              <Label className="flex items-center gap-2">
                Quick Note
                <span className="text-xs text-slate-400 font-normal">— dikhega list mein, click ke bina</span>
              </Label>
              <Input
                value={formData.remarks}
                onChange={(e) => setFormData({ ...formData, remarks: e.target.value })}
                placeholder="e.g. 'Advance against bill B-12' · 'August salary' · 'Partial payment'"
                data-testid="payment-remarks"
                className="input-glossy"
              />
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Mode</h2>
          {wasCash ? (
            <div className="flex items-center justify-between p-4 bg-slate-50 rounded-xl mb-4">
              <div className="flex items-center gap-3"><Banknote className={`w-5 h-5 ${formData.is_cash ? 'text-emerald-600' : 'text-slate-400'}`} /><div><p className="font-medium text-slate-800">Cash Payment (purani entry)</p><p className="text-sm text-slate-500">Bank par badal sakte hain; nayi cash payment wallet ya Daily Kharch se</p></div></div>
              <Switch checked={formData.is_cash} onCheckedChange={(v) => setFormData({ ...formData, is_cash: v, bank_account_id: v ? '' : formData.bank_account_id })} data-testid="is-cash-switch" />
            </div>
          ) : <CashElsewhereNote />}
          <div className={`p-3 rounded-lg mb-4 flex items-center gap-2 text-sm ${formData.is_cash ? 'bg-amber-50 text-amber-700 border border-amber-200' : 'bg-emerald-50 text-emerald-700 border border-emerald-200'}`} data-testid="payment-audit-status">
            <span className="font-medium">{formData.is_cash ? 'Non-Audit Payment' : 'Audit Payment'}</span>
            <span className="text-xs opacity-75">({formData.is_cash ? 'Cash = Non-Audit' : 'Account = Audit'})</span>
          </div>
          {!formData.is_cash && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2"><Label>{kind === 'tds_only' ? 'Company ka bank account (Individual TDS kahan se gaya) *' : 'Company ka bank account (paisa kahan se gaya) *'}</Label>
                <Select value={formData.bank_account_id} onValueChange={(v) => setFormData({ ...formData, bank_account_id: v })}><SelectTrigger data-testid="payment-bank"><SelectValue placeholder="Select bank" /></SelectTrigger>
                  <SelectContent>{banks.map(b => <SelectItem data-testid={`payment-bank-option-${b.id}`} key={b.id} value={b.id}>{b.bank_name} - {b.account_no.slice(-4)}</SelectItem>)}</SelectContent>
                </Select></div>
              {kind !== 'tds_only' && <div className="space-y-2"><Label>{taxParty ? 'Challan / UTR *' : 'Reference No'}</Label><Input value={formData.reference_no} onChange={(e) => setFormData({ ...formData, reference_no: e.target.value })} placeholder={taxParty ? 'Challan no. / UTR' : 'CHQ/NEFT ref'} className="input-glossy" data-testid="payment-reference" /></div>}
              {kind === 'payment_tds' && <p className="md:col-span-2 -mt-3 text-xs text-slate-500" data-testid="payment-tds-same-bank">Individual TDS bhi isi bank se, isi din Govt ko jaata hai. Reference party wale paise ka hai; Individual TDS ka challan neeche.</p>}
              {kind === 'tds_only' && <p className="space-y-2 self-end text-xs text-slate-500" data-testid="payment-tds-only-bank">Paisa Govt ko gaya, isliye party ka bank account nahi maanga jata.</p>}
              {kind !== 'tds_only' && !taxParty && <div className="md:col-span-2">
                <PartyBankSelect partyId={formData.party_id} partyName={formData.party_name} value={formData.party_bank_account_id} kept={keptPartyBank} autoMain={!isEdit}
                  label="Party ka bank account (paisa kis account me gaya)" testId="payment-party-bank"
                  onChange={(accountId) => setFormData(prev => ({ ...prev, party_bank_account_id: accountId }))} />
              </div>}
            </div>
          )}
        </div>

        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Amount</h2>

          {/* Cross-Module Linking: Loan */}
          {kind === 'payment' && linkedLoans.length > 0 && (
            <div className="mb-6 p-4 rounded-xl border-2 border-blue-200 bg-blue-50/50" data-testid="loan-link-section">
              <div className="flex items-center gap-2 mb-3">
                <Link2 className="w-5 h-5 text-blue-600" />
                <p className="font-semibold text-blue-800">Link to Loan</p>
                <span className="text-xs text-blue-500 ml-auto">{linkedLoans.length} active loan(s)</span>
              </div>
              <div className="space-y-2">
                {linkedLoans.map(loan => {
                  const isSelected = formData.source_loan_id === loan.id;
                  return (
                    <button key={loan.id} type="button" data-testid={`loan-link-${loan.id}`}
                      className={`w-full text-left p-3 rounded-lg border-2 transition-all ${isSelected ? 'border-blue-500 bg-blue-100 shadow-sm' : 'border-slate-200 bg-white hover:border-blue-300'}`}
                      onClick={() => {
                        if (isSelected) {
                          setFormData(prev => ({ ...prev, source_loan_id: '', amount: 0 }));
                        } else {
                          setFormData(prev => ({
                            ...prev, source_loan_id: loan.id, source_salary_slip_id: '',
                            payment_type: 'loan_repayment',
                            site_id: loan.payment_site_id || loan.site_id || prev.site_id,
                            bill_references: [], amount: 0, loan_allocation_principal: '', loan_allocation_interest: 0
                          }));
                        }
                      }}>
                      <div className="flex items-center justify-between">
                        <div>
                          <span className="font-medium text-slate-800">{loan.loan_name || loan.loan_no}</span>
                          {loan.loan_no && <span className="text-xs text-slate-500 ml-2">{loan.loan_no}</span>}
                        </div>
                        <div className="text-right">
                          {loan.outstanding_amount != null && <p className="font-bold text-blue-700">{formatCurrency(loan.outstanding_amount)}</p>}
                          <p className="text-xs text-slate-500">Outstanding</p>
                        </div>
                      </div>
                      {isSelected && <p className="text-xs text-blue-600 mt-1 font-medium">Payment will update loan schedule</p>}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Cross-Module Linking: Salary Slip */}
          {kind !== 'tds_only' && linkedSlips.length > 0 && (
            <div className="mb-6 p-4 rounded-xl border-2 border-amber-200 bg-amber-50/50" data-testid="salary-link-section">
              <div className="flex items-center gap-2 mb-3">
                <Wallet className="w-5 h-5 text-amber-600" />
                <p className="font-semibold text-amber-800">Link to Salary Slip</p>
                <span className="text-xs text-amber-500 ml-auto">{linkedSlips.length} pending slip(s)</span>
              </div>
              <div className="space-y-2">
                {linkedSlips.map(slip => {
                  const isSelected = formData.source_salary_slip_id === slip.id;
                  return (
                    <button key={slip.id} type="button" data-testid={`slip-link-${slip.id}`}
                      className={`w-full text-left p-3 rounded-lg border-2 transition-all ${isSelected ? 'border-amber-500 bg-amber-100 shadow-sm' : 'border-slate-200 bg-white hover:border-amber-300'}`}
                      onClick={() => {
                        if (isSelected) {
                          setFormData(prev => ({ ...prev, source_salary_slip_id: '', amount: 0 }));
                        } else {
                          setFormData(prev => ({
                            ...prev, source_salary_slip_id: slip.id, source_loan_id: '',
                            payment_type: 'staff_salary',
                            site_id: [...(slip.site_costs || [])].sort((a, b) => b.allocation_pct - a.allocation_pct)[0]?.site_id || prev.site_id,
                            bill_references: [],
                            amount: slip.balance || prev.amount,
                            ...(prev.payment_kind === 'payment_tds' ? { party_part: slip.balance || prev.party_part, tds_amount: '' } : {})
                          }));
                        }
                      }}>
                      <div className="flex items-center justify-between">
                        <div>
                          <span className="font-medium text-slate-800">{slip.staff_name}</span>
                          <span className="text-xs text-slate-500 ml-2">{slip.month}</span>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-amber-700">{formatCurrency(slip.balance)}</p>
                          <p className="text-xs text-slate-500">Balance due</p>
                        </div>
                      </div>
                      {isSelected && <p className="text-xs text-amber-600 mt-1 font-medium">Payment will update salary slip status</p>}
                    </button>
                  );
                })}
              </div>
              {linkedSlips.some(s => s.salary_tds > 0) && <p className="mt-3 text-xs font-semibold text-amber-800" data-testid="salary-tds-slip-note">
                Is staff ki slip par Salary TDS kata hai; woh 'Deposit Salary TDS' se jama hota hai.</p>}
            </div>
          )}

          {crossLinkLoading && (
            <div className="mb-4 flex items-center gap-2 text-sm text-slate-500">
              <Loader2 className="w-4 h-4 animate-spin" />
              Checking linked loans / salary slips...
            </div>
          )}

          {lenderNeedsLoan && !crossLinkLoading && (
            <p role="status" data-testid="lender-needs-loan-note" className="mb-4 p-3 rounded-lg border border-rose-200 bg-rose-50 text-sm text-rose-800">
              {linkedLoans.length ? 'Lender ko payment sirf loan chun kar hoti hai: upar loan chuniye, mool aur byaaj alag likhiye. Kharcha sirf byaaj hai.'
                : 'Is lender ka koi chalu loan nahi. Pehle Loans mein loan banaiye; bina loan chune lender ko saadi payment nahi banti.'}
            </p>
          )}
          {formData.source_loan_id && <LoanPaymentSplit value={formData} onChange={setFormData} />}
          {saveError && <p role="alert" data-testid="payment-save-error" className="text-sm text-red-700 mb-4 break-words">{saveError}</p>}
          {kind !== 'payment' && <TdsAmountFields form={formData} setForm={setFormData} billDue={billDue} />}
          {kind !== 'payment' && <BillTdsNote partyId={formData.party_id} partyType={formData.party_type} />}
          {kind === 'payment' && <div className="max-w-sm">
            <Label>Payment Amount *</Label>
            <div className="relative mt-2"><span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 font-medium">₹</span>
              <Input type="number" step="0.01" value={formData.amount} readOnly={!!formData.source_loan_id} onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })} className="input-glossy !pl-9 text-2xl h-14 font-bold" required data-testid="payment-amount" />
            </div>
          </div>}
          {kind !== 'tds_only' && pendingBills.length > 0 && (
            <div className="mt-6 pt-4 border-t border-slate-200">
              <p className="text-sm font-medium text-slate-700 mb-3">Pending Bills for this Party</p>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {pendingBills.slice(0, 5).map(bill => (
                  <div key={bill.id} className="flex items-center justify-between p-2 bg-slate-50 rounded-lg text-sm"><span className="font-medium">{bill.bill_no}</span><span className="text-slate-600">{formatCurrency(bill.total_amount)}{bill.retention_held > 0 && <span className="ml-2 text-xs text-amber-700" data-testid={`payment-bill-retention-${bill.id}`}>· retention roka {formatCurrency(bill.retention_held)}</span>}</span></div>
                ))}
              </div>
            </div>
          )}
          {kind !== 'tds_only' && heldRetention > 0 && (
            <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800" data-testid="payment-retention-held">Is party ka retention roka hai: <b>{formatCurrency(heldRetention)}</b> — yeh abhi dena nahi; bill par "Retention chhodo" ke baad hi payment me aata hai.</p>
          )}
        </div>

        {/* Pre-submit Attachments */}
        {!isEdit && <PreSubmitAttachments files={queuedFiles} setFiles={setQueuedFiles} siteId={formData.site_id} />}

        {/* Upload Progress */}
        {uploadProgress && (
          <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center" data-testid="upload-progress">
            <div className="bg-white rounded-2xl p-8 shadow-2xl text-center max-w-xs w-full mx-4">
              <Loader2 className="w-10 h-10 animate-spin text-teal-500 mx-auto mb-4" />
              <p className="text-lg font-semibold text-slate-800">Uploading Photos</p>
              <p className="text-sm text-slate-500 mt-1">{uploadProgress.current} of {uploadProgress.total}</p>
              <div className="mt-4 h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-teal-500 rounded-full transition-all" style={{ width: `${(uploadProgress.current / uploadProgress.total) * 100}%` }} />
              </div>
            </div>
          </div>
        )}

        <div className="flex items-center justify-end gap-4">
          <Button data-testid="cancel-payment-button" type="button" variant="outline" onClick={() => navigate('/payments')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading || lenderNeedsLoan} data-testid="submit-payment-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />{isEdit ? 'Update Payment' : 'Create Payment'}</>}
          </Button>
        </div>
        </>}
      </form>

      {/* New Payment Type Dialog */}
      <Dialog open={newTypeDialogOpen} onOpenChange={setNewTypeDialogOpen}>
        <DialogContent className="max-w-sm">
          <DialogHeader><DialogTitle>Add New Payment Type</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Name *</Label>
              <Input value={newTypeForm.name} onChange={e => setNewTypeForm(f => ({ ...f, name: e.target.value }))} placeholder="e.g. Tax Payment" data-testid="new-type-name" />
            </div>
            <div className="space-y-2">
              <Label>Code (auto-generated if blank)</Label>
              <Input value={newTypeForm.code} onChange={e => setNewTypeForm(f => ({ ...f, code: e.target.value }))} placeholder="e.g. tax_payment" data-testid="new-type-code" />
            </div>
          </div>
          <DialogFooter>
            <Button data-testid="cancel-payment-type-button" variant="outline" onClick={() => setNewTypeDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleCreateNewType} disabled={savingType} className="btn-glossy-primary" data-testid="save-new-type-btn">
              {savingType ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Plus className="w-4 h-4 mr-1" />Create</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
};

export default PaymentFormPage;
