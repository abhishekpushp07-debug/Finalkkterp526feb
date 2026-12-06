import React, { useState, useEffect } from 'react';
import { DriveShortcut } from '../components/drive/DriveShortcut';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { SourcePositionReport } from '../components/reports/SourcePositionReport';
import { DepositFundingField, DepositLossField } from '../components/access/SourceFields';
import { bankAccountLabel, loadBankOptions } from '../services/bankOptions';
import { GlobalHistoryButton } from '../components/access/GlobalHistory';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import {
  Plus, Loader2, Building2, Eye, Lock, Unlock, X, ArrowLeft,
  Filter, Landmark, Shield, Link2, Download, Pencil, Trash2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { ReportModal, ReportModalBtn } from '../components/ReportModal.jsx';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { toast } from 'sonner';
import { IntentBar, IntentSwitch, matchesIntent } from '../components/fdbg/BreakIntent';
import { HaalChip, byDaysLeft, matchesHaal } from '../components/fdbg/Haal';
import axios from '../services/managedAxios';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { RejectedBadges } from '../components/RejectedBadge';
import { RejectedRows, rejectedPickFromUrl } from '../components/RejectedRows';
import { todayIST } from '../utils/istDate';
import { DeleteWithReason } from '../components/fdbg/DeleteWithReason';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const freshForm = () => ({ site_id: '', bank_account_id: '', fd_number: '', principal_amount: '', start_date: todayIST(), maturity_date: '', interest_rate: '', notes: '' });
const editForm = f => ({ site_id: f.site_id || '', bank_account_id: f.bank_account_id || '', fd_number: f.fd_number || '', principal_amount: String(f.principal_amount ?? ''), start_date: f.start_date || '',
  maturity_date: f.maturity_date || '', interest_rate: f.interest_rate == null ? '' : String(f.interest_rate), maturity_amount: f.maturity_amount && f.maturity_amount !== f.principal_amount ? f.maturity_amount : null, notes: f.notes || '', funding_basis: f.funding_basis || 'funded' });
const deleteBlock = f => (f.status !== 'ACTIVE' ? 'This FD is broken, closed or released: it cannot be deleted'
  : f.active_bg_numbers?.length ? `This FD is linked to BG ${f.active_bg_numbers.join(', ')}. First change that BG's FD` : '');
const statusColors = { ACTIVE: 'bg-emerald-100 text-emerald-700', CLOSED: 'bg-slate-100 text-slate-600', MATURED: 'bg-blue-100 text-blue-700', BROKEN: 'bg-amber-100 text-amber-700', EXPIRED: 'bg-red-100 text-red-600', CLAIMED: 'bg-red-100 text-red-700' };
const FD_REJECTED = ['fd_master', 'fd_cash_movements'];

const FDPage = () => {
  const [sourceParams] = useSearchParams();
  const requestedSource = sourceParams.get('source');
  const [intent, setIntent] = useState(sourceParams.get('intent') || '');
  const [intentKey, setIntentKey] = useState(0);
  const [haalPick, setHaalPick] = useState(sourceParams.get('haal') || '');
  const [rejectedPick, setRejectedPick] = useState(() => rejectedPickFromUrl(FD_REJECTED));
  const navigate = useNavigate();
  const [originalSource, setOriginalSource] = useState(null);
  const [sourceError, setSourceError] = useState('');
  const { sites } = useSite();
  const [fds, setFds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [banks, setBanks] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [showClose, setShowClose] = useState(null);
  const [editFd, setEditFd] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const photos = useFormPhotos();
  const [filters, setFilters] = useState({ site_id: '', status: '' });
  const [form, setForm] = useState(freshForm);
  const [closeForm, setCloseForm] = useState({ amount_received: '', interest_earned: '0', close_date: todayIST(), interest_to_site: true });

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_id) params.site_id = filters.site_id;
      if (filters.status) params.status = filters.status;
      const r = await api.get('/api/fd-bg/fd', { params });
      setFds(r.data.fds || []); setIntentKey(k => k + 1);
    } catch { toast.error('Failed to load FDs'); }
    finally { setLoading(false); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); loadBankOptions().then(setBanks).catch(() => toast.error('Bank accounts could not be loaded')); }, []);

  useEffect(() => {
    let cancelled = false;
    setOriginalSource(null); setSourceError('');
    if (requestedSource) api.get(`/api/fd-bg/fd/${encodeURIComponent(requestedSource)}`).then(({ data }) => {
      const { movements, ...position } = data.position || {};
      if (!cancelled) setOriginalSource({ report_name: 'Original FD', basis: 'Original source record and recorded cash movements',
        period: { from: data.fd.start_date, to: data.fd.close_date || 'Current source' }, sections: {
          original_record: [data.fd], position: { ...position, movements_counted: (movements || []).length }, cash_movements: data.cash_movements, linked_guarantees: data.linked_bgs,
          coverage: { more_cash_movements_available: data.has_more_cash_movements, more_linked_guarantees_available: data.has_more_linked_bgs || false }
        } });
    }).catch(() => { if (!cancelled) setSourceError('Original FD is unavailable or access is denied'); });
    return () => { cancelled = true; };
  }, [requestedSource]);

  const openNew = () => { setEditFd(null); setForm(freshForm()); setShowForm(true); };
  const openEdit = f => { setEditFd(f); setForm(editForm(f)); setShowForm(true); };
  const openingFd = editFd?.funding_basis === 'opening_balance';

  const saveFD = async (e) => {
    e.preventDefault();
    if (!form.site_id || !form.bank_account_id || !form.fd_number || !form.principal_amount) { toast.error('Fill required fields'); return; }
    const body = { ...form, principal_amount: parseFloat(form.principal_amount), interest_rate: form.interest_rate === '' ? null : parseFloat(form.interest_rate) };
    try {
      if (editFd) {
        await api.put(`/api/fd-bg/fd/${editFd.id}`, body);
        toast.success('FD updated · sent to Checking'); setShowForm(false); load();
        return;
      }
      const res = await api.post('/api/fd-bg/fd', body);
      toast.success('FD created'); await photos.saveTo('fd_master', res.data?.fd?.id); setShowForm(false); load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const askDelete = f => { const block = deleteBlock(f); if (block) { toast.error(block); return; } setDeleting(f); };
  const deleteFD = async reason => {
    try {
      const r = await api.post(`/api/fd-bg/fd/${deleting.id}/delete`, { reason });
      toast.success(r.data?.message || 'FD deleted'); load(); return true;
    } catch (err) { toast.error(err.response?.data?.detail || 'Delete failed'); return false; }
  };

  const closeFD = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/api/fd-bg/fd/${showClose}/close`, { ...closeForm, principal_loss: Number(closeForm.principal_loss || 0), amount_received: parseFloat(closeForm.amount_received), interest_earned: parseFloat(closeForm.interest_earned) || 0 });
      toast.success('FD closed'); setShowClose(null); load();
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed'); }
  };

  const counted = fds.filter(f => f.checked_status !== 'rejected');
  const activeFDs = counted.filter(f => f.status === 'ACTIVE');
  const totalPrincipal = activeFDs.filter(f => f.funding_basis !== 'record_only').reduce((s, f) => s + (f.principal_remaining ?? f.principal_amount ?? 0), 0);

  if (requestedSource) return <div className="min-w-0 space-y-5" data-testid="fd-original-source">
    {originalSource ? <SourcePositionReport data={originalSource} /> : <p data-testid="fd-source-status">{sourceError || 'Opening original source…'}</p>}
  </div>;

  return (
    <div className="space-y-5" data-testid="fd-page">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-cyan-600 to-blue-700"><Landmark className="w-6 h-6 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-slate-900">Fixed Deposits<RejectedBadges modules={FD_REJECTED} onShow={setRejectedPick} active={rejectedPick} /></h1><p className="text-sm text-slate-500">Asset tracking — NOT expense</p></div>
          <DriveShortcut root="fd" label="FD ka Drive folder" />
        </div>
        <Button onClick={openNew} className="bg-cyan-600 hover:bg-cyan-700" data-testid="new-fd-btn"><Plus className="w-4 h-4 mr-2" />New FD</Button>
      </div>

      <IntentBar page="fd" intent={intent} onPick={setIntent} refreshKey={intentKey} haalPick={haalPick} onHaal={setHaalPick} />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <FloatCard bg={PALETTE[6].bg} accent={PALETTE[6].accent} shadow={PALETTE[6].shadow}>
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: PALETTE[6].accent, textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Active FDs</p><p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{activeFDs.length}</p></div>
        </FloatCard>
        <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: '#64748b', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Total Principal</p><p style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{formatCurrency(totalPrincipal)}</p></div>
        </FloatCard>
        <FloatCard bg="linear-gradient(145deg,#f8fafc,#f1f5f9)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: '#64748b', textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Total FDs</p><p style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>{fds.length}</p></div>
        </FloatCard>
        <FloatCard bg={PALETTE[3].bg} accent={PALETTE[3].accent} shadow={PALETTE[3].shadow}>
          <div style={{ padding: '12px 14px' }}><p style={{ fontSize: 9, color: PALETTE[3].accent, textTransform: 'uppercase', fontWeight: 800, margin: '0 0 3px' }}>Interest Earned</p><p style={{ fontSize: 16, fontWeight: 900, color: PALETTE[3].accent, margin: 0 }}>{formatCurrency(counted.reduce((s, f) => s + (f.interest_earned || 0), 0))}</p></div>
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
            <Select value={filters.status || 'all'} onValueChange={v => setFilters(f => ({ ...f, status: v === 'all' ? '' : v }))}><SelectTrigger className="w-[130px] h-9"><SelectValue placeholder="All" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="ACTIVE">Active</SelectItem><SelectItem value="MATURED">Matured</SelectItem><SelectItem value="BROKEN">Broken</SelectItem></SelectContent></Select>
          </div>
          <button onClick={load} style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: PALETTE[6].accent, borderRadius: 8, cursor: 'pointer', background: `rgba(${PALETTE[6].shadow},0.08)`, border: `1px solid rgba(${PALETTE[6].shadow},0.2)`, marginTop: 20 }}>
            <Filter style={{ width: 13, height: 13 }} />Apply
          </button>
        </div>
      </FloatCard>

      {rejectedPick ? <RejectedRows module={rejectedPick} onClose={() => setRejectedPick('')} onOpen={r => navigate(`/fd?source=${r.parent_id}`)} /> : loading ? <SkeletonTable rows={6} cols={5} /> : (
        <ResponsiveTable
          columns={[
            { key: 'fd_number', label: 'FD No', priority: 1, render: f => <span className="font-mono text-cyan-700 font-medium">{f.fd_number}</span> },
            { key: 'principal_amount', label: 'Principal', priority: 1, align: 'right', render: f => <span className="font-semibold" data-testid={`fd-principal-display-${f.id}`}>{formatCurrency(f.principal_amount)}<span className="block text-xs font-normal">{f.funding_basis === 'record_only' ? 'Record only · no bank posting' : `Remaining ${formatCurrency(f.principal_remaining ?? f.principal_amount)}`}</span></span> },
            { key: 'site_name', label: 'Site', priority: 2, render: f => <span className="text-slate-700">{f.site_name}</span> },
            { key: 'bank_name', label: 'Bank', priority: 3, render: f => <span className="text-slate-600 text-xs">{f.bank_name}</span> },
            { key: 'maturity_date', label: 'Maturity', priority: 2, render: f => <span className="text-slate-600 text-xs">{formatDate(f.maturity_date)}</span> },
            { key: 'status', label: 'Status', priority: 1, render: f => <div><span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColors[f.status] || 'bg-slate-100'}`}>{f.status}</span> <CheckStatusText status={f.checked_status} testId={`fd-check-${f.id}`} />{f.checked_status === 'rejected' && <p className="mt-1 text-[11px] text-red-600" data-testid={`fd-rejected-${f.id}`}>Rejected: counts nowhere. Edit kariye</p>}</div> },
            { key: 'haal', label: 'Abhi ka haal', priority: 1, render: f => <HaalChip kind="fd" record={f} /> },
            { key: 'intent', label: 'Plan', priority: 1, render: f => <div><IntentSwitch kind="fd" record={f} onChanged={load} />{f.status === 'ACTIVE' && <p className="mt-1 text-[11px] text-slate-500" data-testid={`fd-bgs-${f.id}`}>{f.active_bg_numbers?.length ? `BG: ${f.active_bg_numbers.join(', ')}` : 'Koi BG nahi'}</p>}</div> },
            { key: 'history', label: '', priority: 1, render: f => <div className="flex items-center gap-1"><AttachmentHeartBadge entityType="fd_master" entityId={f.id} count={f.attachments?.length || 0} title={`FD ${f.fd_number} photos`} /><GlobalHistoryButton module="fd_master" recordId={f.id} testId={`fd-history-${f.id}`} /></div> },
            { key: 'action', label: '', priority: 1, render: f => <div className="flex items-center gap-1">
              {f.status === 'ACTIVE' && f.checked_status !== 'rejected' && <Button size="sm" variant="ghost" data-access-permission="finance.fd_bg.edit" onClick={e => { e.stopPropagation(); setShowClose(f.id); setCloseForm(c => ({ ...c, amount_received: String(f.funding_basis === 'record_only' ? 0 : (f.principal_remaining ?? f.principal_amount)), interest_earned: '0', principal_loss: '0' })); }} data-testid={`close-fd-${f.id}`}><Unlock className="w-4 h-4" /></Button>}
              {f.status === 'ACTIVE' && <Button size="sm" variant="ghost" data-access-permission="finance.fd_bg.edit" onClick={e => { e.stopPropagation(); openEdit(f); }} data-testid={`fd-edit-${f.id}`} aria-label={`Edit fixed deposit ${f.fd_number}`}><Pencil className="w-4 h-4 text-slate-600" /></Button>}
              <Button size="sm" variant="ghost" data-access-permission="finance.fd_bg.delete" onClick={e => { e.stopPropagation(); askDelete(f); }} data-testid={`fd-delete-${f.id}`} aria-label={`Delete fixed deposit ${f.fd_number}`}><Trash2 className="w-4 h-4 text-rose-600" /></Button>
            </div> },
          ]}
          data={byDaysLeft(fds.filter(f => matchesIntent(f, intent) && matchesHaal(f, haalPick)))}
          testIdPrefix="fd"
          emptyMessage="No Fixed Deposits"
        />
      )}

      {/* Create FD Modal — ReportModal wrapper only, form unchanged */}
      <ReportModal
        open={showForm}
        onClose={() => setShowForm(false)}
        title={editFd ? `Edit FD ${editFd.fd_number}` : 'Create Fixed Deposit'}
        subtitle={editFd ? 'Saving sends this FD back to Checking' : 'Asset tracking — NOT an expense'}
        palette={PALETTE[6]}
        size="md"
        testId="fd-form-modal"
      >
        <form onSubmit={saveFD} data-access-permission={editFd ? 'finance.fd_bg.edit' : 'finance.fd_bg.create'} className="space-y-3">
              {openingFd ? <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600" data-testid="fd-opening-note">From Opening Balances: its amount, bank, site and start date are changed there.</p>
                : <DepositFundingField value={form.funding_basis} onFundingChange={value => setForm(f => ({ ...f, funding_basis: value }))} />}
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Site *</label><Select value={form.site_id} onValueChange={v => setForm(f => ({ ...f, site_id: v }))}><SelectTrigger data-testid="fd-site"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
                <div><label className="text-xs text-slate-500 block mb-1">Bank *</label><Select value={form.bank_account_id} onValueChange={v => setForm(f => ({ ...f, bank_account_id: v }))}><SelectTrigger data-testid="fd-bank"><SelectValue placeholder="Select..." /></SelectTrigger><SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id} data-testid={`fd-bank-option-${b.id}`}>{bankAccountLabel(b)}</SelectItem>)}</SelectContent></Select></div>
              </div>
              <div><label className="text-xs text-slate-500 block mb-1">FD Number *</label><Input value={form.fd_number} onChange={e => setForm(f => ({ ...f, fd_number: e.target.value }))} data-testid="fd-number" /></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Principal *</label><Input type="number" value={form.principal_amount} onChange={e => setForm(f => ({ ...f, principal_amount: e.target.value }))} data-testid="fd-principal" /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Interest Rate %</label><Input type="number" step="0.01" value={form.interest_rate} onChange={e => setForm(f => ({ ...f, interest_rate: e.target.value }))} /></div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className="text-xs text-slate-500 block mb-1">Start Date *</label><Input type="date" value={form.start_date} onChange={e => setForm(f => ({ ...f, start_date: e.target.value }))} /></div>
                <div><label className="text-xs text-slate-500 block mb-1">Maturity Date *</label><Input type="date" value={form.maturity_date} onChange={e => setForm(f => ({ ...f, maturity_date: e.target.value }))} data-testid="fd-maturity" /></div>
              </div>
              {!editFd && <FormPhotos photos={photos} siteId={form.site_id} />}
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowForm(false)} data-testid="fd-cancel-btn">Cancel</Button>
                <Button type="submit" className="bg-cyan-600 hover:bg-cyan-700" data-testid="create-fd-btn">{editFd ? 'Save changes' : 'Create FD'}</Button>
              </div>
        </form>
      </ReportModal>

      {/* Close FD Modal — ReportModal wrapper only, form unchanged */}
      <ReportModal
        open={!!showClose}
        onClose={() => setShowClose(null)}
        title="Close / Mature FD"
        subtitle="Record FD closure and interest received"
        palette={PALETTE[3]}
        size="sm"
        testId="fd-close-modal"
      >
        <form onSubmit={closeFD} className="space-y-3">
              <DepositLossField value={closeForm.principal_loss} onLossChange={value => setCloseForm(f => ({ ...f, principal_loss: value }))} />
              <div><label className="text-xs text-slate-500 block mb-1">Amount Received *</label><Input type="number" value={closeForm.amount_received} onChange={e => setCloseForm(f => ({ ...f, amount_received: e.target.value }))} data-testid="close-amount" /></div>
              <div><label className="text-xs text-slate-500 block mb-1">Interest Earned</label><Input type="number" value={closeForm.interest_earned} onChange={e => setCloseForm(f => ({ ...f, interest_earned: e.target.value }))} data-testid="close-interest" /></div>
              <div><label className="text-xs text-slate-500 block mb-1">Close Date</label><Input type="date" value={closeForm.close_date} onChange={e => setCloseForm(f => ({ ...f, close_date: e.target.value }))} /></div>
              <div className="flex justify-end gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setShowClose(null)}>Cancel</Button>
                <Button type="submit" className="bg-cyan-600 hover:bg-cyan-700" data-testid="submit-close-btn">Close FD</Button>
              </div>
        </form>
      </ReportModal>

      <DeleteWithReason open={!!deleting} what="FD" name={deleting?.fd_number} onClose={() => setDeleting(null)} onDelete={deleteFD} testId="fd-delete-dialog" />
    </div>
  );
};

export default FDPage;
