import React, { useState, useEffect } from 'react';
import { DriveShortcut } from '../components/drive/DriveShortcut';
import { GlobalHistoryButton } from '../components/access/GlobalHistory';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  Plus, Loader2, Eye, X, Filter, Shield, Link2, DollarSign, Download, Pencil, Trash2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { ReportModal, ReportModalBtn } from '../components/ReportModal.jsx';
import { toast } from 'sonner';
import { IntentBar, IntentSwitch, FdBreakWarning, matchesIntent } from '../components/fdbg/BreakIntent';
import { HaalChip, byDaysLeft, matchesHaal } from '../components/fdbg/Haal';
import { BGPurposeField, BGFreeFdField, purposeText } from '../components/fdbg/BGFormFields';
import { DeleteWithReason } from '../components/fdbg/DeleteWithReason';
import { bankAccountLabel, loadBankOptions } from '../services/bankOptions';
import axios from '../services/managedAxios';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { RejectedBadges } from '../components/RejectedBadge';
import { RejectedRows, rejectedPickFromUrl } from '../components/RejectedRows';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { todayIST } from '../utils/istDate';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CHARGE_TYPES = ["COMMISSION", "STAMP", "SWIFT", "PROCESSING", "GST", "OTHER"];
const CHARGE_LABELS = { COMMISSION: 'Commission', STAMP: 'Stamp duty', SWIFT: 'SWIFT / transmission', PROCESSING: 'Processing fee', GST: 'GST only', OTHER: 'Other' };
const freshCharge = () => ({ charge_date: todayIST(), charge_type: 'COMMISSION', amount: '', gst_amount: '0', payment_reference: '', remarks: '' });
const statusColors = { ACTIVE: 'bg-emerald-100 text-emerald-700', CLOSED: 'bg-slate-100 text-slate-600', EXPIRED: 'bg-red-100 text-red-600', CLAIMED: 'bg-red-100 text-red-700' };
const freshForm = () => ({ site_id: '', bg_number: '', bank_account_id: '', beneficiary_name: '', bg_amount: '', issue_date: todayIST(), expiry_date: '', linked_fd_id: '', lien_amount: '', purpose_id: '', purpose_note: '', notes: '' });
const editForm = b => ({ site_id: b.site_id || '', bg_number: b.bg_number || '', bank_account_id: b.bank_account_id || '', beneficiary_name: b.beneficiary_name || '', bg_amount: String(b.bg_amount ?? ''),
  issue_date: b.issue_date || '', expiry_date: b.expiry_date || '', linked_fd_id: b.linked_fd_id || '', lien_amount: b.linked_fd_id && b.lien_amount != null ? String(b.lien_amount) : '',
  purpose_id: b.purpose_id || '', purpose_note: b.purpose_note || '', notes: b.notes || '' });
const deleteBlock = b => (b.status !== 'ACTIVE' ? 'This BG is closed: it cannot be deleted' : Number(b.total_charges) > 0 ? 'This BG has charges: it cannot be deleted' : '');
const BG_REJECTED = ['bg_master', 'bg_charges'];

const BGPage = () => {
  const navigate = useNavigate();
  const [sourceParams] = useSearchParams();
  const [intent, setIntent] = useState(sourceParams.get('intent') || '');
  const [intentKey, setIntentKey] = useState(0);
  const [haalPick, setHaalPick] = useState(sourceParams.get('haal') || '');
  const [rejectedPick, setRejectedPick] = useState(() => rejectedPickFromUrl(BG_REJECTED));
  const requestedSource = sourceParams.get('source');
  const { sites } = useSite();
  const [bgs, setBgs] = useState([]);
  const [purposes, setPurposes] = useState([]);
  const [banks, setBanks] = useState([]);
  const [editBg, setEditBg] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [purposePick, setPurposePick] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [showCharge, setShowCharge] = useState(null);
  const [showDetail, setShowDetail] = useState(null);
  const photos = useFormPhotos();
  const chargePhotos = useFormPhotos();
  const [detailData, setDetailData] = useState(null);
  const [filters, setFilters] = useState({ site_id: '', status: '' });
  const [form, setForm] = useState(freshForm);
  const [chargeForm, setChargeForm] = useState(freshCharge);

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_id) params.site_id = filters.site_id;
      if (filters.status) params.status = filters.status;
      const bgR = await api.get('/api/fd-bg/bg', { params });
      setBgs(bgR.data.bgs || []); setIntentKey(k => k + 1);
      // Optional create-form selectors must not suppress authorized BG reads.
      const [purposeR, bankR] = await Promise.allSettled([
        api.get('/api/fd-bg/purposes'),
        loadBankOptions(),
      ]);
      setPurposes(purposeR.status === 'fulfilled' ? purposeR.value.data.purposes || [] : []);
      setBanks(bankR.status === 'fulfilled' ? bankR.value : []);
    } catch { toast.error('Failed to load'); }
    finally { setLoading(false); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, []);

  const openNew = () => { setEditBg(null); setForm(freshForm()); setShowForm(true); };
  const openEdit = b => { setEditBg(b); setForm(editForm(b)); setShowForm(true); };
  const oldWithoutFd = Boolean(editBg && !editBg.linked_fd_id);
  const purposeNeeded = !editBg || Boolean(editBg.purpose_id);

  const saveBG = async (e) => {
    e.preventDefault();
    if (!form.site_id || !form.bg_number || !form.bank_account_id || !form.bg_amount) { toast.error('Fill required fields'); return; }
    if (!form.linked_fd_id && !oldWithoutFd) { toast.error('Choose the Linked FD'); return; }
    if (purposeNeeded && !form.purpose_id) { toast.error('Choose the BG Purpose'); return; }
    if (purposes.find(p => p.id === form.purpose_id)?.is_others && !form.purpose_note.trim()) { toast.error('Write a short note for Others'); return; }
    const body = { ...form, bg_amount: parseFloat(form.bg_amount), linked_fd_id: form.linked_fd_id || null, lien_amount: form.linked_fd_id && form.lien_amount !== '' && form.lien_amount != null ? Number(form.lien_amount) : null,
      purpose_id: form.purpose_id || null, purpose_note: form.purpose_note.trim() || null };
    try {
      if (editBg) {
        await api.put(`/api/fd-bg/bg/${editBg.id}`, body);
        toast.success('BG updated · sent to Checking'); setShowForm(false); load();
        if (showDetail === editBg.id) loadDetail(editBg.id);
        return;
      }
      const res = await api.post('/api/fd-bg/bg', body);
      toast.success('BG created'); await photos.saveTo('bg_master', res.data?.bg?.id); setShowForm(false); load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const askDelete = b => { const block = deleteBlock(b); if (block) { toast.error(block); return; } setDeleting(b); };
  const deleteBG = async reason => {
    try {
      const r = await api.post(`/api/fd-bg/bg/${deleting.id}/delete`, { reason });
      toast.success(r.data?.message || 'BG deleted'); if (showDetail === deleting.id) setShowDetail(null); load(); return true;
    } catch (err) { toast.error(err.response?.data?.detail || 'Delete failed'); return false; }
  };

  const addCharge = async (e) => {
    e.preventDefault();
    if (!(Number(chargeForm.amount) > 0)) { toast.error('Enter the charge amount'); return; }
    if (chargeBg && chargeForm.charge_date < chargeBg.issue_date) { toast.error(`Charge date cannot be before the BG issue date (${formatDate(chargeBg.issue_date)})`); return; }
    try {
      const res = await api.post(`/api/fd-bg/bg/${showCharge}/charges`, { ...chargeForm, amount: parseFloat(chargeForm.amount), gst_amount: parseFloat(chargeForm.gst_amount) || 0 });
      toast.success('Charge added'); await chargePhotos.saveTo('bg_charges', res.data?.charge?.id); setShowCharge(null); load();
      if (showDetail) loadDetail(showDetail);
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const loadDetail = async (bgId) => {
    try {
      const r = await api.get(`/api/fd-bg/bg/${bgId}`);
      setDetailData(r.data);
      setShowDetail(bgId);
    } catch { toast.error('Failed to load detail'); }
  };

  const closeBG = async (bgId) => {
    if (!window.confirm('Close this BG?')) return;
    try { await api.post(`/api/fd-bg/bg/${bgId}/close`); toast.success('BG closed'); load(); setShowDetail(null); } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  useEffect(() => { if (requestedSource) loadDetail(requestedSource); }, [requestedSource]);

  const openCharge = bgId => { setChargeForm(freshCharge()); chargePhotos.setFiles([]); setShowCharge(bgId); };
  const chargeBg = bgs.find(b => b.id === showCharge) || (detailData?.bg?.id === showCharge ? detailData.bg : null);
  const chargeBankRow = banks.find(x => x.id === chargeBg?.bank_account_id);
  const chargeBank = chargeBankRow ? bankAccountLabel(chargeBankRow) : chargeBg?.bank_name;
  const detailBankRow = banks.find(x => x.id === detailData?.bg?.bank_account_id);
  const chargeTotal = Math.round(((Number(chargeForm.amount) || 0) + (Number(chargeForm.gst_amount) || 0)) * 100) / 100;
  const activeBGs = bgs.filter(b => b.status === 'ACTIVE' && b.checked_status !== 'rejected');
  const totalCharges = bgs.reduce((s, b) => s + (b.total_charges || 0), 0);
  const purposeOk = b => !purposePick.length || purposePick.includes(b.purpose_id || 'none');

  return (
    <div className="space-y-5" data-testid="bg-page">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-violet-600 to-purple-700"><Shield className="w-6 h-6 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-slate-900">Bank Guarantees<RejectedBadges modules={BG_REJECTED} onShow={setRejectedPick} active={rejectedPick} /></h1><p className="text-sm text-slate-500">BG tracking — charges ARE site expenses</p></div>
          <DriveShortcut root="bg" label="BG ka Drive folder" />
        </div>
        <Button onClick={openNew} className="bg-violet-600 hover:bg-violet-700" data-testid="new-bg-btn"><Plus className="w-4 h-4 mr-2" />New BG</Button>
      </div>

      <IntentBar page="bg" intent={intent} onPick={setIntent} refreshKey={intentKey} haalPick={haalPick} onHaal={setHaalPick} />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <FloatCard bg={PALETTE[1].bg} accent={PALETTE[1].accent} shadow={PALETTE[1].shadow}>
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: PALETTE[1].accent, textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Active BGs</p><p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{activeBGs.length}</p></div>
        </FloatCard>
        <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: '#64748b', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Total BG Amount</p><p style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{formatCurrency(activeBGs.reduce((s, b) => s + (b.bg_amount || 0), 0))}</p></div>
        </FloatCard>
        <FloatCard bg={PALETTE[4].bg} accent={PALETTE[4].accent} shadow={PALETTE[4].shadow}>
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: PALETTE[4].accent, textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Total Charges</p><p style={{ fontSize: 16, fontWeight: 900, color: PALETTE[4].accent, margin: 0 }}>{formatCurrency(totalCharges)}</p></div>
        </FloatCard>
        <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: '#64748b', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Total BGs</p><p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{bgs.length}</p></div>
        </FloatCard>
      </div>

      <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
        <div style={{ padding: '14px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
          <div style={{ minWidth: 160 }}>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Site</label>
            <MultiSelectDropdown options={(sites || []).map(s => ({ value: s.id, label: s.name }))} selected={filters.site_id ? [filters.site_id] : []} onChange={v => setFilters(f => ({ ...f, site_id: v.length === 1 ? v[0] : '' }))} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
          </div>
          <div>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Status</label>
            <Select value={filters.status || 'all'} onValueChange={v => setFilters(f => ({ ...f, status: v === 'all' ? '' : v }))}><SelectTrigger className="w-[130px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="ACTIVE">Active</SelectItem><SelectItem value="CLOSED">Closed</SelectItem></SelectContent></Select>
          </div>
          <div style={{ minWidth: 180 }}>
            <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Purpose</label>
            <MultiSelectDropdown options={[...purposes.map(p => ({ value: p.id, label: p.name })), { value: 'none', label: 'No purpose (old BG)' }]} selected={purposePick} onChange={setPurposePick} placeholder="All purposes" allLabel="All purposes" data-testid="filter-purpose" />
          </div>
          <button onClick={load} style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: PALETTE[1].accent, borderRadius: 8, cursor: 'pointer', background: `rgba(${PALETTE[1].shadow},0.08)`, border: `1px solid rgba(${PALETTE[1].shadow},0.2)`, marginTop: 20 }}>
            <Filter style={{ width: 13, height: 13 }} />Apply
          </button>
        </div>
      </FloatCard>

      {rejectedPick ? <RejectedRows module={rejectedPick} onClose={() => setRejectedPick('')} onOpen={r => loadDetail(r.parent_id)} /> : loading ? <SkeletonTable rows={6} cols={5} /> : (
        <ResponsiveTable
          columns={[
            { key: 'bg_number', label: 'BG No', priority: 1, render: b => <span className="font-mono text-violet-700 font-medium">{b.bg_number}</span> },
            { key: 'bg_amount', label: 'BG Amount', priority: 1, align: 'right', render: b => <span className="font-semibold">{formatCurrency(b.bg_amount)}</span> },
            { key: 'site_name', label: 'Site', priority: 2, render: b => <span className="text-slate-700">{b.site_name}</span> },
            { key: 'purpose', label: 'Purpose', priority: 2, render: b => <span className="text-xs text-slate-700" data-testid={`bg-purpose-${b.id}`}>{purposeText(b)}</span> },
            { key: 'bank_name', label: 'Bank', priority: 3, render: b => <span className="text-slate-600 text-xs">{b.bank_name}</span> },
            { key: 'total_charges', label: 'Charges', priority: 2, align: 'right', render: b => <span className="text-red-600">{formatCurrency(b.total_charges)}</span> },
            { key: 'expiry_date', label: 'Expiry', priority: 3, render: b => <span className="text-slate-600 text-xs">{formatDate(b.expiry_date)}</span> },
            { key: 'linked', label: 'FD', priority: 3, render: b => b.linked_fd_id ? <div data-testid={`bg-fd-${b.id}`}><span className="inline-flex items-center gap-1 text-xs text-cyan-700"><Link2 className="w-4 h-4" />{b.linked_fd_number || 'FD'}</span><FdBreakWarning bg={b} /></div> : <span className="text-xs text-slate-500" data-testid={`bg-fd-${b.id}`}>FD nahi: seedhi</span> },
            { key: 'haal', label: 'Abhi ka haal', priority: 1, render: b => <HaalChip kind="bg" record={b} /> },
            { key: 'intent', label: 'Plan', priority: 1, render: b => <IntentSwitch kind="bg" record={b} onChanged={load} /> },
            { key: 'status', label: 'Status', priority: 1, render: b => <div><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColors[b.status] || 'bg-slate-100'}`}>{b.status}</span> <CheckStatusText status={b.checked_status} testId={`bg-check-${b.id}`} />{b.checked_status === 'rejected' && <p className="mt-1 text-[11px] text-red-600" data-testid={`bg-rejected-${b.id}`}>Rejected: counts nowhere. Edit kariye</p>}{b.rejected_closes?.length > 0 && b.status === 'ACTIVE' && <p className="mt-1 text-[11px] text-amber-700" data-testid={`bg-close-rejected-${b.id}`}>Close Rejected: BG chal rahi hai</p>}</div> },
            { key: 'actions', label: '', priority: 1, render: b => (
              <div className="flex gap-1 flex-wrap">
                <AttachmentHeartBadge entityType="bg_master" entityId={b.id} count={b.attachments?.length || 0} title={`BG ${b.bg_number} photos`} />
                <GlobalHistoryButton module="bg_master" recordId={b.id} testId={`bg-history-${b.id}`} />
                <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); loadDetail(b.id); }} data-testid={`bg-view-${b.id}`} aria-label={`View bank guarantee ${b.bg_number}`}><Eye className="w-4 h-4" /></Button>
                {b.status === 'ACTIVE' && b.checked_status !== 'rejected' && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); openCharge(b.id); }} data-access-permission="finance.fd_bg.create" data-testid={`add-charge-${b.id}`}><DollarSign className="w-4 h-4 text-red-500" /></Button>}
                {b.status === 'ACTIVE' && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); openEdit(b); }} data-access-permission="finance.fd_bg.edit" data-testid={`bg-edit-${b.id}`} aria-label={`Edit bank guarantee ${b.bg_number}`}><Pencil className="w-4 h-4 text-slate-600" /></Button>}
                <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); askDelete(b); }} data-access-permission="finance.fd_bg.delete" data-testid={`bg-delete-${b.id}`} aria-label={`Delete bank guarantee ${b.bg_number}`}><Trash2 className="w-4 h-4 text-rose-600" /></Button>
              </div>
            )},
          ]}
          data={byDaysLeft(bgs.filter(b => matchesIntent(b, intent) && matchesHaal(b, haalPick) && purposeOk(b)))}
          testIdPrefix="bg"
          emptyMessage="No Bank Guarantees"
        />
      )}

      {/* Create BG Modal — using ReportModal */}
      <ReportModal
        open={showForm}
        onClose={() => setShowForm(false)}
        title={editBg ? `Edit BG ${editBg.bg_number}` : 'Create Bank Guarantee'}
        subtitle={editBg ? 'Saving sends this BG back to Checking' : 'New BG instrument entry'}
        palette={PALETTE[1]}
        size="md"
        testId="bg-form-modal"
        footer={
          <>
            <ReportModalBtn label="Cancel" variant="secondary" palette={PALETTE[1]} onClick={() => setShowForm(false)} testId="bg-cancel-btn" />
            <ReportModalBtn label={editBg ? 'Save changes' : 'Create BG'} variant="primary" palette={PALETTE[1]} onClick={() => document.getElementById('bg-create-form')?.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }))} testId="create-bg-btn" />
          </>
        }
      >
        <form id="bg-create-form" onSubmit={saveBG} data-access-permission={editBg ? 'finance.fd_bg.edit' : 'finance.fd_bg.create'} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Site *</label><Select value={form.site_id} onValueChange={v => setForm(f => ({ ...f, site_id: v, ...(v !== f.site_id ? { linked_fd_id: '', lien_amount: '' } : {}) }))}><SelectTrigger data-testid="bg-site"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
                <div><label className="text-xs text-slate-500 block mb-1">Bank *</label><Select value={form.bank_account_id} onValueChange={v => setForm(f => ({ ...f, bank_account_id: v }))}><SelectTrigger data-testid="bg-bank"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id} data-testid={`bg-bank-option-${b.id}`}>{bankAccountLabel(b)}</SelectItem>)}</SelectContent></Select></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">BG Number *</label><Input value={form.bg_number} onChange={e => setForm(f => ({ ...f, bg_number: e.target.value }))} data-testid="bg-number" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">BG Amount *</label><Input type="number" value={form.bg_amount} onChange={e => setForm(f => ({ ...f, bg_amount: e.target.value }))} data-testid="bg-amount" /></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">Beneficiary</label><Input value={form.beneficiary_name} onChange={e => setForm(f => ({ ...f, beneficiary_name: e.target.value }))} /></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Issue Date</label><Input type="date" value={form.issue_date} onChange={e => setForm(f => ({ ...f, issue_date: e.target.value }))} /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Expiry Date *</label><Input type="date" value={form.expiry_date} onChange={e => setForm(f => ({ ...f, expiry_date: e.target.value }))} data-testid="bg-expiry" /></div>
              </div>
              <BGPurposeField purposes={purposes} value={form.purpose_id} note={form.purpose_note} required={purposeNeeded} onChange={part => setForm(f => ({ ...f, ...part }))} />
              <BGFreeFdField siteId={form.site_id} bgId={editBg?.id} value={form.linked_fd_id} lien={form.lien_amount} allowNone={oldWithoutFd} onChange={part => setForm(f => ({ ...f, ...part }))} />
          {!editBg && <FormPhotos photos={photos} siteId={form.site_id} />}
        </form>
      </ReportModal>

      {/* Add Charge Modal — ReportModal */}
      <ReportModal
        open={!!showCharge}
        onClose={() => setShowCharge(null)}
        title="Add BG Charge"
        subtitle={chargeBg ? `BG ${chargeBg.bg_number} · ${chargeBg.site_name} — site expense, impacts P&L` : 'This is a SITE EXPENSE — impacts P&L'}
        palette={PALETTE[4]}
        size="sm"
        testId="charge-modal"
        footer={
          <>
            <ReportModalBtn label="Cancel" variant="secondary" palette={PALETTE[4]} onClick={() => setShowCharge(null)} testId="charge-cancel-btn" />
            <ReportModalBtn label="Add Charge" variant="primary" palette={PALETTE[4]} data-access-permission="finance.fd_bg.create" onClick={() => document.getElementById('charge-create-form')?.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }))} testId="submit-charge-btn" />
          </>
        }
      >
        <form id="charge-create-form" onSubmit={addCharge} data-access-permission="finance.fd_bg.create" className="space-y-3">
              {chargeBank && <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600" data-testid="charge-paid-from">Debited from <b className="text-slate-800">{chargeBank}</b> — the bank of this BG</p>}
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Type *</label><Select value={chargeForm.charge_type} onValueChange={v => setChargeForm(f => ({ ...f, charge_type: v }))}><SelectTrigger data-testid="charge-type"><SelectValue /></SelectTrigger><SelectContent>{CHARGE_TYPES.map(t => <SelectItem key={t} value={t} data-testid={`charge-type-option-${t}`}>{CHARGE_LABELS[t]}</SelectItem>)}</SelectContent></Select></div>
                <div><label className="text-xs text-slate-500 block mb-1">Date *</label><Input type="date" min={chargeBg?.issue_date} value={chargeForm.charge_date} onChange={e => setChargeForm(f => ({ ...f, charge_date: e.target.value }))} data-testid="charge-date" /></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Charge amount (without GST) *</label><Input type="number" step="0.01" value={chargeForm.amount} onChange={e => setChargeForm(f => ({ ...f, amount: e.target.value }))} data-testid="charge-amount" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">GST amount</label><Input type="number" step="0.01" value={chargeForm.gst_amount} onChange={e => setChargeForm(f => ({ ...f, gst_amount: e.target.value }))} data-testid="charge-gst" /></div>
              </div>
              <p className="flex justify-between rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-900" data-testid="charge-total"><span>Total site expense</span><b className="tabular-nums">{chargeTotal.toLocaleString('en-IN', { style: 'currency', currency: 'INR' })}</b></p>
              <div><label className="text-xs text-slate-500 block mb-1">Bank reference</label><Input value={chargeForm.payment_reference} onChange={e => setChargeForm(f => ({ ...f, payment_reference: e.target.value }))} placeholder="Debit advice / UTR no." data-testid="charge-reference" /></div>
              <div><label className="text-xs text-slate-500 block mb-1">Remarks</label><Input value={chargeForm.remarks} onChange={e => setChargeForm(f => ({ ...f, remarks: e.target.value }))} data-testid="charge-remarks" /></div>
          <FormPhotos photos={chargePhotos} />
        </form>
      </ReportModal>

      {/* BG Detail Modal — ReportModal */}
      <ReportModal
        open={!!(showDetail && detailData)}
        onClose={() => setShowDetail(null)}
        title={detailData?.bg?.bg_number || 'BG Detail'}
        subtitle={detailData ? `${detailData.bg.site_name} · ${detailBankRow ? bankAccountLabel(detailBankRow) : detailData.bg.bank_name}` : ''}
        palette={PALETTE[1]}
        size="lg"
        testId="bg-detail-modal"
        footer={detailData?.bg?.status === 'ACTIVE' ? (
          <>
            <ReportModalBtn label="Delete" variant="secondary" palette={PALETTE[4]} data-access-permission="finance.fd_bg.delete" onClick={() => askDelete(detailData.bg)} testId="bg-detail-delete-btn" />
            <ReportModalBtn label="Edit" variant="secondary" palette={PALETTE[1]} data-access-permission="finance.fd_bg.edit" onClick={() => openEdit(detailData.bg)} testId="bg-detail-edit-btn" />
            {detailData.bg.checked_status !== 'rejected' && <>
              <ReportModalBtn label="Add Charge" variant="secondary" palette={PALETTE[4]} data-access-permission="finance.fd_bg.create" onClick={() => openCharge(showDetail)} testId="bg-add-charge-btn" />
              <ReportModalBtn label="Close BG" variant="primary" palette={PALETTE[4]} data-access-permission="finance.fd_bg.edit" onClick={() => closeBG(showDetail)} testId="bg-close-btn" />
            </>}
          </>
        ) : null}
      >
        {detailData && (
          <>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
              <div style={{ background: 'rgba(124,58,237,0.06)', borderRadius: 10, padding: '12px 14px' }}><p className="text-xs text-slate-500">BG Amount</p><p className="font-bold">{formatCurrency(detailData.bg.bg_amount)}</p></div>
              <div style={{ background: 'rgba(225,29,72,0.06)', borderRadius: 10, padding: '12px 14px' }}><p className="text-xs text-red-500">Total Charges</p><p className="font-bold text-red-700">{formatCurrency(detailData.bg.total_charges)}</p></div>
              <div style={{ background: 'rgba(5,150,105,0.06)', borderRadius: 10, padding: '12px 14px' }}><p className="text-xs text-slate-500">Linked FD</p><p className="font-bold">{detailData.linked_fd ? detailData.linked_fd.fd_number : 'None'}</p></div>
              <div style={{ background: 'rgba(13,148,136,0.06)', borderRadius: 10, padding: '12px 14px' }}><p className="text-xs text-slate-500">Status</p><p className="font-bold">{detailData.bg.status} <CheckStatusText status={detailData.bg.checked_status} testId="bg-detail-check" /></p>{detailData.bg.checked_status === 'rejected' && <p className="text-[11px] text-red-600" data-testid="bg-detail-rejected">Rejected: counts nowhere. Edit kariye</p>}</div>
            </div>
            <p className="mb-4 text-sm text-slate-600" data-testid="bg-detail-purpose">Purpose: <b className="text-slate-800">{purposeText(detailData.bg)}</b></p>
            <h3 className="font-semibold text-slate-700 mb-2">Charges ({detailData.charges.length})</h3>
            {detailData.charges.length === 0 ? <p className="text-sm text-slate-400">No charges yet</p> : (
              <table className="w-full text-sm">
                <thead><tr className="border-b"><th className="text-left py-2 px-2 text-xs text-slate-500">Date</th><th className="text-left py-2 px-2 text-xs text-slate-500">Type</th><th className="text-right py-2 px-2 text-xs text-slate-500">Amount</th><th className="text-right py-2 px-2 text-xs text-slate-500">GST</th><th className="text-right py-2 px-2 text-xs text-slate-500">Total</th><th className="py-2 px-2 text-xs text-slate-500">Photos</th></tr></thead>
                <tbody>{detailData.charges.map((c, i) => (
                  <tr key={c.id} className="border-b border-slate-100"><td className="py-2 px-2">{formatDate(c.charge_date)}</td><td className="py-2 px-2">{CHARGE_LABELS[c.charge_type] || c.charge_type} <CheckStatusText status={c.checked_status} testId={`bg-charge-check-${c.id}`} />{c.checked_status === 'rejected' && <span className="block text-[11px] text-red-600" data-testid={`bg-charge-rejected-${c.id}`}>Rejected: counts nowhere</span>}{(c.payment_reference || c.remarks) && <span className="block text-[11px] text-slate-500" data-testid={`bg-charge-note-${c.id}`}>{[c.payment_reference, c.remarks].filter(Boolean).join(' · ')}</span>}</td><td className="py-2 px-2 text-right">{formatCurrency(c.amount)}</td><td className="py-2 px-2 text-right">{formatCurrency(c.gst_amount)}</td><td className="py-2 px-2 text-right font-semibold">{formatCurrency(c.total_amount)}</td><td className="py-2 px-2"><AttachmentHeartBadge entityType="bg_charges" entityId={c.id} count={c.attachments?.length || 0} title="BG charge photos" /></td></tr>
                ))}</tbody>
              </table>
            )}
            <div className="mt-5"><EntryDocuments module="bg_master" entityId={detailData.bg.id} title="BG photos & documents" /></div>
          </>
        )}
      </ReportModal>

      <DeleteWithReason open={!!deleting} what="BG" name={deleting?.bg_number} onClose={() => setDeleting(null)} onDelete={deleteBG} testId="bg-delete-dialog" />
    </div>
  );
};

export default BGPage;
