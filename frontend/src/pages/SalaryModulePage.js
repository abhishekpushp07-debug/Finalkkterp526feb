import React, { useState, useEffect, useCallback } from 'react';
import { DriveShortcut } from '../components/drive/DriveShortcut';
import { GlobalHistoryButton } from '../components/access/GlobalHistory';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { Users, Plus, Loader2, Edit2, Trash2, ArrowLeft, DollarSign, Play, CreditCard, FileText, BarChart3, ChevronRight, X, UserPlus, Briefcase, Save, CalendarCheck, Landmark, Send } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import { SalaryBankField } from '../components/SalaryBankField';
import { SourcePositionReport } from '../components/reports/SourcePositionReport';
import { SalaryReportView } from '../components/salary/SalaryReportView';
import { SALARY_REPORT_VIEWS, filterLabels } from '../components/salary/salaryReportConfig';
import axios from '../services/managedAxios';
import { StaffLedgerView } from '../components/salary/StaffLedgerView';
import { SlipLines } from '../components/salary/SlipLines';
import { EditSlipDialog } from '../components/salary/EditSlipDialog';
import { MissingSlipsBanner } from '../components/salary/MissingSlipsBanner';
import { AutoSlipsCard } from '../components/salary/AutoSlipsCard';
import { SlipEditButton } from '../components/salary/SlipEditButton';
import { SlipActions, slipStateWord } from '../components/salary/SlipActions';
import { DepositSalaryTdsButton } from '../components/tds/DepositSalaryTdsButton';
import { SlipPdfButtons } from '../components/salary/SlipPdfButtons';
import { CompanyLogoButton } from '../components/salary/CompanyLogoButton';
import { SalaryOptionsFields, BLANK_OPTIONS, optionsOf, optionsPayload, optionsError, optionTags } from '../components/salary/SalaryOptionsFields';
import { cleanPan, panError } from '../components/parties/panRule';
import { formatLedgerMoney } from '../components/ledger/ledgerFormat';
import { todayIST } from '../utils/istDate';

// Salary amounts carry paise; never round them for display.
const formatCurrency = value => formatLedgerMoney(value ?? 0);
import { SalaryPayoutReverseDialog } from '../components/salary/SalaryPayoutReverseDialog';
import { SalaryPayoutEditDialog } from '../components/salary/SalaryPayoutEditDialog';
import { ScopedControl } from '../components/access/ScopedControl';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';
import { CashWalletPicker } from '../components/wallet/CashWalletPicker';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { RejectedBadges } from '../components/RejectedBadge';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { FIT_DIALOG, FIT_FOOTER, StaffPayeeBank, StaffBankMaster, SlipsState, hasRows, saveOff, missingPayBox, upiError } from '../components/salary/SalaryPayParts';
import { ListPager } from '../components/common/ListPager';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';


const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// ═══ SALARY HOME (Navigation Hub + KPIs) ═══
const SalaryHomePage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [kpis, setKpis] = useState(null);
  const [siteIds, setSiteIds] = useState([]);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [made, setMade] = useState(0);

  const loadKpis = useCallback(() => {
    const params = {};
    if (siteIds.length) params.site_id = siteIds.join(',');
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    api.get('/api/salary-v2/home-kpis', { params }).then(r => setKpis(r.data)).catch(() => {});
  }, [siteIds, dateFrom, dateTo]);
  useEffect(() => { loadKpis(); }, [loadKpis]);

  const presets = [
    { label: 'This Month', fn: () => { const n=new Date(); setDateFrom(`${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`); setDateTo(todayIST()); }},
    { label: '1 Year', fn: () => { const n=new Date(); setDateFrom(`${n.getFullYear()-1}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`); setDateTo(todayIST()); }},
    { label: 'This FY', fn: () => { const n=new Date(); const fy=n.getMonth()>=3?n.getFullYear():n.getFullYear()-1; setDateFrom(`${fy}-04-01`); setDateTo(todayIST()); }},
  ];

  const modules = [
    { path: '/salary/staff', icon: Users, label: 'Staff Master', desc: 'Create & manage staff with site allocation', color: 'bg-blue-600' },
    { path: '/salary/haazri', icon: CalendarCheck, label: 'Haazri', desc: 'Daily staff ki roz ki haazri (P / A / Aadha din)', color: 'bg-green-600' },
    { path: '/salary/payroll', icon: Play, label: 'Payroll Run', desc: 'Generate salary slips for a month', color: 'bg-emerald-600' },
    { path: '/salary/slips', icon: FileText, label: 'Salary Slips', desc: 'View, edit & manage salary slips', color: 'bg-amber-600' },
    { path: '/salary/payments', icon: CreditCard, label: 'Payments', desc: 'Record salary payments (partial allowed)', color: 'bg-purple-600' },
    { path: '/salary/send', icon: Send, label: 'Slips bhejiye', desc: 'WhatsApp par ek tap me har staff ko slip (free)', color: 'bg-green-700' },
    { path: '/salary/bank-file', icon: Landmark, label: 'Bank file', desc: 'Axis / SBI bulk salary file, phir "Bank ne pay kiya"', color: 'bg-orange-600' },
    { path: '/salary/ledger', icon: DollarSign, label: 'Staff Ledger', desc: 'Staff-wise salary dues & payments', color: 'bg-teal-600' },
    { path: '/salary/reports', icon: BarChart3, label: 'Reports', desc: '10 reports incl. CTC', color: 'bg-red-600' },
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="salary-home">
      <div className="flex items-center gap-3">
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600"><Briefcase className="w-6 h-6 text-white" /></div>
        <div><h1 className="text-2xl font-bold text-slate-900">Salary Module</h1><p className="text-sm text-slate-500">Staff master, payroll, payments, ledgers & reports</p></div>
        <DriveShortcut root="salary" label="Salary ka Drive folder" />
      </div>
      <MissingSlipsBanner api={api} onMade={() => setMade(n => n + 1)} />
      <AutoSlipsCard api={api} version={made} />

      {/* KPI Filters */}
      <div className="bg-white border border-slate-200 rounded-xl p-3 flex flex-wrap items-end gap-3">
        <div className="w-48"><label className="text-[10px] text-slate-500 block mb-1">Site</label>
          <MultiSelectDropdown options={(sites||[]).map(s=>({value:s.id,label:s.name}))} selected={siteIds} onChange={setSiteIds} placeholder="All Sites" allLabel="All Sites" /></div>
        {presets.map(p=><button key={p.label} type="button" onClick={p.fn} className="px-3 py-1.5 text-xs bg-slate-100 hover:bg-teal-100 rounded-lg">{p.label}</button>)}
        <div><label className="text-[10px] text-slate-500 block mb-1">From</label><Input type="date" className="h-8 text-xs w-36" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} /></div>
        <div><label className="text-[10px] text-slate-500 block mb-1">To</label><Input type="date" className="h-8 text-xs w-36" value={dateTo} onChange={e=>setDateTo(e.target.value)} /></div>
      </div>

      {/* 4 KPIs */}
      {kpis && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl p-5 text-white" data-testid="kpi-ctc">
            <p className="text-xs opacity-80">Cost to Company</p><p className="text-2xl font-bold mt-1">{formatCurrency(kpis.cost_to_company)}</p>
            <p className="text-[10px] opacity-60 mt-1">Total salary payments made</p></div>
          <div className="bg-gradient-to-br from-red-500 to-pink-600 rounded-xl p-5 text-white" data-testid="kpi-dues">
            <p className="text-xs opacity-80">Total Salary Dues</p><p className="text-2xl font-bold mt-1">{formatCurrency(kpis.total_dues)}</p>
            <p className="text-[10px] opacity-60 mt-1">Pending dues only (advance not deducted)</p></div>
          <div className="bg-gradient-to-br from-amber-500 to-orange-600 rounded-xl p-5 text-white" data-testid="kpi-advance">
            <p className="text-xs opacity-80">Advance Salary</p><p className="text-2xl font-bold mt-1">{formatCurrency(kpis.advance_salary)}</p>
            <p className="text-[10px] opacity-60 mt-1">Over-payments to staff</p></div>
          <div className="bg-gradient-to-br from-teal-500 to-cyan-600 rounded-xl p-5 text-white" data-testid="kpi-staff">
            <p className="text-xs opacity-80">No. of Staff</p><p className="text-2xl font-bold mt-1">{kpis.staff_count}</p>
            <p className="text-[10px] opacity-60 mt-1">Active staff in scope</p></div>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">{modules.map(m => (
        <button key={m.path} onClick={() => navigate(m.path)} data-access-permission={`finance.salary.${m.path === '/salary/payroll' ? 'create' : 'view'}`} className="text-left p-5 rounded-xl border border-slate-200 bg-white hover:shadow-lg transition-all group" data-testid={`salary-nav-${m.label.toLowerCase().replace(/\s/g, '-')}`}>
          <div className="flex items-center justify-between mb-3"><div className={`p-2 rounded-lg ${m.color}`}><m.icon className="w-5 h-5 text-white" /></div><ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" /></div>
          <h3 className="font-bold text-sm text-slate-900">{m.label}</h3><p className="text-xs text-slate-500 mt-1">{m.desc}</p>
        </button>
      ))}</div>
    </div>
    </div>
  );
};

const partyOf = (staff, id) => (staff.find(s => s.id === id) || {}).masters_party_id;
// Plan 12 Dec A5: the bank account typed in Staff edit is added to his Individual only after the staff itself is saved.
// R-BUG-349: false when it did not get added, so the form stays open with the account still typed (Save again adds it).
const addStaffBank = async (partyId, bank) => {
  try { toast.success((await api.post(`/api/parties/${partyId}/bank-accounts`, bank)).data.message); return true; }
  catch (e) {
    toast.error(`Staff save hua, par bank account nahi juda: ${typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Save dobara dabaiye'}`);
    return false;
  }
};
// Cash goes from a wallet to no account; bank / UPI from a company bank to the staff's own account.
const slipPayBody = (slip, f, cash) => ({ slip_id: slip.id, ...f, bank_account_id: cash ? null : f.bank_account_id,
  pay_from_wallet_id: cash ? (f.pay_from_wallet_id || null) : null, party_bank_account_id: cash ? null : (f.party_bank_account_id || null) });

// ═══ STAFF MASTER ═══
const staffFormProblem = form => optionsError(form) || panError(form.pan) || upiError(form.upi);

const StaffMasterPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [staff, setStaff] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState({ name: '', phone: '', designation: '', salary_type: 'monthly', base_salary: 0, pan: '', site_allocations: [], ...BLANK_OPTIONS });
  const [saving, setSaving] = useState(false);

  const loadStaff = useCallback(() => {
    setLoading(true);
    api.get('/api/salary-v2/staff').then(r => setStaff(r.data?.staff || [])).catch(() => toast.error('Failed to load staff')).finally(() => setLoading(false));
  }, []);
  useEffect(() => { loadStaff(); }, [loadStaff]);

  const openCreate = () => { setEditId(null); setForm({ name: '', phone: '', designation: '', salary_type: 'monthly', base_salary: 0, pan: '', upi: '', new_bank: null, joining_date: '', advance_recovery_monthly: '', site_allocations: [{ site_id: '', allocation_pct: 100, effective_from: todayIST() }], ...BLANK_OPTIONS }); setShowForm(true); };
  const openEdit = (s) => { setEditId(s.id); setForm({ name: s.name, phone: s.phone || '', designation: s.designation || '', salary_type: s.salary_type || 'monthly', base_salary: s.base_salary || 0, pan: s.pan || '', upi: s.bank_details?.upi || '', new_bank: null, joining_date: s.joining_date || '', advance_recovery_monthly: s.advance_recovery_monthly || '', site_allocations: s.site_allocations?.length ? s.site_allocations : [{ site_id: '', allocation_pct: 100 }], ...optionsOf(s) }); setShowForm(true); };

  const handleSave = async () => {
    if (!form.name) { toast.error('Name required'); return; }
    const validAllocs = form.site_allocations.filter(a => a.site_id);
    if (!validAllocs.length) { toast.error('At least one site allocation required'); return; }
    const optionProblem = staffFormProblem(form);
    if (optionProblem) { toast.error(optionProblem); return; }
    setSaving(true);
    try {
      const { upi, new_bank: newBank, ...rest } = form;
      const payload = { ...rest, ...optionsPayload(form), joining_date: form.joining_date || null, advance_recovery_monthly: parseFloat(form.advance_recovery_monthly) || 0,
        site_allocations: validAllocs, bank_details: { upi: upi.trim() } };
      if (editId) {
        await api.put(`/api/salary-v2/staff/${editId}`, payload);
        toast.success('Staff updated');
        if (newBank && !(await addStaffBank(partyOf(staff, editId), newBank))) { loadStaff(); return; }   // form stays open
      } else {
        await api.post('/api/salary-v2/staff', payload);
        toast.success('Staff created');
      }
      setShowForm(false);
      loadStaff();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this staff?')) return;
    await api.delete(`/api/salary-v2/staff/${id}`);
    toast.success('Deleted');
    loadStaff();
  };

  const addAlloc = () => setForm(f => ({ ...f, site_allocations: [...f.site_allocations, { site_id: '', allocation_pct: 0 }] }));
  const removeAlloc = (i) => setForm(f => ({ ...f, site_allocations: f.site_allocations.filter((_, idx) => idx !== i) }));
  const updateAlloc = (i, field, val) => setForm(f => { const a = [...f.site_allocations]; a[i] = { ...a[i], [field]: val }; return { ...f, site_allocations: a }; });

  const siteName = (id) => (sites || []).find(s => s.id === id)?.name || id;
  const allocTotal = form.site_allocations.reduce((s, a) => s + (parseFloat(a.allocation_pct) || 0), 0);

  return (
    <div className="space-y-5" data-testid="staff-master-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/salary')} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2 rounded-lg bg-blue-600"><Users className="w-5 h-5 text-white" /></div>
          <div><h1 className="text-xl font-bold text-slate-900">Staff Master</h1><p className="text-xs text-slate-500">{staff.length} staff members</p></div>
        </div>
        <Button onClick={openCreate} className="bg-blue-600 hover:bg-blue-700" data-testid="add-staff-btn"><UserPlus className="w-4 h-4 mr-2" />Add Staff</Button>
      </div>

      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <table className="w-full text-sm" data-testid="staff-table">
            <thead className="bg-slate-800 text-white text-xs">
              <tr>
                <th className="p-3 text-left">Name</th><th className="p-3">Designation</th><th className="p-3">Type</th>
                <th className="p-3 text-right">Base Salary</th><th className="p-3">Site(s)</th><th className="p-3">Salary options</th><th className="p-3"></th>
              </tr>
            </thead>
            <tbody>
              {staff.map(s => (
                <tr key={s.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-3 font-medium text-slate-800">{s.name}<br/><span className="text-[10px] text-slate-400">{s.phone}</span></td>
                  <td className="p-3 text-center text-xs">{s.designation}</td>
                  <td className="p-3 text-center"><span className="px-2 py-0.5 rounded-full text-[10px] bg-slate-100">{s.salary_type}</span></td>
                  <td className="p-3 text-right font-mono font-semibold">{formatCurrency(s.base_salary)}</td>
                  <td className="p-3 text-xs">{(s.site_allocations || []).map((a, i) => <div key={i}>{siteName(a.site_id)} ({a.allocation_pct}%)</div>)}</td>
                  <td className="p-3 text-center text-xs" data-testid={`staff-options-${s.id}`}>{optionTags(s).map(tag => <div key={tag}>{tag}</div>)}</td>
                  <td className="p-3">
                    <div className="flex gap-1">
                      <Button variant="ghost" size="icon" data-testid={`edit-staff-${s.id}`} data-access-permission="finance.salary.edit" aria-label="Edit staff" onClick={() => openEdit(s)}><Edit2 className="w-3.5 h-3.5" /></Button>
                      <Button variant="ghost" size="icon" data-testid={`delete-staff-${s.id}`} data-access-permission="finance.salary.delete" aria-label="Delete staff" onClick={() => handleDelete(s.id)}><Trash2 className="w-3.5 h-3.5" /></Button>
                    </div>
                  </td>
                </tr>
              ))}
              {staff.length === 0 && <tr><td colSpan={7} className="p-8 text-center text-slate-400">No staff. Click "Add Staff" to start.</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {/* Staff Form Dialog */}
      <Dialog open={showForm} onOpenChange={setShowForm}>
        <DialogContent data-testid="staff-form-dialog" className={`sm:max-w-lg ${FIT_DIALOG} [&>*]:min-w-0`} style={{ width: 'min(32rem, calc(100vw - 2rem))' }}>
          <DialogHeader><DialogTitle>{editId ? 'Edit Staff' : 'Add New Staff'}</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">Name *</label><Input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} data-testid="staff-name" /></div>
              <div><label className="text-xs text-slate-500">Phone</label><Input value={form.phone} onChange={e => setForm(f => ({ ...f, phone: e.target.value }))} data-testid="staff-phone" /></div>
              <div><label className="text-xs text-slate-500">Designation</label><Input value={form.designation} onChange={e => setForm(f => ({ ...f, designation: e.target.value }))} data-testid="staff-designation" /></div>
              <div><label className="text-xs text-slate-500">Salary Type</label>
                <Select value={form.salary_type} onValueChange={v => setForm(f => ({ ...f, salary_type: v }))}>
                  <SelectTrigger data-testid="salary-type"><SelectValue /></SelectTrigger>
                  <SelectContent><SelectItem value="monthly">Monthly</SelectItem><SelectItem value="daily">Daily</SelectItem><SelectItem value="contract">Contract</SelectItem></SelectContent>
                </Select></div>
              <div><label className="text-xs text-slate-500">{form.salary_type === 'daily' ? 'Daily rate (₹ / din) *' : 'Base Salary *'}</label><Input type="number" value={form.base_salary || ''} onChange={e => setForm(f => ({ ...f, base_salary: parseFloat(e.target.value) || 0 }))} data-testid="base-salary" /></div>
              <div><label className="text-xs text-slate-500">PAN</label><Input value={form.pan} onChange={e => setForm(f => ({ ...f, pan: cleanPan(e.target.value) }))} placeholder="Optional · ABCDE1234F" maxLength={12} autoCapitalize="characters" data-testid="staff-pan" /></div>
              <div><label className="text-xs text-slate-500">Joining date</label><Input type="date" value={form.joining_date || ''} onChange={e => setForm(f => ({ ...f, joining_date: e.target.value }))} data-testid="staff-joining-date" /></div>
              <div><label className="text-xs text-slate-500">Monthly advance recovery (₹)</label><Input type="number" min="0" step="0.01" value={form.advance_recovery_monthly ?? ''} onChange={e => setForm(f => ({ ...f, advance_recovery_monthly: e.target.value }))} placeholder="Optional" data-testid="staff-advance-recovery" />
                <p className="mt-0.5 text-[10px] text-slate-400">Har mahine ki apne-aap bani slip se katega, jab tak advance baaki hai</p></div>
            </div>
            <SalaryOptionsFields form={form} setForm={setForm} />
            <StaffBankMaster partyId={partyOf(staff, editId)} name={form.name} upi={form.upi} onUpi={v => setForm(f => ({ ...f, upi: v }))}
              newBank={form.new_bank} onNewBank={v => setForm(f => ({ ...f, new_bank: v }))} />
            <div className="border-t pt-3">
              <div className="flex items-center justify-between mb-2">
                <p className="text-xs font-semibold text-violet-700">Site Allocation {allocTotal !== 100 && <span className="text-red-500 ml-1">({allocTotal}% - must be 100%)</span>}</p>
                <Button type="button" size="sm" variant="outline" onClick={addAlloc} className="h-6 text-[10px]"><Plus className="w-3 h-3 mr-1" />Site</Button>
              </div>
              {form.site_allocations.map((a, i) => (
                <div key={i} className="flex gap-2 mb-2 items-end">
                  <div className="flex-1">
                    <Select value={a.site_id || 'none'} onValueChange={v => updateAlloc(i, 'site_id', v === 'none' ? '' : v)}>
                      <SelectTrigger className="h-8 text-xs" data-testid={`alloc-site-${i}`}><SelectValue placeholder="Select site" /></SelectTrigger>
                      <SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
                    </Select>
                  </div>
                  <div className="w-20"><Input type="number" className="h-8 text-xs" value={a.allocation_pct || ''} onChange={e => updateAlloc(i, 'allocation_pct', parseFloat(e.target.value) || 0)} placeholder="%" data-testid={`alloc-pct-${i}`} /></div>
                  {form.site_allocations.length > 1 && <Button type="button" size="sm" variant="ghost" className="h-8 text-red-500" onClick={() => removeAlloc(i)}><X className="w-3 h-3" /></Button>}
                </div>
              ))}
            </div>
          </div>
          <DialogFooter className={FIT_FOOTER}>
            <Button variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving || allocTotal !== 100} className="bg-blue-600 hover:bg-blue-700" data-testid="save-staff-btn" data-access-permission={`finance.salary.${editId ? 'edit' : 'create'}`}>
              {saving ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : <Save className="w-4 h-4 mr-1" />}
              {editId ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

// ═══ PAYROLL RUN ═══
// Plan 12 Dec A5: "Slip banaiye" from a salary payment opens this page for that one staff member and comes back to the payment.
const useStaffName = id => {
  const [name, setName] = useState('');
  useEffect(() => { if (id) api.get(`/api/salary-v2/staff/${id}`).then(r => setName(r.data?.staff?.name || '')).catch(() => {}); }, [id]);
  return name;
};

// Edit on a slip just made by Payroll Run; the row then shows the slip as saved (it is in Checking again).
const PayrollEdit = ({ slip, setResult, prefix = '' }) => <SlipEditButton slipId={slip.id} testId={`payroll-edit-${prefix}${slip.id}`}
  onDone={fresh => fresh && setResult(r => ({ ...r, slips: r.slips.map(x => (x.id === fresh.id ? fresh : x)) }))} />;

const PayrollRunPage = () => {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const onlyStaff = params.get('staff');
  const staffName = useStaffName(onlyStaff);
  const [month, setMonth] = useState(todayIST().slice(0, 7));
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);

  const runPayroll = async () => {
    if (!month) { toast.error('Select month'); return; }
    setRunning(true);
    try {
      const r = await api.post('/api/salary-v2/payroll/run', { month, ...(onlyStaff ? { staff_ids: [onlyStaff] } : {}) });
      setResult(r.data);
      toast.success(r.data.message);
      if (onlyStaff && params.get('back') === 'pay' && r.data.created) navigate(`/salary/payments?pay=${onlyStaff}`);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setRunning(false); }
  };

  return (
    <div className="space-y-5 max-w-3xl" data-testid="payroll-run-page">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/salary')} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
        <div className="p-2 rounded-lg bg-emerald-600"><Play className="w-5 h-5 text-white" /></div>
        <div><h1 className="text-xl font-bold text-slate-900">Run Payroll</h1><p className="text-xs text-slate-500" data-testid="payroll-run-scope">{onlyStaff ? `Sirf ${staffName || 'chune hue staff'} ki slip banegi, phir aap payment par wapas jayenge` : 'Generate salary slips for all active staff'}</p></div>
      </div>
      <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
        <div className="flex flex-wrap items-end gap-4">
          <div><label className="text-xs text-slate-500 block mb-1">Payroll Month *</label><Input type="month" value={month} onChange={e => setMonth(e.target.value)} className="w-48" data-testid="payroll-month" /></div>
          <Button onClick={runPayroll} disabled={running} className="bg-emerald-600 hover:bg-emerald-700" data-testid="run-payroll-btn">
            {running ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Play className="w-4 h-4 mr-2" />}
            Run Payroll
          </Button>
        </div>
        {result && (
          <div className="space-y-3 border-t pt-4">
            <div className="flex gap-4">
              <div className="p-3 bg-emerald-50 rounded-lg"><p className="text-xs text-slate-500">Created</p><p className="text-lg font-bold text-emerald-700">{result.created}</p></div>
              <div className="p-3 bg-amber-50 rounded-lg"><p className="text-xs text-slate-500">Skipped</p><p className="text-lg font-bold text-amber-700">{result.skipped}</p></div>
            </div>
            {result.slips?.length > 0 && (
              <div className="overflow-x-auto"><table className="w-full text-sm">
                <thead className="bg-slate-100"><tr><th className="p-2 text-left text-xs">Staff</th><th className="p-2 text-right text-xs">Gross</th><th className="p-2 text-right text-xs">Deductions</th><th className="p-2 text-right text-xs font-bold">Net</th><th className="hidden p-2 text-xs sm:table-cell" /></tr></thead>
                <tbody>{result.slips.map(s => (
                  <tr key={s.id} className="border-b border-slate-50" data-testid={`payroll-slip-${s.id}`}>
                    <td className="p-2 font-medium">{s.staff_name}{s.correction_reason && <span className="block text-[10px] font-normal text-amber-700" data-testid={`payroll-slip-edited-${s.id}`}>Edit hui · Checking me dobara</span>}
                      <span className="block sm:hidden"><PayrollEdit slip={s} setResult={setResult} prefix="m-" /></span></td>
                    <td className="p-2 text-right">{formatCurrency(s.gross)}</td>
                    <td className="p-2 text-right text-red-600">{formatCurrency(s.total_deductions)}</td>
                    <td className="p-2 text-right font-bold" data-testid={`payroll-slip-net-${s.id}`}>{formatCurrency(s.net_salary)}</td>
                    <td className="hidden p-2 text-right whitespace-nowrap sm:table-cell"><PayrollEdit slip={s} setResult={setResult} /></td>
                  </tr>
                ))}</tbody>
              </table></div>
            )}
            <p className="text-[11px] text-slate-500">Nayi slips Checking me jaati hain. Edit karne par slip Checking me dobara jaati hai; har badlaav history me rehta hai.</p>
            <Button variant="outline" onClick={() => navigate(`/salary/slips?month=${month}`)} className="mt-2" data-testid="payroll-view-slips">View All Slips</Button>
          </div>
        )}
      </div>
    </div>
  );
};

// ═══ SALARY SLIPS ═══
const AutoChip = ({ id, prefix = '' }) => <span className="ml-1.5 inline-flex rounded-full bg-violet-100 px-1.5 py-0.5 align-middle text-[9px] font-semibold text-violet-800" title="System ne apne aap banayi (Checking me jaati hai)" data-testid={`${prefix}salary-slip-auto-${id}`}>Auto</span>;

const SalarySlipsPage = () => {
  const navigate = useNavigate();
  const [sourceParams] = useSearchParams();
  const sourceId = sourceParams.get('source');
  const [slips, setSlips] = useState([]);
  const [loading, setLoading] = useState(true);
  const [month, setMonth] = useState(/^\d{4}-\d{2}$/.test(sourceParams.get('month') || '') ? sourceParams.get('month') : '');
  const [autoOnly, setAutoOnly] = useState(sourceParams.get('auto') === '1');
  const [paging, setPaging] = useState({ page: 1, pages: 1, total: 0 });
  const [payDialog, setPayDialog] = useState({ open: false, slip: null });
  const [payForm, setPayForm] = useState({ amount: 0, payment_date: todayIST(), payment_mode: 'bank', bank_account_id: '', remarks: '' });
  const [paying, setPaying] = useState(false);
  const [linesOf, setLinesOf] = useState(null);
  const [correcting, setCorrecting] = useState(null);
  const photos = useFormPhotos();

  // Slips already open newest month first (server pages); Recent First off = from the oldest month.
  const [newest, toggleNewest] = useRecentFirst('salary_slips', true);
  const loadSlips = useCallback(() => {
    setLoading(true);
    const params = { page: paging.page, limit: 50, ...(newest ? {} : { oldest_first: true }) };
    if (month) params.month = month;
    if (autoOnly) params.auto = true;
    const request = sourceId ? api.get(`/api/salary-v2/slips/${encodeURIComponent(sourceId)}`) : api.get('/api/salary-v2/slips', { params });
    request.then(r => {
      setSlips(sourceId ? [r.data.slip] : r.data?.slips || []);
      if (!sourceId) setPaging(p => ({ ...p, pages: r.data?.pages || 1, total: r.data?.total || 0 }));
    }).catch(() => { setSlips([]); toast.error('Salary source could not be loaded'); }).finally(() => setLoading(false));
  }, [month, sourceId, paging.page, newest, autoOnly]);
  useEffect(() => { loadSlips(); }, [loadSlips]);
  useEffect(() => { setPaging(p => ({ ...p, page: 1 })); }, [month, autoOnly]);

  const openPay = (slip) => { setPayDialog({ open: true, slip }); setPayForm({ amount: slip.balance, payment_date: todayIST(), payment_mode: 'bank', bank_account_id: '', pay_from_wallet_id: '', party_bank_account_id: '', remarks: '' }); };

  const handlePay = async () => {
    if (!payForm.amount || payForm.amount <= 0) { toast.error('Enter amount'); return; }
    if (payForm.payment_mode !== 'cash' && !payForm.bank_account_id) { toast.error('Company ka bank chuniye (paisa kis bank se gaya)'); return; }
    setPaying(true);
    try {
      const cash = payForm.payment_mode === 'cash';
      const r = await api.post('/api/salary-v2/payments', slipPayBody(payDialog.slip, payForm, cash));
      toast.success(`Payment recorded. Balance: ${formatCurrency(r.data.new_balance)}`);
      await photos.saveTo('salary_payments', r.data?.payment?.id);
      setPayDialog({ open: false, slip: null });
      loadSlips();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setPaying(false); }
  };

  const statusColor = (s) => s === 'paid' ? 'bg-emerald-100 text-emerald-700' : s === 'partial' ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700';

  return (
    <div className="space-y-5 min-w-0" data-testid="salary-slips-page">
      <div className="flex flex-wrap gap-3 items-center justify-between">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/salary')} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2 rounded-lg bg-amber-600"><FileText className="w-5 h-5 text-white" /></div>
          <div><h1 className="text-xl font-bold text-slate-900">Salary Slips<RejectedBadges modules={['salary_slips']} /></h1><p className="text-xs text-slate-500" data-testid="salary-slips-count">{sourceId ? slips.length : paging.total} slips</p></div>
        </div>
        <div className="flex flex-wrap gap-2 items-end">
          <div><label className="text-xs text-slate-500 block mb-1">Month</label><Input type="month" disabled={!!sourceId} value={month} onChange={e => setMonth(e.target.value)} className="w-40 h-9" data-testid="filter-month" /></div>
          {!sourceId && <Button variant={autoOnly ? 'default' : 'outline'} className={`h-9 text-xs ${autoOnly ? 'bg-violet-700 hover:bg-violet-800' : ''}`} onClick={() => setAutoOnly(v => !v)} aria-pressed={autoOnly} data-testid="salary-slips-auto-only">Apne aap bani</Button>}
          {!sourceId && <DepositSalaryTdsButton month={month} onDone={loadSlips} className="h-9" />}
          {!sourceId && <CompanyLogoButton className="h-9" />}
          {!sourceId && <RecentFirstButton on={newest} onToggle={() => { setPaging(p => ({ ...p, page: 1 })); toggleNewest(); }} testId="salary-slips-recent-first" />}
        </div>
      </div>

      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden min-w-0">
          <div className="md:hidden divide-y" data-testid="mobile-salary-slips">
            {slips.map(s => <article className="p-4 space-y-3 min-w-0" key={s.id} data-testid={`mobile-salary-slip-${s.id}`}>
              <div className="flex items-start justify-between gap-3"><div className="min-w-0"><h2 className="font-semibold break-words" data-testid={`mobile-salary-staff-${s.id}`}>{s.staff_name}{(s.auto_month || s.auto_from_month) && <AutoChip id={s.id} prefix="mobile-" />}</h2><p className="text-xs text-slate-500" data-testid={`mobile-salary-month-${s.id}`}>{s.month}</p></div><span className="text-xs text-right" data-testid={`mobile-salary-status-${s.id}`}>{s.checked_status !== 'rejected' && s.payment_status}<span className="block"><CheckStatusText status={s.checked_status} testId={`mobile-salary-slip-check-${s.id}`} /></span></span></div>
              <dl className="grid grid-cols-2 gap-3 text-sm">{[['Gross', s.gross], ['Deductions', s.total_deductions], ...(s.salary_entitlement != null && s.salary_entitlement !== s.net_salary ? [['Entitlement', s.salary_entitlement]] : []), ['Net', s.net_salary], ['Paid', s.paid_amount]].map(([label, value]) => <div key={label}><dt className="text-xs text-slate-500">{label}</dt><dd data-testid={`mobile-salary-${label.toLowerCase()}-${s.id}`}>{formatCurrency(value)}</dd></div>)}</dl>
              <button type="button" onClick={() => setLinesOf(linesOf === s.id ? null : s.id)} aria-expanded={linesOf === s.id} className="text-xs font-semibold text-amber-700 underline underline-offset-2" data-testid={`mobile-slip-lines-btn-${s.id}`}>{linesOf === s.id ? 'Hide slip lines' : 'Show slip lines'}</button>
              {linesOf === s.id && <SlipLines slip={s} prefix="mobile-" />}
              {!sourceId && <SlipActions api={api} slip={s} onEdit={setCorrecting} onDone={loadSlips} prefix="mobile-" />}
              <div className="flex items-center justify-between gap-3"><strong data-testid={`mobile-salary-balance-${s.id}`}>{s.checked_status === 'rejected' ? `${slipStateWord(s)}: counts nowhere` : `${formatCurrency(s.balance)} due`}</strong>{s.balance > 0 && s.checked_status !== 'rejected' && !s.bank_file_wait && <Button data-testid={`mobile-pay-btn-${s.id}`} size="sm" onClick={() => openPay(s)}><CreditCard className="w-4 h-4 mr-1" />Pay</Button>}</div>
              <SlipPdfButtons slip={s} prefix="mobile-" />
              <GlobalHistoryButton module="salary_slips" recordId={s.id} testId={`mobile-salary-history-${s.id}`} />
            </article>)}
          </div>
          <table className="hidden md:table w-full text-sm" data-testid="slips-table">
            <thead className="bg-slate-800 text-white text-xs">
              <tr><th className="p-3 text-left">Staff</th><th className="p-3">Month</th><th className="p-3 text-right">Gross</th><th className="p-3 text-right">Deductions (incl. advance recovery)</th><th className="p-3 text-right">Net</th><th className="p-3 text-right">Paid</th><th className="p-3 text-right">Balance</th><th className="p-3">Status</th><th className="p-3"></th></tr>
            </thead>
            <tbody>
              {slips.map(s => (
                <React.Fragment key={s.id}>
                <tr className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-3 font-medium">{s.staff_name}{(s.auto_month || s.auto_from_month) && <AutoChip id={s.id} />}<br/><span className="text-[10px] text-slate-400">{s.designation}</span>
                    <button type="button" onClick={() => setLinesOf(linesOf === s.id ? null : s.id)} aria-expanded={linesOf === s.id} className="block text-[11px] font-semibold text-amber-700 underline underline-offset-2" data-testid={`slip-lines-btn-${s.id}`}>{linesOf === s.id ? 'Hide slip lines' : 'Show slip lines'}</button>
                    <span className="mt-1.5 block"><SlipPdfButtons slip={s} /></span></td>
                  <td className="p-3 text-center font-mono text-xs">{s.month}</td>
                  <td className="p-3 text-right">{formatCurrency(s.gross)}</td>
                  <td className="p-3 text-right text-red-600">{formatCurrency(s.total_deductions)}</td>
                  <td className="p-3 text-right font-bold" data-testid={`salary-slip-net-${s.id}`}>{formatCurrency(s.net_salary)}{s.salary_entitlement != null && s.salary_entitlement !== s.net_salary && <span className="block text-[10px] font-normal text-slate-500" data-testid={`salary-slip-entitlement-${s.id}`}>Entitlement {formatCurrency(s.salary_entitlement)} before advance recovery</span>}</td>
                  <td className="p-3 text-right text-emerald-600">{formatCurrency(s.paid_amount)}</td>
                  <td className="p-3 text-right font-semibold" data-testid={`salary-slip-balance-${s.id}`}>{s.checked_status === 'rejected' ? <span className="text-red-600 text-xs">{slipStateWord(s)}</span> : formatCurrency(s.balance)}</td>
                  <td className="p-3 text-center">{s.checked_status !== 'rejected' && <span className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${statusColor(s.payment_status)}`} data-testid={`salary-slip-pay-status-${s.id}`}>{s.payment_status}</span>}<span className="block mt-1"><CheckStatusText status={s.checked_status} testId={`salary-slip-check-${s.id}`} /></span></td>
                  <td className="p-3">
                    <GlobalHistoryButton module="salary_slips" recordId={s.id} testId={`salary-history-${s.id}`} />
                    {s.checked_status === 'rejected' && <span className="block text-[11px] text-red-600" data-testid={`salary-slip-rejected-${s.id}`}>{slipStateWord(s)}: counts nowhere.</span>}
                    {s.balance > 0 && s.checked_status !== 'rejected' && !s.bank_file_wait && <Button size="sm" variant="outline" className="h-7 text-xs" onClick={() => openPay(s)} data-testid={`pay-btn-${s.id}`}><CreditCard className="w-3 h-3 mr-1" />Pay</Button>}
                    {!sourceId && <SlipActions api={api} slip={s} onEdit={setCorrecting} onDone={loadSlips} />}
                  </td>
                </tr>
                {linesOf === s.id && <tr className="border-b border-slate-100 bg-amber-50/40"><td colSpan={9} className="px-6 py-4"><SlipLines slip={s} /></td></tr>}
                </React.Fragment>
              ))}
              {slips.length === 0 && <tr><td colSpan={9} className="p-8 text-center text-slate-400">No slips. Run payroll first.</td></tr>}
            </tbody>
          </table>
          {!sourceId && <ListPager page={paging.page} pages={paging.pages} onPage={page => setPaging(p => ({ ...p, page }))} testId="salary-slips-pager" />}
        </div>
      )}

      {correcting && <EditSlipDialog api={api} slip={correcting} onClose={() => setCorrecting(null)} onDone={() => { setCorrecting(null); loadSlips(); }} />}
      {/* Payment Dialog */}
      <Dialog open={payDialog.open} onOpenChange={(v) => setPayDialog({ open: v, slip: payDialog.slip })}>
        <DialogContent data-testid="salary-slip-payment-dialog" className={`sm:max-w-md ${FIT_DIALOG}`} style={{ width: 'min(28rem, calc(100vw - 2rem))' }}>
          <DialogHeader><DialogTitle>Pay Salary — {payDialog.slip?.staff_name}</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <div className="flex gap-3 text-xs">
              <div className="p-2 bg-slate-50 rounded flex-1"><p className="text-slate-500">Net Salary</p><p className="font-bold">{formatCurrency(payDialog.slip?.net_salary)}</p></div>
              <div className="p-2 bg-emerald-50 rounded flex-1"><p className="text-slate-500">Already Paid</p><p className="font-bold text-emerald-700">{formatCurrency(payDialog.slip?.paid_amount)}</p></div>
              <div className="p-2 bg-amber-50 rounded flex-1"><p className="text-slate-500">Balance</p><p className="font-bold text-amber-700">{formatCurrency(payDialog.slip?.balance)}</p></div>
            </div>
            <div><label className="text-xs text-slate-500">Payment Amount *</label><Input type="number" value={payForm.amount || ''} onChange={e => setPayForm(f => ({ ...f, amount: parseFloat(e.target.value) || 0 }))} max={payDialog.slip?.balance} data-testid="pay-amount" /></div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">Date</label><Input data-testid="slip-payment-date" type="date" entry value={payForm.payment_date} onChange={e => setPayForm(f => ({ ...f, payment_date: e.target.value }))} /></div>
              <div><label className="text-xs text-slate-500">Mode</label>
                <Select value={payForm.payment_mode} onValueChange={v => setPayForm(f => ({ ...f, payment_mode: v }))}>
                  <SelectTrigger data-testid="slip-payment-mode" className="h-9"><SelectValue /></SelectTrigger>
                  <SelectContent><SelectItem data-testid="slip-pay-mode-bank" value="bank">Bank</SelectItem><SelectItem data-testid="slip-pay-mode-cash" value="cash">Cash</SelectItem><SelectItem data-testid="slip-pay-mode-upi" value="upi">UPI</SelectItem></SelectContent>
                </Select></div>
            </div>
            <SalaryBankField mode={payForm.payment_mode} value={payForm.bank_account_id} onChange={v => setPayForm(f => ({ ...f, bank_account_id: v }))} testId="slip-payment-bank" />
            <StaffPayeeBank who={payDialog.slip} mode={payForm.payment_mode} value={payForm.party_bank_account_id} onChange={v => setPayForm(f => ({ ...f, party_bank_account_id: v }))} testId="slip-payee-bank" />
            {payForm.payment_mode === 'cash' && <CashWalletPicker value={payForm.pay_from_wallet_id} onChange={v => setPayForm(f => ({ ...f, pay_from_wallet_id: v }))} amount={payForm.amount} testId="slip-payment-wallet" />}
            <div><label className="text-xs text-slate-500">Remarks</label><Input data-testid="slip-payment-remarks" value={payForm.remarks} onChange={e => setPayForm(f => ({ ...f, remarks: e.target.value }))} placeholder="Optional" /></div>
            <FormPhotos photos={photos} />
          </div>
          <DialogFooter className={FIT_FOOTER}>
            <Button data-testid="slip-payment-cancel" variant="outline" onClick={() => setPayDialog({ open: false, slip: null })}>Cancel</Button>
            <Button onClick={handlePay} disabled={paying} className="bg-emerald-600 hover:bg-emerald-700" data-testid="confirm-pay-btn">
              {paying ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : <CreditCard className="w-4 h-4 mr-1" />}
              Pay {formatCurrency(payForm.amount)}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

// ═══ STAFF LEDGER ═══
const StaffLedgerPage = () => {
  const navigate = useNavigate();
  const [staffList, setStaffList] = useState([]);
  const [selectedStaff, setSelectedStaff] = useState('');
  const [ledger, setLedger] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => { api.get('/api/salary-v2/dropdown/staff').then(r => setStaffList(r.data?.staff || [])).catch(() => {}); }, []);

  useEffect(() => {
    if (!selectedStaff) { setLedger(null); return; }
    setLoading(true);
    api.get(`/api/salary-v2/ledger/${selectedStaff}`).then(r => setLedger(r.data)).catch(() => toast.error('Failed')).finally(() => setLoading(false));
  }, [selectedStaff]);

  return (
    <div className="space-y-5" data-testid="staff-ledger-page">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/salary')} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
        <div className="p-2 rounded-lg bg-teal-600"><DollarSign className="w-5 h-5 text-white" /></div>
        <div><h1 className="text-xl font-bold text-slate-900">Staff Salary Ledger</h1><p className="text-xs text-slate-500">Dues, payments & running balance</p></div>
      </div>
      <div className="flex gap-3 items-end">
        <div className="w-64"><label className="text-xs text-slate-500 block mb-1">Select Staff</label>
          <Select value={selectedStaff || 'none'} onValueChange={v => setSelectedStaff(v === 'none' ? '' : v)}>
            <SelectTrigger data-testid="ledger-staff-select"><SelectValue placeholder="Choose staff..." /></SelectTrigger>
            <SelectContent>
              <SelectItem value="none">-- Select --</SelectItem>
              {staffList.map(s => <SelectItem key={s.id} value={s.id}>{s.name} ({s.designation})</SelectItem>)}
            </SelectContent>
          </Select></div>
      </div>
      {loading && <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div>}
      {ledger && <StaffLedgerView ledger={ledger} />}
    </div>
  );
};

// ═══ SALARY REPORTS ═══
const TIME_PRESETS = [
  { label: 'This Month', fn: () => { const n = new Date(); return { from: `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`, to: todayIST() }; }},
  { label: 'This Quarter', fn: () => { const n = new Date(); const qm = Math.floor(n.getMonth()/3)*3; return { from: `${n.getFullYear()}-${String(qm+1).padStart(2,'0')}-01`, to: todayIST() }; }},
  { label: 'This Year', fn: () => { const n = new Date(); return { from: `${n.getFullYear()}-01-01`, to: todayIST() }; }},
  { label: '1 Year', fn: () => { const n = new Date(); return { from: `${n.getFullYear()-1}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`, to: todayIST() }; }},
  { label: '2 Years', fn: () => { const n = new Date(); return { from: `${n.getFullYear()-2}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`, to: todayIST() }; }},
  { label: '3 Years', fn: () => { const n = new Date(); return { from: `${n.getFullYear()-3}-${String(n.getMonth()+1).padStart(2,'0')}-${String(n.getDate()).padStart(2,'0')}`, to: todayIST() }; }},
  { label: 'This FY', fn: () => { const n = new Date(); const fy = n.getMonth()>=3?n.getFullYear():n.getFullYear()-1; return { from: `${fy}-04-01`, to: todayIST() }; }},
];

const SalaryReportsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [catalog, setCatalog] = useState(null);
  const [activeReport, setActiveReport] = useState(null);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const blankFilters = { month: '', date_from: '', date_to: '', site_id: '', designation: '', payment_status: '', search: '', staff_ids: [] };
  const [filters, setFilters] = useState(blankFilters);
  const [staffOptions, setStaffOptions] = useState([]);
  // Total Report specific state
  const [trSiteIds, setTrSiteIds] = useState([]);
  const [trStaffIds, setTrStaffIds] = useState([]);
  const [trDateFrom, setTrDateFrom] = useState('');
  const [trDateTo, setTrDateTo] = useState('');
  const [trStaffOptions, setTrStaffOptions] = useState([]);

  useEffect(() => { api.get('/api/salary-v2/reports/catalog').then(r => setCatalog(r.data)).catch(() => {}); }, []);
  useEffect(() => { api.get('/api/salary-v2/dropdown/staff').then(r => setStaffOptions(r.data?.staff || [])).catch(() => setStaffOptions([])); }, []);

  // When Total Report site filter changes, reload staff dropdown
  useEffect(() => {
    const params = {};
    if (trSiteIds.length) params.site_id = trSiteIds.join(',');
    api.get('/api/salary-v2/dropdown/staff', { params }).then(r => {
      setTrStaffOptions(r.data?.staff || []);
      setTrStaffIds([]); // reset staff selection when sites change
    }).catch(() => setTrStaffOptions([]));
  }, [trSiteIds]);

  const loadReport = useCallback(async (rpt, override) => {
    if (!rpt) return;
    const f = override?.filters || filters;
    const tr = override?.tr || { sites: trSiteIds, staff: trStaffIds, from: trDateFrom, to: trDateTo };
    setLoading(true); setReportData(null);
    try {
      const params = {};
      if (rpt.endpoint === '/total-report') {
        if (tr.sites.length) params.site_id = tr.sites.join(',');
        if (tr.staff.length) params.staff_id = tr.staff.join(',');
        if (tr.from) params.date_from = tr.from;
        if (tr.to) params.date_to = tr.to;
      } else {
        Object.entries(f).forEach(([k, v]) => { if (k !== 'staff_ids' && v && (!rpt.filters || rpt.filters.includes(k))) params[k] = v; });
        if (f.staff_ids.length && rpt.filters?.includes('staff_id')) params.staff_id = f.staff_ids.join(',');
      }
      const res = await api.get(rpt.api_path || `/api/salary-v2/reports${rpt.endpoint}`, { params });
      setReportData(res.data);
    } catch (e) { toast.error(typeof e?.response?.data?.detail === 'string' ? e.response.data.detail : 'Report could not be loaded'); }
    finally { setLoading(false); }
  }, [filters, trSiteIds, trStaffIds, trDateFrom, trDateTo]);

  const selectReport = (rpt) => { setActiveReport(rpt); loadReport(rpt); };
  const resetFilters = () => {
    setFilters(blankFilters); setTrSiteIds([]); setTrStaffIds([]); setTrDateFrom(''); setTrDateTo('');
    loadReport(activeReport, { filters: blankFilters, tr: { sites: [], staff: [], from: '', to: '' } });
  };

  const formatVal = (key, val) => {
    if (val === null || val === undefined) return '-';
    if (typeof val === 'number') {
      if (['count', 'total_staff', 'total_designations', 'paid', 'partial', 'unpaid', 'total_slips', 'total_sites', 'staff_count', 'months'].some(k => key.includes(k))) return val.toLocaleString('en-IN');
      return formatCurrency(val);
    }
    return String(val);
  };

  if (!catalog) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div>;

  if (activeReport) {
    const isTotalReport = activeReport.endpoint === '/total-report';
    const shows = key => !activeReport.filters || activeReport.filters.includes(key);
    const labels = filterLabels(activeReport.code || '');
    return (
      <div className="space-y-4 min-w-0 pb-24 md:pb-0" data-testid="salary-report-detail">
        <div className="flex items-center gap-3">
          <button data-testid="salary-report-back" onClick={() => { setActiveReport(null); setReportData(null); }} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2 rounded-lg bg-red-600"><BarChart3 className="w-5 h-5 text-white" /></div>
          <div className="min-w-0"><h1 className="text-lg font-bold text-slate-900" data-testid="salary-report-title">{activeReport.code && <span className="text-slate-400 font-mono text-sm mr-2">{activeReport.code}</span>}{activeReport.name}</h1><p className="text-xs text-slate-500">{activeReport.description}</p></div>
        </div>

        {/* Total Report filters */}
        {isTotalReport ? (
          <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-slate-600 block mb-1">1. Sites</label>
                <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={trSiteIds} onChange={setTrSiteIds} placeholder="All Sites" allLabel="All Sites" data-testid="tr-site-filter" />
              </div>
              <div>
                <label className="text-xs font-medium text-slate-600 block mb-1">2. Staff {trSiteIds.length ? `(${trStaffOptions.length} from selected sites)` : '(all)'}</label>
                <MultiSelectDropdown options={trStaffOptions.map(s => ({ value: s.id, label: `${s.name} (${s.designation || ''})` }))} selected={trStaffIds} onChange={setTrStaffIds} placeholder="All Staff" allLabel="All Staff" data-testid="tr-staff-filter" />
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {TIME_PRESETS.map(p => (
                <button key={p.label} type="button" onClick={() => { const {from,to} = p.fn(); setTrDateFrom(from); setTrDateTo(to); }} className="px-3 py-1 text-xs bg-slate-100 hover:bg-teal-100 text-slate-700 hover:text-teal-800 rounded-lg">{p.label}</button>
              ))}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div><label className="text-[10px] text-slate-500">From</label><Input data-testid="salary-report-date-from" type="date" className="h-8 text-xs" value={trDateFrom} onChange={e => setTrDateFrom(e.target.value)} /></div>
              <div><label className="text-[10px] text-slate-500">To</label><Input data-testid="salary-report-date-to" type="date" className="h-8 text-xs" value={trDateTo} onChange={e => setTrDateTo(e.target.value)} /></div>
              <div className="flex items-end gap-2"><Button data-testid="salary-report-apply" size="sm" className="h-8 text-xs bg-teal-600" onClick={() => loadReport(activeReport)}>Apply Filters</Button>
                <Button data-testid="salary-report-total-reset" size="sm" variant="outline" className="h-8 text-xs" onClick={resetFilters}>Reset</Button></div>
            </div>
          </div>
        ) : (
          /* Standard filters for other reports */
          <div className="bg-white border border-slate-200 rounded-xl p-3">
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
              {shows('month') && <div><label className="text-[10px] text-slate-500">{labels.month}</label><Input data-testid="salary-report-month" type="month" className="h-8 text-xs" value={filters.month} onChange={e => setFilters(f => ({ ...f, month: e.target.value }))} /></div>}
              {shows('site_id') && <div><label className="text-[10px] text-slate-500">Site</label>
                <Select value={filters.site_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, site_id: v === 'all' ? '' : v }))}>
                  <SelectTrigger className="h-8 text-xs" data-testid="salary-report-site"><SelectValue placeholder="All" /></SelectTrigger>
                  <SelectContent><SelectItem value="all">All Sites</SelectItem>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
                </Select></div>}
              {shows('date_from') && <div><label className="text-[10px] text-slate-500">{labels.date_from}</label><Input data-testid="salary-report-date-from" type="date" className="h-8 text-xs" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>}
              {shows('date_to') && <div><label className="text-[10px] text-slate-500">{labels.date_to}</label><Input data-testid="salary-report-date-to" type="date" className="h-8 text-xs" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>}
              {shows('staff_id') && <div className="min-w-0"><label className="text-[10px] text-slate-500">Staff</label>
                <MultiSelectDropdown options={staffOptions.map(o => ({ value: o.id, label: `${o.name}${o.designation ? ` (${o.designation})` : ''}` }))} selected={filters.staff_ids} onChange={v => setFilters(f => ({ ...f, staff_ids: v }))} placeholder="All Staff" allLabel="All Staff" data-testid="salary-report-staff" /></div>}
              {shows('search') && <div><label className="text-[10px] text-slate-500">Staff name</label><Input data-testid="salary-report-search" className="h-8 text-xs" value={filters.search} onChange={e => setFilters(f => ({ ...f, search: e.target.value }))} placeholder="Search" /></div>}
            {shows('designation') && <div><label className="text-[10px] text-slate-500">Designation</label><Input data-testid="salary-report-designation" className="h-8 text-xs" value={filters.designation} onChange={e => setFilters(f => ({ ...f, designation: e.target.value }))} placeholder="All" /></div>}
            {shows('payment_status') && <div><label className="text-[10px] text-slate-500">Payment Status</label>
              <Select value={filters.payment_status || 'all'} onValueChange={v => setFilters(f => ({ ...f, payment_status: v === 'all' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs" data-testid="salary-report-payment-status"><SelectValue placeholder="All" /></SelectTrigger>
                <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="paid">Paid</SelectItem><SelectItem value="partial">Partial</SelectItem><SelectItem value="unpaid">Unpaid</SelectItem></SelectContent>
              </Select></div>}
            <div className="flex items-end gap-2"><Button data-testid="salary-report-standard-apply" size="sm" className="h-8 text-xs" onClick={() => loadReport(activeReport)}>Apply</Button>
              <Button data-testid="salary-report-reset" size="sm" variant="outline" className="h-8 text-xs" onClick={resetFilters}>Reset</Button></div>
          </div>
        </div>
        )}
        {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : reportData?.sections && SALARY_REPORT_VIEWS[activeReport.code] ? <SalaryReportView key={JSON.stringify(reportData.period) + activeReport.id} code={activeReport.code} data={reportData} onRefresh={() => loadReport(activeReport)} /> : reportData?.report_contract === 'source-positions-v165' ? <SourcePositionReport key={JSON.stringify(reportData.period) + activeReport.id} data={reportData} showExport /> : reportData && (
          <div className="space-y-4">
            {reportData.tiles && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {Object.entries(reportData.tiles).map(([k, v]) => (
                  <div key={k} className="bg-white border border-slate-200 rounded-lg p-3">
                    <p className="text-[10px] text-slate-500 uppercase">{k.replace(/_/g, ' ')}</p>
                    <p className="text-base font-bold text-slate-900">{formatVal(k, v)}</p>
                  </div>
                ))}
              </div>
            )}
            {Object.entries(reportData).filter(([k]) => !['report_name', 'tiles'].includes(k)).map(([key, value]) => {
              if (!Array.isArray(value) || value.length === 0) return null;
              const cols = Object.keys(value[0]).filter(k => k !== 'slip_id' && k !== 'staff_id' && k !== 'status_color');
              return (
                <div key={key} className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                  <div className="px-4 py-2 bg-slate-50 border-b"><h3 className="text-xs font-semibold text-slate-700 uppercase">{key.replace(/_/g, ' ')} ({value.length})</h3></div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead><tr className="bg-slate-800 text-white">{cols.map(c => <th key={c} className="p-2 text-left text-xs uppercase whitespace-nowrap">{c.replace(/_/g, ' ')}</th>)}</tr></thead>
                      <tbody>{value.slice(0, 50).map((row, i) => (
                        <tr key={i} className="border-b border-slate-50 hover:bg-slate-50">
                          {cols.map(c => {
                            const val = row[c];
                            const isStatus = c === 'status' || c === 'remarks';
                            const statusColor = row.status_color;
                            const cellClass = isStatus && statusColor === 'red' ? 'text-red-600 font-semibold' : isStatus && statusColor === 'amber' ? 'text-amber-600 font-semibold' : isStatus && statusColor === 'green' ? 'text-emerald-600 font-semibold' : '';
                            return <td key={c} className={`p-2 text-xs whitespace-nowrap ${cellClass}`}>{formatVal(c, val)}</td>;
                          })}
                        </tr>
                      ))}</tbody>
                    </table>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-5" data-testid="salary-reports-home">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/salary')} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
        <div className="p-2 rounded-lg bg-red-600"><BarChart3 className="w-5 h-5 text-white" /></div>
        <div><h1 className="text-xl font-bold text-slate-900">Salary Reports</h1><p className="text-xs text-slate-500">{catalog.reports.length} payroll and CTC reports · every amount ties to slips, payouts and ledgers</p></div>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {catalog.reports.map(r => (
          <button key={r.id} onClick={() => selectReport(r)} className="text-left p-4 rounded-xl border bg-white hover:shadow-lg transition-all group" data-testid={`salary-report-${r.id}`}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-mono text-slate-400">{r.code || `#${r.id}`}</span>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" />
            </div>
            <h3 className="font-semibold text-sm text-slate-800">{r.name}</h3>
            <p className="text-xs text-slate-500 mt-1">{r.description}</p>
          </button>
        ))}
      </div>
    </div>
  );
};

// ═══ SALARY PAYMENTS LIST ═══
// A final Rejected payout counts nowhere (slip unpaid again, cash back): it is fixed by Edit, never reversed.
const PayoutAction = ({ payment, onReverse, onEdit, prefix = '' }) => {
  const rejected = payment.checked_status === 'rejected';
  const status = <CheckStatusText status={payment.checked_status} testId={`${prefix}salary-payout-check-${payment.id}`} />;
  if (payment.reverses_salary_payment_id) return <span className="inline-flex flex-wrap gap-2">{status}<span className="text-rose-700" data-testid={`${prefix}salary-payout-contra-${payment.id}`}>Reversal contra{rejected ? ' · Rejected (counts nowhere)' : ''}</span></span>;
  if (payment.status === 'reversed') return <span className="inline-flex flex-wrap gap-2">{status}<span className="text-slate-500" data-testid={`${prefix}salary-payout-reversed-${payment.id}`}>Reversed</span></span>;
  if (payment.financial_contract_version !== 2 || !(payment.amount > 0)) return <span className="inline-flex flex-wrap gap-2">{status}<span className="text-slate-400">—</span></span>;
  return <span className="inline-flex flex-wrap gap-3">{status}
    {onEdit && <ScopedControl policy={{ permission: 'finance.salary.edit' }} type="button" data-testid={`${prefix}salary-payout-edit-${payment.id}`}
      onClick={() => onEdit(payment)} className="tap-32 justify-center text-teal-700 underline underline-offset-2 hover:text-teal-900">Edit</ScopedControl>}
    {rejected ? <span className="text-red-600 font-semibold" data-testid={`${prefix}salary-payout-rejected-${payment.id}`}>Rejected: Edit kariye</span>
      : <ScopedControl policy={{ permission: 'finance.salary.edit' }} type="button" data-testid={`${prefix}salary-payout-reverse-${payment.id}`}
      onClick={() => onReverse(payment)} className="text-rose-700 underline underline-offset-2 hover:text-rose-900">Reverse</ScopedControl>}</span>;
};

const SalaryPaymentsPage = () => {
  const navigate = useNavigate();
  const photos = useFormPhotos();
  const [payments, setPayments] = useState([]);
  const [payPaging, setPayPaging] = useState({ page: 1, pages: 1, total: 0 });
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [staffList, setStaffList] = useState([]);
  const [slipsList, setSlipsList] = useState(null);   // null = not loaded yet for the chosen staff
  const [formData, setFormData] = useState({
    staff_id: '',
    slip_id: '',
    amount: '',
    payment_mode: 'bank',
    payment_date: todayIST(),
    reference: '',
    bank_account_id: '',
    party_bank_account_id: '',
  });
  const [saving, setSaving] = useState(false);
  const [reversing, setReversing] = useState(null);
  const [editingPay, setEditingPay] = useState(null);
  const [params, setParams] = useSearchParams();
  useEffect(() => {   // back from "Slip banaiye": the payment opens again for the same staff member
    const pay = params.get('pay');
    if (!pay) return;
    setFormData(p => ({ ...p, staff_id: pay, slip_id: '', party_bank_account_id: '' }));
    setShowForm(true);
    setParams({}, { replace: true });
  }, [params, setParams]);

  const loadPayments = useCallback(() => {
    api.get('/api/salary-v2/payments', { params: { page: payPaging.page, limit: 100 } }).then(r => {
      setPayments(r.data?.payments || []);
      setPayPaging(p => ({ ...p, total: r.data?.total || 0, pages: Math.max(1, Math.ceil((r.data?.total || 0) / 100)) }));
    }).catch(() => {}).finally(() => setLoading(false));
  }, [payPaging.page]);

  useEffect(() => {
    loadPayments();
    // Load staff list for dropdown
    api.get('/api/salary-v2/staff').then(r => setStaffList(r.data?.staff || [])).catch(() => {});
  }, [loadPayments]);

  // Load slips when staff selected
  useEffect(() => {
    setSlipsList(null);
    if (!formData.staff_id) return undefined;
    let alive = true;
    api.get(`/api/salary-v2/slips?staff_id=${formData.staff_id}&limit=200`).then(r => alive && setSlipsList((r.data?.slips || []).filter(s => s.balance > 0 && s.checked_status !== 'rejected')))
      .catch(() => { if (alive) { setSlipsList([]); toast.error('Salary slips could not be loaded'); } });
    return () => { alive = false; };
  }, [formData.staff_id]);
  const chosenStaff = staffList.find(s => s.id === formData.staff_id);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const missing = missingPayBox(formData, slipsList === null || hasRows(slipsList));
    if (missing) { toast.error(missing); return; }
    setSaving(true);
    try {
      const r = await api.post('/api/salary-v2/payments', {
        staff_id: formData.staff_id,
        slip_id: formData.slip_id || null,
        amount: parseFloat(formData.amount),
        payment_mode: formData.payment_mode,
        payment_date: formData.payment_date,
        remarks: formData.reference,
        bank_account_id: formData.payment_mode === 'cash' ? null : formData.bank_account_id,
        pay_from_wallet_id: formData.payment_mode === 'cash' ? (formData.pay_from_wallet_id || null) : null,
        party_bank_account_id: formData.payment_mode === 'cash' ? null : (formData.party_bank_account_id || null),
      });
      toast.success('Payment recorded successfully');
      await photos.saveTo('salary_payments', r.data?.payment?.id);
      setShowForm(false);
      setFormData({ staff_id: '', slip_id: '', amount: '', payment_mode: 'bank', payment_date: todayIST(), reference: '', bank_account_id: '', party_bank_account_id: '' });
      loadPayments();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to record payment');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5 min-w-0" data-testid="salary-payments-page">
      <div className="flex flex-wrap gap-3 items-center justify-between">
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/salary')} className="p-2 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <div className="p-2 rounded-lg bg-purple-600"><CreditCard className="w-5 h-5 text-white" /></div>
          <div><h1 className="text-xl font-bold text-slate-900">Salary Payments<RejectedBadges modules={['salary_payments']} /></h1><p className="text-xs text-slate-500" data-testid="salary-payments-count">{payPaging.total} payments</p></div>
        </div>
        <Button onClick={() => setShowForm(true)} className="bg-purple-600 hover:bg-purple-700" data-testid="new-payment-btn">
          <Plus className="w-4 h-4 mr-2" /> New Payment
        </Button>
      </div>

      {/* New Payment Dialog */}
      <Dialog open={showForm} onOpenChange={setShowForm}>
        <DialogContent data-testid="native-salary-payment-dialog" className={`max-w-md ${FIT_DIALOG}`} style={{ width: 'min(28rem, calc(100vw - 2rem))' }}>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2"><CreditCard className="w-5 h-5 text-purple-600" /> Record Salary Payment</DialogTitle>
          </DialogHeader>
          <form data-testid="native-salary-payment-form" onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-xs font-medium text-slate-700 block mb-1">Staff *</label>
              <Select value={formData.staff_id} onValueChange={v => setFormData(p => ({ ...p, staff_id: v, slip_id: '', party_bank_account_id: '' }))}>
                <SelectTrigger data-testid="native-salary-staff"><SelectValue placeholder="Select staff member" /></SelectTrigger>
                <SelectContent>
                  {staffList.map(s => <SelectItem data-testid={`native-salary-staff-option-${s.id}`} key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <SlipsState staffId={formData.staff_id} slips={slipsList} navigate={navigate} />
            {hasRows(slipsList) && (
              <div>
                <label className="text-xs font-medium text-slate-700 block mb-1">Salary slip *</label>
                <Select value={formData.slip_id} onValueChange={v => setFormData(p => ({ ...p, slip_id: v }))}>
                  <SelectTrigger data-testid="native-salary-slip"><SelectValue placeholder="Select salary slip" /></SelectTrigger>
                  <SelectContent>
                    {slipsList.map(s => <SelectItem data-testid={`native-pay-slip-${s.id}`} key={s.id} value={s.id}>{s.month} (Due: {formatCurrency(s.balance)})</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            )}
            <div>
              <label className="text-xs font-medium text-slate-700 block mb-1">Amount *</label>
              <Input data-testid="native-salary-amount" type="number" step="0.01" min="0.01" placeholder="Enter amount" value={formData.amount} onChange={e => setFormData(p => ({ ...p, amount: e.target.value }))} required />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-slate-700 block mb-1">Payment Mode</label>
                <Select value={formData.payment_mode} onValueChange={v => setFormData(p => ({ ...p, payment_mode: v }))}>
                  <SelectTrigger data-testid="native-salary-payment-mode"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="bank">Bank Transfer</SelectItem>
                    <SelectItem value="cash">Cash</SelectItem>
                    <SelectItem value="cheque">Cheque</SelectItem>
                    <SelectItem value="upi">UPI</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-xs font-medium text-slate-700 block mb-1">Payment Date</label>
                <Input data-testid="native-salary-date" type="date" entry value={formData.payment_date} onChange={e => setFormData(p => ({ ...p, payment_date: e.target.value }))} />
              </div>
            </div>
            <SalaryBankField mode={formData.payment_mode} value={formData.bank_account_id} onChange={v => setFormData(f => ({ ...f, bank_account_id: v }))} testId="native-salary-payment-bank" />
            <StaffPayeeBank who={chosenStaff} mode={formData.payment_mode} value={formData.party_bank_account_id} onChange={v => setFormData(f => ({ ...f, party_bank_account_id: v }))} testId="native-salary-payee-bank" />
            {formData.payment_mode === 'cash' && <CashWalletPicker value={formData.pay_from_wallet_id} onChange={v => setFormData(f => ({ ...f, pay_from_wallet_id: v }))} amount={formData.amount} testId="native-salary-wallet" />}
            <div>
              <label className="text-xs font-medium text-slate-700 block mb-1">Reference / Notes</label>
              <Input data-testid="native-salary-reference" placeholder="e.g. Bank ref #, cheque no" value={formData.reference} onChange={e => setFormData(p => ({ ...p, reference: e.target.value }))} />
            </div>
            <FormPhotos photos={photos} />
            <DialogFooter className={FIT_FOOTER}>
              <Button data-testid="native-salary-cancel" type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
              <Button data-testid="native-salary-save" type="submit" className="bg-purple-600 hover:bg-purple-700" disabled={saveOff(saving, formData.staff_id, slipsList)}>
                {saving ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Save className="w-4 h-4 mr-2" />} Save Payment
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {editingPay && <SalaryPayoutEditDialog api={api} payment={editingPay} onClose={() => setEditingPay(null)} onDone={() => { setEditingPay(null); loadPayments(); }} />}
      {reversing && <SalaryPayoutReverseDialog api={api} payment={reversing} onClose={() => setReversing(null)} onDone={() => { setReversing(null); loadPayments(); }} />}
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden min-w-0">
          <div className="md:hidden divide-y" data-testid="mobile-salary-payments">{payments.map(p => <article key={p.id} data-testid={`mobile-salary-payment-${p.id}`} className="p-4 space-y-2 min-w-0"><h2 className="font-semibold break-words">{p.staff_name}</h2><p className="text-xs text-slate-500 break-words">{p.pay_no} · {p.month} · {p.payment_date}</p><p className="font-semibold"><span data-testid={`mobile-salary-payment-amount-${p.id}`}>{formatLedgerMoney(p.amount)}</span> <span className="text-xs font-normal">{p.payment_mode}</span></p><div className="flex items-center gap-2"><AttachmentHeartBadge entityType="salary_payments" entityId={p.id} count={p.attachments?.length || 0} title={`Salary payment ${p.pay_no} photos`} /><PayoutAction payment={p} onReverse={setReversing} onEdit={setEditingPay} prefix="mobile-" /></div></article>)}</div>
          <table className="hidden md:table w-full text-sm">
            <thead className="bg-slate-800 text-white text-xs"><tr><th className="p-3 text-left">Pay No</th><th className="p-3">Staff</th><th className="p-3">Month</th><th className="p-3 text-right">Amount</th><th className="p-3">Mode</th><th className="p-3">Date</th><th className="p-3">Photos</th><th className="p-3">Correction</th></tr></thead>
            <tbody>
              {payments.map(p => (
                <tr key={p.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-3 font-mono text-xs text-teal-700">{p.pay_no}</td>
                  <td className="p-3 font-medium">{p.staff_name}</td>
                  <td className="p-3 text-center text-xs">{p.month}</td>
                  <td className="p-3 text-right font-bold" data-testid={`salary-payment-amount-${p.id}`}>{formatLedgerMoney(p.amount)}</td>
                  <td className="p-3 text-center text-xs"><span className="px-2 py-0.5 rounded-full bg-slate-100">{p.payment_mode}</span></td>
                  <td className="p-3 text-xs">{p.payment_date}</td>
                  <td className="p-3 text-xs"><AttachmentHeartBadge entityType="salary_payments" entityId={p.id} count={p.attachments?.length || 0} title={`Salary payment ${p.pay_no} photos`} /></td>
                  <td className="p-3 text-xs"><PayoutAction payment={p} onReverse={setReversing} onEdit={setEditingPay} /></td>
                </tr>
              ))}
              {payments.length === 0 && <tr><td colSpan={8} className="p-8 text-center text-slate-400">No payments yet. Click "New Payment" to add one.</td></tr>}
            </tbody>
          </table>
          <ListPager page={payPaging.page} pages={payPaging.pages} onPage={page => { setLoading(true); setPayPaging(p => ({ ...p, page })); }} testId="salary-payments-pager" />
        </div>
      )}
    </div>
  );
};

export { SalaryHomePage, StaffMasterPage, PayrollRunPage, SalarySlipsPage, StaffLedgerPage, SalaryReportsPage, SalaryPaymentsPage };
export default SalaryHomePage;
