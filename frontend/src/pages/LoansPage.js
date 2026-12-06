import React, { useState, useEffect, useCallback } from 'react';
import { DriveShortcut } from '../components/drive/DriveShortcut';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { loanAPI, formatCurrency, formatDate } from '../services/api';
import {
  Plus, Landmark, ChevronDown, ChevronUp, Pencil, Check, X, ArrowLeft,
  DollarSign, Calendar, TrendingDown, AlertCircle, Loader2,
  CreditCard, FileText, Clock, RefreshCw, Building2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ReportModal } from '../components/ReportModal.jsx';
import { SearchableSelect } from '../components/SearchableSelect';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { RejectedBadges } from '../components/RejectedBadge';
import { RejectedRows, rejectedPickFromUrl } from '../components/RejectedRows';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { LoanLifecycleDetail } from '../components/loans/LoanLifecycleDetail';
import { useSite } from '../context/SiteContext';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { todayIST } from '../utils/istDate';
import { NewLenderInline } from '../components/loans/NewLenderInline';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const fmt = (v) => {
  if (!v && v !== 0) return '₹0';
  return '₹' + Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + (v < 0 ? ' (-)' : '');
};

const StatusBadge = ({ s }) => {
  const styles = {
    DUE:      'bg-red-100 text-red-700 border-red-200',
    PARTIAL:  'bg-amber-100 text-amber-700 border-amber-200',
    PAID:     'bg-emerald-100 text-emerald-700 border-emerald-200',
    UPCOMING: 'bg-slate-100 text-slate-600 border-slate-200',
    active:   'bg-emerald-100 text-emerald-700 border-emerald-200',
    closed:   'bg-slate-100 text-slate-500 border-slate-200',
  };
  return <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${styles[s] || styles.UPCOMING}`}>{s}</span>;
};

// ── Create Loan Modal ──────────────────────────────────────────────────────
const CreateLoanModal = ({ onClose, onCreated }) => {
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [step, setStep] = useState(1);
  const [lenders, setLenders] = useState({ banks: [], parties: [] });
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    lender_type: 'PARTY', lender_bank_id: '', lender_party_id: '',
    loan_name: '', start_date: todayIST(),
    principal_amount: '', interest_rate: '', interest_frequency: 'MONTHLY',
    repayment_type: 'INTEREST_ONLY', day_count_convention: 'ACTUAL/365',
    tenure_months: '', notes: '', principal_basis: 'drawdowns', site_id: '',
  });
  const set = (k, v) => setForm(p => ({ ...p, [k]: v }));
  const photos = useFormPhotos();

  useEffect(() => {
    loanAPI.getLenders().then(r => setLenders(r.data)).catch(() => {});
  }, []);

  const lenderName = form.lender_type === 'BANK'
    ? lenders.banks.find(b => b.id === form.lender_bank_id)?.name || ''
    : lenders.parties.find(p => p.id === form.lender_party_id)?.name || '';

  const handleCreate = async () => {
    if (!form.principal_amount || !form.interest_rate || !form.start_date) {
      toast.error('Fill all required fields'); return;
    }
    setSaving(true);
    try {
      const payload = {
        ...form,
        principal_amount: parseFloat(form.principal_amount),
        interest_rate: parseFloat(form.interest_rate),
        tenure_months: form.tenure_months ? parseInt(form.tenure_months) : null,
        lender_bank_id: form.lender_bank_id || null,
        lender_party_id: form.lender_party_id || null,
        site_id: form.site_id || null,
      };
      const res = await loanAPI.createLoanV2(payload);
      toast.success(`Loan created! ${res.data.schedules_generated} schedule periods generated.`);
      await photos.saveTo('loans_v2', res.data.loan?.id);
      onCreated();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to create loan');
    } finally { setSaving(false); }
  };

  return (
    <ReportModal open={true} onClose={onClose} title={`Create Loan — Step ${step} of 2`} subtitle={step === 1 ? 'Select lender' : 'Set loan terms'} palette={PALETTE[0]} size="md" testId="create-loan-modal">
        {/* Step indicator */}
        <div style={{ display: 'flex', gap: 4, marginBottom: 16 }}>
          {[1, 2].map(i => <div key={i} style={{ height: 4, flex: 1, borderRadius: 20, background: i <= step ? '#0d9488' : '#e2e8f0', transition: 'all 0.2s' }} />)}
        </div>

        <div className="space-y-4">
          {step === 1 && (
            <>
              {/* Lender Type */}
              <div>
                <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 block">Lender Type</Label>
                <div className="grid grid-cols-2 gap-2">
                  {[['PARTY', 'Individual / Party', '👤'], ['BANK', 'Bank / Institution', '🏦']].map(([val, lbl, icon]) => (
                    <button data-testid={`loan-create-lender-type-${val}`} key={val} onClick={() => set('lender_type', val)}
                      className={`p-3 rounded-xl border-2 text-left transition-all ${form.lender_type === val ? 'border-teal-500 bg-teal-50' : 'border-slate-200 hover:border-slate-300'}`}>
                      <div className="text-xl mb-1">{icon}</div>
                      <p className="text-xs font-bold text-slate-700">{lbl}</p>
                    </button>
                  ))}
                </div>
              </div>

              {/* Lender Selection */}
              {form.lender_type === 'BANK' ? (
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 block">Select Bank *</Label>
                  {lenders.banks.length === 0 ? (
                    <p className="text-sm text-slate-400 py-2">No banks configured. Add bank accounts in Settings.</p>
                  ) : (
                    <Select value={form.lender_bank_id} onValueChange={v => set('lender_bank_id', v)}>
                      <SelectTrigger data-testid="loan-create-bank-lender" className="rounded-xl"><SelectValue placeholder="Select bank…" /></SelectTrigger>
                      <SelectContent>
                        {lenders.banks.map(b => (
                          <SelectItem data-testid={`loan-create-lender-${b.id}`} key={b.id} value={b.id}>
                            <div><p className="font-semibold">{b.name}</p>{b.account_number && <p className="text-xs text-slate-400">A/C: {b.account_number}</p>}</div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
              ) : (
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2 block">Select Lender Party *</Label>
                  {lenders.parties.length === 0 ? (
                    <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs text-amber-700" data-testid="loan-create-no-lender">
                      Abhi koi lender nahi hai. Neeche naya lender jodiye (ya Parties me type "Lender").
                    </div>
                  ) : (
                    <SearchableSelect testId="loan-create-party-lender" value={form.lender_party_id} onChange={v => set('lender_party_id', v)} placeholder="Lender khojiye…"
                      options={lenders.parties.map(p => ({ value: p.id, label: p.name, subtitle: p.phone || '' }))} />
                  )}
                  {hasPermission('master_party') && <NewLenderInline onCreated={p => {
                    setLenders(prev => ({ ...prev, parties: [...prev.parties, { id: p.id, name: p.name, phone: p.phone || '', lender_type: 'PARTY' }] }));
                    set('lender_party_id', p.id);
                  }} />}
                </div>
              )}

              {lenderName && (
                <div className="bg-teal-50 border border-teal-200 rounded-xl p-3 flex items-center gap-2">
                  <Check className="w-4 h-4 text-teal-600 flex-shrink-0" />
                  <p className="text-sm font-semibold text-teal-700">{lenderName} selected</p>
                </div>
              )}
            </>
          )}

          {step === 2 && (
            <>
              <div>
                <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">Loan Name</Label>
                <Input data-testid="loan-create-name" value={form.loan_name || `${lenderName} Loan — ${form.start_date}`}
                  onChange={e => set('loan_name', e.target.value)} className="rounded-xl" placeholder="Auto-generated" />
              </div>
              <label className="block text-sm space-y-1">Principal basis<select data-testid="loan-create-basis" className="w-full border rounded p-2 bg-white" value={form.principal_basis} onChange={e => set('principal_basis', e.target.value)}><option value="drawdowns">Borrowing limit — debt starts on drawdown</option><option value="opening_balance">Existing opening debt — no new cash/bank receipt</option></select></label>
              <label className="block text-sm space-y-1">Site<select data-testid="loan-create-site" className="w-full border rounded p-2 bg-white" value={form.site_id} onChange={e => set('site_id', e.target.value)}><option value="">Company office</option>{(sites || []).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">Start Date *</Label>
                  <Input data-testid="loan-create-start" type="date" value={form.start_date} onChange={e => set('start_date', e.target.value)} className="rounded-xl" />
                </div>
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">{form.principal_basis === 'drawdowns' ? 'Borrowing limit' : 'Opening principal'} (₹) *</Label>
                  <Input data-testid="loan-create-principal" type="number" min="0.01" step="0.01" value={form.principal_amount} onChange={e => set('principal_amount', e.target.value)} className="rounded-xl" placeholder="e.g. 10000000" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">Interest Rate (% p.a.) *</Label>
                  <Input data-testid="loan-create-rate" type="number" min="0" step="0.01" value={form.interest_rate} onChange={e => set('interest_rate', e.target.value)} className="rounded-xl" placeholder="e.g. 12" />
                </div>
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">Frequency</Label>
                  <Select value={form.interest_frequency} onValueChange={v => set('interest_frequency', v)}>
                    <SelectTrigger data-testid="loan-create-frequency" className="rounded-xl"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {['MONTHLY', 'QUARTERLY', 'HALF_YEARLY', 'YEARLY'].map(f => <SelectItem key={f} value={f}>{f}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">Tenure (months)</Label>
                  <Input data-testid="loan-create-tenure" type="number" value={form.tenure_months} onChange={e => set('tenure_months', e.target.value)} className="rounded-xl" placeholder="Optional" />
                </div>
                <div>
                  <Label className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-1 block">Day Count</Label>
                  <Select value={form.day_count_convention} onValueChange={v => set('day_count_convention', v)}>
                    <SelectTrigger data-testid="loan-create-day-count" className="rounded-xl"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {['ACTUAL/365', 'ACTUAL/360', '30/360'].map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              </div>
              {form.interest_rate && form.principal_amount && (
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-3">
                  <p className="text-xs text-slate-500 mb-1">Estimated Monthly Interest</p>
                  <p className="text-lg font-black text-slate-800">
                    {fmt(parseFloat(form.principal_amount) * parseFloat(form.interest_rate) / 100 / 12)}
                  </p>
                  <p className="text-xs text-slate-400">= Principal × Rate/12</p>
                </div>
              )}
              <FormPhotos photos={photos} siteId={form.site_id} />
            </>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 pb-5 flex gap-3">
          {step === 2 && <Button data-testid="loan-create-back" variant="outline" onClick={() => setStep(1)} className="flex-1 rounded-xl"><ArrowLeft className="w-4 h-4 mr-1" />Back</Button>}
          {step === 1 ? (
            <Button data-testid="loan-create-next" onClick={() => setStep(2)} disabled={!(form.lender_bank_id || form.lender_party_id)}
              className="flex-1 rounded-xl bg-teal-600 hover:bg-teal-700 text-white">
              Next: Set Terms →
            </Button>
          ) : (
            <Button data-testid="loan-create-save" onClick={handleCreate} disabled={saving} className="flex-1 rounded-xl bg-teal-600 hover:bg-teal-700 text-white whitespace-normal h-auto py-2">
              {saving ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Check className="w-4 h-4 mr-2" />}
          Create & Generate Schedule
            </Button>
          )}
        </div>
    </ReportModal>
  );
};

// ── Loan Detail Panel ──────────────────────────────────────────────────────
const LoanDetail = ({ loanId, onBack }) => {
  const [loan, setLoan] = useState(null);
  const [activeTab, setActiveTab] = useState('schedule');
  const [schedule, setSchedule] = useState([]);
  const [disbursements, setDisbursements] = useState([]);
  const [payments, setPayments] = useState([]);
  const [audit, setAudit] = useState([]);
  const [periodFilter, setPeriodFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [editId, setEditId] = useState(null);
  const [editVal, setEditVal] = useState('');
  const [editReason, setEditReason] = useState('');
  const [disbForm, setDisbForm] = useState({ date: todayIST(), amount: '', remarks: '' });
  const [payForm, setPayForm] = useState({ date: todayIST(), amount_total: '', allocation_interest: '', remarks: '' });
  const [showDisbForm, setShowDisbForm] = useState(false);
  const [showPayForm, setShowPayForm] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadLoan = useCallback(async () => {
    try {
      const initial = await loanAPI.getLoanV2(loanId);
      if (initial.data.interest_contract_version === 2) { setLoan(initial.data); return; }
      const [lRes, sRes, dRes, pRes] = await Promise.all([
        loanAPI.getLoanV2(loanId),
        loanAPI.getSchedule(loanId, { period: periodFilter, status: statusFilter }),
        loanAPI.getDisbursements(loanId),
        loanAPI.getPayments(loanId),
      ]);
      setLoan(lRes.data);
      setSchedule(sRes.data.schedule || []);
      setDisbursements(dRes.data.disbursements || []);
      setPayments(pRes.data.payments || []);
    } catch { toast.error('Failed to load loan'); }
    finally { setLoading(false); }
  }, [loanId, periodFilter, statusFilter]);

  useEffect(() => { loadLoan(); }, [loadLoan]);

  const loadAudit = async () => {
    const r = await loanAPI.getAudit(loanId);
    setAudit(r.data.audit || []);
  };

  const handleOverride = async (schedId) => {
    if (!editReason.trim()) { toast.error('Reason is required'); return; }
    try {
      await loanAPI.overrideInterest(loanId, schedId, {
        interest_due_override: parseFloat(editVal),
        reason: editReason,
      });
      toast.success('Interest due updated');
      setEditId(null); setEditVal(''); setEditReason('');
      loadLoan();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const handleDisburse = async () => {
    if (!disbForm.amount) { toast.error('Enter amount'); return; }
    try {
      await loanAPI.addDisbursement(loanId, { ...disbForm, amount: parseFloat(disbForm.amount) });
      toast.success('Disbursement recorded');
      setShowDisbForm(false); setDisbForm({ date: todayIST(), amount: '', remarks: '' });
      loadLoan();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const handlePay = async () => {
    if (!payForm.amount_total) { toast.error('Enter amount'); return; }
    try {
      await loanAPI.addPayment(loanId, {
        ...payForm,
        amount_total: parseFloat(payForm.amount_total),
        allocation_interest: payForm.allocation_interest ? parseFloat(payForm.allocation_interest) : undefined,
      });
      toast.success('Payment recorded & allocated to schedule');
      setShowPayForm(false); setPayForm({ date: todayIST(), amount_total: '', allocation_interest: '', remarks: '' });
      loadLoan();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>;
  if (!loan) return <div className="text-center py-20 text-slate-400">Loan not found</div>;
  if (loan.interest_contract_version === 2) return <LoanLifecycleDetail initialLoan={loan} onBack={onBack} />;

  const stats = loan.stats || {};
  const tabs = [
    { id: 'schedule', label: 'Schedule', icon: Calendar },
    { id: 'transactions', label: 'Transactions', icon: CreditCard },
    { id: 'audit', label: 'Audit Trail', icon: FileText },
  ];

  return (
    <div className="space-y-5 animate-slide-in">
      {/* Back + Header */}
      <div className="flex items-center gap-3">
        <button onClick={onBack} className="p-2 rounded-xl bg-slate-100 hover:bg-slate-200 transition">
          <ArrowLeft className="w-4 h-4 text-slate-600" />
        </button>
        <div className="flex-1">
          <h2 className="text-lg font-black text-slate-800">{loan.loan_name}</h2>
          <div className="flex items-center gap-2 mt-0.5">
            <span className="text-sm text-slate-500">{loan.lender_display_name}</span>
            <span className="text-slate-300">•</span>
            <span className="text-sm text-slate-500">{loan.interest_rate}% p.a. {loan.interest_frequency}</span>
            <StatusBadge s={loan.status} />
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Principal', value: fmt(stats.principal_disbursed ?? loan.principal_amount), color: 'text-slate-800', bg: 'bg-slate-50 border-slate-200' },
          { label: 'Outstanding', value: fmt(stats.principal_outstanding ?? loan.principal_amount), color: 'text-rose-700', bg: 'bg-rose-50 border-rose-200' },
          { label: 'Interest Due', value: fmt(stats.interest_due_unpaid), color: 'text-amber-700', bg: 'bg-amber-50 border-amber-200' },
          { label: 'Interest Paid', value: fmt(stats.interest_paid_total), color: 'text-emerald-700', bg: 'bg-emerald-50 border-emerald-200' },
        ].map(item => (
          <div key={item.label} className={`rounded-xl p-3 border ${item.bg}`}>
            <p className="text-[9px] uppercase tracking-wider text-slate-400 font-semibold mb-1">{item.label}</p>
            <p className={`text-base font-black ${item.color}`}>{item.value}</p>
          </div>
        ))}
      </div>

      {stats.next_due_date && (
        <div className="flex items-center gap-2 bg-amber-50 border border-amber-200 rounded-xl px-4 py-2.5">
          <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0" />
          <p className="text-sm text-amber-700 font-semibold">Next interest due: <strong>{stats.next_due_date}</strong></p>
          <button onClick={() => setShowPayForm(true)} className="ml-auto text-xs font-bold text-teal-700 bg-teal-100 hover:bg-teal-200 px-3 py-1 rounded-full transition">
            Pay Now
          </button>
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-2">
        <Button size="sm" variant="outline" onClick={() => setShowDisbForm(!showDisbForm)} className="rounded-xl">
          <Plus className="w-3.5 h-3.5 mr-1" />Disbursement
        </Button>
        <Button size="sm" variant="outline" onClick={() => setShowPayForm(!showPayForm)} className="rounded-xl">
          <DollarSign className="w-3.5 h-3.5 mr-1" />Record Payment
        </Button>
        <Button size="sm" variant="outline" onClick={loadLoan} className="rounded-xl">
          <RefreshCw className="w-3.5 h-3.5 mr-1" />Refresh
        </Button>
      </div>

      {/* Disbursement form */}
      {showDisbForm && (
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3">
          <h4 className="text-sm font-bold text-slate-700">Add Disbursement</h4>
          <div className="grid grid-cols-2 gap-3">
            <div><Label className="text-xs text-slate-500 mb-1 block">Date</Label><Input type="date" value={disbForm.date} onChange={e => setDisbForm(p => ({ ...p, date: e.target.value }))} className="rounded-lg text-sm" /></div>
            <div><Label className="text-xs text-slate-500 mb-1 block">Amount (₹)</Label><Input type="number" value={disbForm.amount} onChange={e => setDisbForm(p => ({ ...p, amount: e.target.value }))} className="rounded-lg text-sm" placeholder="Amount" /></div>
          </div>
          <Input value={disbForm.remarks} onChange={e => setDisbForm(p => ({ ...p, remarks: e.target.value }))} className="rounded-lg text-sm" placeholder="Remarks (optional)" />
          <div className="flex gap-2">
            <Button size="sm" onClick={handleDisburse} className="rounded-lg bg-teal-600 hover:bg-teal-700 text-white"><Check className="w-3.5 h-3.5 mr-1" />Save</Button>
            <Button size="sm" variant="outline" onClick={() => setShowDisbForm(false)} className="rounded-lg">Cancel</Button>
          </div>
        </div>
      )}

      {/* Payment form */}
      {showPayForm && (
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3">
          <h4 className="text-sm font-bold text-slate-700">Record Interest Payment</h4>
          <div className="grid grid-cols-2 gap-3">
            <div><Label className="text-xs text-slate-500 mb-1 block">Date</Label><Input type="date" value={payForm.date} onChange={e => setPayForm(p => ({ ...p, date: e.target.value }))} className="rounded-lg text-sm" /></div>
            <div><Label className="text-xs text-slate-500 mb-1 block">Total Amount (₹)</Label><Input type="number" value={payForm.amount_total} onChange={e => setPayForm(p => ({ ...p, amount_total: e.target.value }))} className="rounded-lg text-sm" placeholder="Total paid" /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><Label className="text-xs text-slate-500 mb-1 block">Interest Allocation (₹)</Label><Input type="number" value={payForm.allocation_interest} onChange={e => setPayForm(p => ({ ...p, allocation_interest: e.target.value }))} className="rounded-lg text-sm" placeholder="Default = total" /></div>
            <div><Label className="text-xs text-slate-500 mb-1 block">Remarks</Label><Input value={payForm.remarks} onChange={e => setPayForm(p => ({ ...p, remarks: e.target.value }))} className="rounded-lg text-sm" placeholder="Optional" /></div>
          </div>
          <p className="text-xs text-slate-400">Payment will be auto-allocated to oldest unpaid schedule period.</p>
          <div className="flex gap-2">
            <Button size="sm" onClick={handlePay} className="rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white"><Check className="w-3.5 h-3.5 mr-1" />Record & Allocate</Button>
            <Button size="sm" variant="outline" onClick={() => setShowPayForm(false)} className="rounded-lg">Cancel</Button>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-1 border-b border-slate-200">
        {tabs.map(tab => (
          <button key={tab.id} onClick={() => { setActiveTab(tab.id); if (tab.id === 'audit') loadAudit(); }}
            className={`flex items-center gap-1.5 px-3 py-2.5 text-xs font-bold transition border-b-2 -mb-px ${activeTab === tab.id ? 'border-teal-500 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-700'}`}>
            <tab.icon className="w-3.5 h-3.5" />{tab.label}
          </button>
        ))}
      </div>

      {/* Schedule Tab */}
      {activeTab === 'schedule' && (
        <div>
          {/* Filters */}
          <div className="flex gap-2 mb-3 flex-wrap">
            <Select value={periodFilter} onValueChange={v => setPeriodFilter(v === "all" ? "" : v)}>
              <SelectTrigger className="w-28 text-xs rounded-lg h-8"><SelectValue placeholder="Period" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Time</SelectItem>
                <SelectItem value="1Y">Last 1 Year</SelectItem>
                <SelectItem value="2Y">Last 2 Years</SelectItem>
                <SelectItem value="3Y">Last 3 Years</SelectItem>
              </SelectContent>
            </Select>
            <Select value={statusFilter} onValueChange={v => setStatusFilter(v === "all" ? "" : v)}>
              <SelectTrigger className="w-28 text-xs rounded-lg h-8"><SelectValue placeholder="Status" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                {['DUE', 'PARTIAL', 'PAID', 'UPCOMING'].map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>

          {/* Schedule table */}
          <div className="rounded-xl border border-slate-200 overflow-hidden">
            <div className="grid grid-cols-12 gap-0 bg-slate-700 px-3 py-2 text-[10px] font-bold text-white uppercase tracking-wider">
              <div className="col-span-3">Period</div>
              <div className="col-span-2 text-right">System Calc</div>
              <div className="col-span-3 text-right">Due (Final)</div>
              <div className="col-span-2 text-right">Paid</div>
              <div className="col-span-2 text-center">Status</div>
            </div>
            {schedule.length === 0 && (
              <div className="text-center py-8 text-slate-400 text-sm">No schedule entries. Try refreshing.</div>
            )}
            {schedule.map((e, i) => (
              <div key={e.id} className={`grid grid-cols-12 gap-0 px-3 py-2.5 border-b border-slate-100 ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50/50'}`}>
                <div className="col-span-3">
                  <p className="text-xs font-semibold text-slate-700">{e.period_start_date?.slice(0, 7)}</p>
                  <p className="text-[10px] text-slate-400">Due: {e.due_date}</p>
                </div>
                <div className="col-span-2 text-right">
                  <p className="text-xs text-slate-500">{fmt(e.interest_due_system)}</p>
                  {e.interest_due_override !== null && e.interest_due_override !== undefined && (
                    <p className="text-[9px] text-amber-600">Overridden</p>
                  )}
                </div>
                <div className="col-span-3 text-right">
                  {editId === e.id ? (
                    <div className="space-y-1">
                      <Input value={editVal} onChange={ev => setEditVal(ev.target.value)}
                        className="text-xs h-6 rounded px-1.5 text-right w-full" type="number" />
                      <Input value={editReason} onChange={ev => setEditReason(ev.target.value)}
                        className="text-xs h-6 rounded px-1.5 w-full" placeholder="Reason (required)" />
                      <div className="flex gap-1 justify-end">
                        <button onClick={() => handleOverride(e.id)} className="text-[9px] bg-teal-600 text-white px-2 py-0.5 rounded">Save</button>
                        <button onClick={() => setEditId(null)} className="text-[9px] bg-slate-200 text-slate-600 px-2 py-0.5 rounded">×</button>
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-center justify-end gap-1">
                      <p className="text-xs font-bold text-slate-800">{fmt(e.interest_due_final)}</p>
                      {e.status !== 'PAID' && (
                        <button onClick={() => { setEditId(e.id); setEditVal(e.interest_due_final); setEditReason(''); }}
                          className="p-0.5 hover:bg-slate-200 rounded transition opacity-50 hover:opacity-100">
                          <Pencil className="w-2.5 h-2.5 text-slate-500" />
                        </button>
                      )}
                    </div>
                  )}
                </div>
                <div className="col-span-2 text-right">
                  <p className="text-xs text-emerald-600">{fmt(e.interest_paid)}</p>
                </div>
                <div className="col-span-2 flex items-center justify-center">
                  <StatusBadge s={e.status} />
                </div>
              </div>
            ))}
          </div>
          <p className="text-xs text-slate-400 mt-2 text-center">
            Click <Pencil className="w-2.5 h-2.5 inline" /> to edit interest due (requires reason for audit)
          </p>
        </div>
      )}

      {/* Transactions Tab */}
      {activeTab === 'transactions' && (
        <div className="space-y-4">
          <div>
            <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Disbursements</h4>
            <div className="rounded-xl border border-slate-200 overflow-hidden">
              {disbursements.length === 0 ? (
                <p className="text-center py-6 text-slate-400 text-sm">No disbursements yet</p>
              ) : disbursements.map((d, i) => (
                <div key={d.id} className={`flex items-center justify-between px-4 py-3 border-b border-slate-100 ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50'}`}>
                  <div><p className="text-sm font-semibold text-slate-800">{d.date}</p>{d.remarks && <p className="text-xs text-slate-400">{d.remarks}</p>}</div>
                  <p className="text-sm font-black text-slate-800">+{fmt(d.amount)}</p>
                </div>
              ))}
            </div>
          </div>
          <div>
            <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">Interest Payments</h4>
            <div className="rounded-xl border border-slate-200 overflow-hidden">
              {payments.length === 0 ? (
                <p className="text-center py-6 text-slate-400 text-sm">No payments yet</p>
              ) : payments.map((p, i) => (
                <div key={p.id} className={`flex items-center justify-between px-4 py-3 border-b border-slate-100 ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50'}`}>
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-slate-800">{p.date}</p>
                      {p.source_payment_id && <span className="text-[9px] font-bold px-1.5 py-0.5 rounded-full bg-blue-100 text-blue-700 border border-blue-200">via Payment Module</span>}
                    </div>
                    <p className="text-xs text-slate-400">Int: {fmt(p.allocation_interest)} | Principal: {fmt(p.allocation_principal)}</p>
                    {p.remarks && <p className="text-xs text-slate-400">{p.remarks}</p>}
                  </div>
                  <p className="text-sm font-black text-rose-600">-{fmt(p.amount_total)}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Audit Tab */}
      {activeTab === 'audit' && (
        <div className="rounded-xl border border-slate-200 overflow-hidden">
          {audit.length === 0 ? (
            <p className="text-center py-8 text-slate-400 text-sm">No manual overrides yet</p>
          ) : audit.map((a, i) => (
            <div key={a.id} className={`px-4 py-3 border-b border-slate-100 ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50'}`}>
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs text-slate-500">{a.changed_at?.slice(0, 16).replace('T', ' ')}</p>
                  <p className="text-sm font-semibold text-slate-700">Interest: {fmt(a.old_value)} → {fmt(a.new_value)}</p>
                  <p className="text-xs text-slate-500 mt-0.5">Reason: <span className="text-slate-700">{a.reason}</span></p>
                </div>
                <p className="text-xs text-slate-400">{a.changed_by_name}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// ── Main Loans Page ────────────────────────────────────────────────────────
const LOAN_REJECTED = ['loan_disbursements_v2', 'loan_payments_v2', 'loan_rate_events'];

const LoansPage = () => {
  const [sourceParams, setSourceParams] = useSearchParams();
  const navigate = useNavigate();
  const requestedSource = sourceParams.get('source');
  const { hasPermission } = useAuth();
  const [loans, setLoans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [selectedLoanId, setSelectedLoanId] = useState(requestedSource);
  useEffect(() => { setSelectedLoanId(requestedSource); }, [requestedSource]);
  const [statusFilter, setStatusFilter] = useState('active');
  const [rejectedPick, setRejectedPick] = useState(() => rejectedPickFromUrl(LOAN_REJECTED));
  const [search, setSearch] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [cursorStack, setCursorStack] = useState([{}]);
  const [nextCursor, setNextCursor] = useState(null);
  const [query, setQuery] = useState('');
  useEffect(() => { const timer = setTimeout(() => { setQuery(search); setCursorStack([{}]); }, 300); return () => clearTimeout(timer); }, [search]);

  const loadLoans = useCallback(async () => {
    setLoading(true);
    try {
      const r = await loanAPI.getLoansV2({ status: statusFilter || undefined, search: query || undefined, date_from: dateFrom || undefined, date_to: dateTo || undefined, ...cursorStack[cursorStack.length - 1] });
      setLoans(r.data.loans || []);
      setNextCursor(r.data.next_cursor);
    } catch { toast.error('Failed to load loans'); }
    finally { setLoading(false); }
  }, [statusFilter, query, dateFrom, dateTo, cursorStack]);

  useEffect(() => { loadLoans(); }, [loadLoans]);

  if (selectedLoanId) return <LoanDetail loanId={selectedLoanId} onBack={() => { setSourceParams({}); setSelectedLoanId(null); loadLoans(); }} />;

  const filtered = loans;

  return (
    <div className="min-w-0 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#e0f2fe 50%,#f8fafc 100%)' }} data-testid="loans-page">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent="#0d9488" shadow="13,148,136">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#0d9488,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(13,148,136,0.3)' }}>
                <Landmark style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="loans-title">Loans & Interest<RejectedBadges modules={LOAN_REJECTED} onShow={setRejectedPick} active={rejectedPick} /></h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>Auto-scheduled interest · {filtered.length} loan{filtered.length !== 1 ? 's' : ''}</p>
              </div>
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }}>
            <DriveShortcut root="loans" label="Loans ka Drive folder" />
            <button type="button" onClick={() => navigate('/loans/statements')} data-testid="loans-statements-btn"
              style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0f766e', borderRadius: 10, cursor: 'pointer', background: '#fff', border: '1px solid rgba(13,148,136,0.3)' }}>
              <FileText style={{ width: 13, height: 13 }} />Monthly Lender Statements
            </button>
            {hasPermission('finance.loan.create') && (
              <button onClick={() => setShowCreate(true)} data-testid="new-loan-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#0d9488,#0891b2)', border: 'none', boxShadow: '0 4px 12px rgba(13,148,136,0.3)' }}>
                <Plus style={{ width: 13, height: 13 }} />New Loan
              </button>
            )}
            </div>
          </div>
        </FloatCard>

        {/* Filters — Status + Search + Date (client-side) */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
            <div style={{ flex: '1 1 200px', minWidth: 180 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Search</label>
              <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search lender or loan…"
                data-testid="loan-search"
                style={{ width: '100%', height: 36, paddingLeft: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Status</label>
              <Select value={statusFilter || 'all'} onValueChange={v => { setStatusFilter(v === "all" ? "" : v); setCursorStack([{}]); }}>
                <SelectTrigger className="h-9 w-32" data-testid="loan-status-filter"><SelectValue placeholder="Status" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="closed">Closed</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>From</label>
              <input type="date" value={dateFrom} onChange={e => { setDateFrom(e.target.value); setCursorStack([{}]); }}
                data-testid="loan-date-from"
                style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>To</label>
              <input type="date" value={dateTo} onChange={e => { setDateTo(e.target.value); setCursorStack([{}]); }}
                data-testid="loan-date-to"
                style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
          </div>
        </FloatCard>

        {/* Loan cards */}
        {rejectedPick ? <RejectedRows module={rejectedPick} onClose={() => setRejectedPick('')} onOpen={r => setSelectedLoanId(r.parent_id)} /> : loading ? (
          <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>
        ) : filtered.length === 0 ? (
          <FloatCard bg="linear-gradient(145deg,#f0fdfa,#e0f2fe)" accent="#0d9488" shadow="13,148,136">
            <div style={{ padding: '48px 20px', textAlign: 'center' }}>
              <Landmark style={{ width: 48, height: 48, color: '#94a3b8', margin: '0 auto 12px' }} />
              <p style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>No loans found</p>
              <p style={{ fontSize: 12, color: '#94a3b8', margin: '4px 0 0' }}>Create your first loan to start tracking interest</p>
            </div>
          </FloatCard>
        ) : (
          <div className="space-y-3">
          {filtered.map(loan => (
            <div key={loan.id} data-testid={`loan-card-${loan.id}`} role="button" tabIndex={0} onKeyDown={e => e.key === 'Enter' && setSelectedLoanId(loan.id)}
              onClick={() => setSelectedLoanId(loan.id)}
              className="bg-white border border-slate-200 rounded-2xl p-4 hover:border-teal-300 hover:shadow-md transition-all cursor-pointer group">
              <div className="flex flex-wrap items-start justify-between gap-2 mb-3">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center flex-shrink-0">
                    {loan.lender_type === 'BANK' ? <Building2 className="w-5 h-5 text-white" /> : <Landmark className="w-5 h-5 text-white" />}
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-black text-slate-800 group-hover:text-teal-700 transition break-words" data-testid={`loan-name-${loan.id}`}>{loan.loan_name}</p>
                    <p className="text-xs text-slate-500">{loan.lender_display_name} · {loan.loan_no}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge s={loan.status} />
                  {loan.next_due_date && loan.next_due_date <= todayIST() && (
                    <span className="text-[9px] font-bold bg-red-100 text-red-700 px-2 py-0.5 rounded-full border border-red-200">OVERDUE</span>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="bg-slate-50 rounded-xl p-2.5">
                  <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-0.5">Principal outstanding</p>
                  <p data-testid={`loan-list-principal-${loan.id}`} className="text-sm font-black text-slate-800 break-words">{fmt(loan.outstanding_amount ?? loan.principal_amount)}</p>
                </div>
                <div className="bg-amber-50 rounded-xl p-2.5">
                  <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-0.5">Interest Due</p>
                  <p className={`text-sm font-black ${loan.interest_due_unpaid > 0 ? 'text-amber-700' : 'text-slate-500'}`}>{fmt(loan.interest_due_unpaid)}</p>
                </div>
                <div className="bg-emerald-50 rounded-xl p-2.5">
                  <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-0.5">Interest Paid</p>
                  <p className="text-sm font-black text-emerald-700">{fmt(loan.interest_paid_total)}</p>
                </div>
                <div className="bg-rose-50 rounded-xl p-2.5">
                  <p className="text-[9px] text-slate-400 uppercase tracking-wider mb-0.5">Next Due</p>
                  <p className="text-sm font-black text-rose-700">{loan.next_due_date || '—'}</p>
                </div>
              </div>

              <div className="flex items-center justify-between mt-2.5 pt-2.5 border-t border-slate-100">
                <p className="text-xs text-slate-400">
                  {loan.interest_rate}% p.a. · {loan.interest_frequency} · Since {loan.start_date}
                </p>
                <p className="text-xs font-bold text-teal-600 group-hover:underline">View Details →</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {!rejectedPick && <div className="flex gap-3 items-center"><Button variant="outline" size="sm" data-testid="loan-list-previous" disabled={loading || cursorStack.length === 1} onClick={() => setCursorStack(p => p.slice(0, -1))}>Previous</Button><span className="text-xs" data-testid="loan-list-page">Page {cursorStack.length}</span><Button variant="outline" size="sm" data-testid="loan-list-next" disabled={loading || !nextCursor} onClick={() => setCursorStack(p => [...p, nextCursor])}>Next</Button></div>}
      {showCreate && <CreateLoanModal onClose={() => setShowCreate(false)} onCreated={() => { setShowCreate(false); setCursorStack([{}]); loadLoans(); }} />}
      </div>
    </div>
  );
};

export default LoansPage;
