import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Plus, RefreshCw, Landmark, FileCheck2 } from 'lucide-react';
import { toast } from 'sonner';
import { openingAPI, openingError } from '../services/openingApi';
import { formatReportMoney } from '../services/reportMoney';
import { ScopedControl } from '../components/access/ScopedControl';
import { OpeningForm } from '../components/opening/OpeningForm';
import { OpeningEditForm } from '../components/opening/OpeningEditForm';
import { RejectedNote } from '../components/checking/CheckStatusBadge';
import { OpeningSettlement } from '../components/opening/OpeningSettlement';
import { SpecialisedSettlement } from '../components/opening/SpecialisedSettlement';
import { downloadSourceReport } from '../components/reports/SourcePositionReport';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '../components/ui/dialog';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { RejectedBadges } from '../components/RejectedBadge';

export default function OpeningBalancesPage() {
  const [params] = useSearchParams();
  const [data, setData] = useState({ entries: [], total: 0 });
  const [kinds, setKinds] = useState([]);
  const [page, setPage] = useState(1);
  const [asOf, setAsOf] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState(null);
  const [editing, setEditing] = useState(false);
  const [existing, setExisting] = useState(null);
  const showExisting = async () => {
    if (existing !== null) { setExisting(null); return; }
    try { const r = await openingAPI.existing(); setExisting(r.data.entries); }
    catch (e) { toast.error(openingError(e)); }
  };
  const exportRegister = async () => {
    try { const r = await openingAPI.export({ as_of: asOf || undefined }); await downloadSourceReport(r.data, 'excel'); }
    catch (e) { toast.error(openingError(e)); }
  };
  const load = useCallback(async () => {
    setLoading(true);
    try { const r = await openingAPI.list({ page, as_of: asOf || undefined }); setData(r.data); setError(''); }
    catch (e) { setError(openingError(e)); } finally { setLoading(false); }
  }, [page, asOf]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { openingAPI.catalog().then(r => setKinds(r.data.kinds)).catch(e => setError(openingError(e))); }, []);
  useEffect(() => { if (params.get('source_id')) openingAPI.detail(params.get('source_id')).then(r => setSelected(r.data.entry)).catch(e => setError(openingError(e))); }, [params]);
  const action = async command => {
    setBusy(true);
    try { const r = await openingAPI.action(selected.id, command); setSelected(r.data.entry); toast.success(command === 'post' ? 'Opening posted once' : command === 'verify' ? 'Opening verified' : 'Draft cancelled'); await load(); }
    catch (e) { toast.error(openingError(e)); } finally { setBusy(false); }
  };
  return <main data-testid="opening-balances-page" className="max-w-6xl mx-auto space-y-6 min-w-0">
    <header className="border-b pb-5 flex flex-wrap items-center justify-between gap-4">
      <div><p className="text-xs font-semibold text-teal-700 mb-2">MASTERS / FINANCIAL POSITIONS</p><h1 data-testid="opening-balances-heading" className="text-3xl font-bold flex items-center gap-3"><Landmark className="text-teal-700 shrink-0" />Opening balances<RejectedBadges modules={['opening_balances']} /></h1></div>
      <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.create' }} data-testid="opening-new-button" disabled={!kinds.length} onClick={() => setCreating(true)}><Plus className="w-4 h-4 mr-2" />New opening</ScopedControl>
    </header>
    <div className="flex flex-wrap items-end gap-3">
      <label className="text-sm space-y-1">Effective through<ScopedControl as={Input} policy={{ action: 'local' }} data-testid="opening-as-of" type="date" value={asOf} onChange={e => { setAsOf(e.target.value); setPage(1); }} /></label>
      <ScopedControl as={Button} policy={{ action: 'local' }} data-testid="opening-refresh-button" variant="outline" onClick={load}><RefreshCw className="w-4 h-4 mr-2" />Refresh</ScopedControl>
      <ScopedControl as={Button} policy={{ action: 'local' }} data-testid="opening-existing-toggle" variant="outline" onClick={showExisting}>{existing === null ? 'Existing source openings' : 'Hide existing openings'}</ScopedControl>
      <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.export' }} data-testid="opening-export-excel" variant="outline" onClick={exportRegister}>Export Excel</ScopedControl>
      <p className="text-sm text-slate-500 py-2" data-testid="opening-total-count">{data.total} entries</p>
    </div>
    {error && <p role="alert" data-testid="opening-list-error" className="text-red-700 break-words">{error}</p>}
    {existing !== null && <section className="border-y py-4 space-y-3"><h2 className="font-semibold" data-testid="opening-existing-heading">Existing source openings · read only</h2>
      {!existing.length && <p data-testid="opening-existing-empty">No other source openings in this scope.</p>}
      {existing.map(r => <div key={`${r.kind}-${r.id}`} className="flex flex-wrap justify-between gap-2 border-b pb-2 text-sm min-w-0"><p className="break-words min-w-0" data-testid={`existing-opening-name-${r.kind}-${r.id}`}>{r.entity_name} · {r.kind}</p>
        <p data-testid={`existing-opening-amount-${r.kind}-${r.id}`}>{formatReportMoney(r.amount)} {r.direction}</p><p className="w-full text-xs text-slate-500" data-testid={`existing-opening-date-${r.kind}-${r.id}`}>{r.effective_date || 'Opening date missing — not inferred'}</p></div>)}
    </section>}
    {loading ? <p data-testid="opening-loading">Loading openings…</p> : !data.entries.length ? <div className="border-y py-16 text-center"><FileCheck2 className="mx-auto w-9 h-9 text-teal-600 mb-3" /><p data-testid="opening-empty">No opening entries in this register.</p></div> :
      <div className="divide-y border-y">{data.entries.map(row => <article key={row.id} className="py-4 flex flex-wrap justify-between gap-4 min-w-0" data-testid={`opening-row-${row.id}`}>
        <div className="min-w-0 flex-1"><p className="font-semibold break-words" data-testid={`opening-name-${row.id}`}>{row.entity_name}</p><p className="text-sm text-slate-500 break-words" data-testid={`opening-reference-${row.id}`}>{row.reference} · {kinds.find(k => k.key === row.kind)?.label || row.kind}</p>
          <p className="text-xs mt-1" data-testid={`opening-date-${row.id}`}>{row.effective_date} · <span data-testid={`opening-status-${row.id}`} className={row.checked_status === 'rejected' ? 'text-red-600 font-semibold' : row.status === 'posted' ? 'text-teal-700' : 'text-amber-700'}>{row.status} / {row.checked_status === 'flagged' ? '2nd Opinion' : row.checked_status}</span></p></div>
        <div className="text-right"><p className="font-semibold tabular-nums" data-testid={`opening-amount-${row.id}`}>{formatReportMoney(row.kind === 'bank' && row.direction === 'debit' ? -row.amount : row.amount)} {row.kind === 'party' ? row.direction : ''}</p>
          <AttachmentHeartBadge entityType="opening_balances" entityId={row.id} count={row.attachments?.length || 0} title="Opening balance proof" />
          <ScopedControl as={Button} policy={{ action: 'local' }} data-testid={`opening-review-${row.id}`} size="sm" variant="ghost" onClick={() => setSelected(row)}>View / review</ScopedControl></div>
      </article>)}</div>}
    <div className="flex items-center justify-between gap-3">
      <ScopedControl as={Button} policy={{ action: 'local' }} data-testid="opening-page-previous" variant="outline" disabled={page === 1 || loading} onClick={() => setPage(p => p - 1)}>Previous</ScopedControl>
      <p className="text-sm" data-testid="opening-page-number">Page {page}</p>
      <ScopedControl as={Button} policy={{ action: 'local' }} data-testid="opening-page-next" variant="outline" disabled={page * 50 >= data.total || loading} onClick={() => setPage(p => p + 1)}>Next</ScopedControl>
    </div>
    <ScopedControl as={Dialog} policy={{ action: 'local' }} data-testid="opening-create-dialog" open={creating} onOpenChange={setCreating}>
      <DialogContent data-testid="opening-create-content" className="max-h-[88vh] overflow-y-auto w-[calc(100%-2rem)] max-w-xl"><DialogHeader><DialogTitle>New opening</DialogTitle><DialogDescription>Initial position • individual effective date</DialogDescription></DialogHeader>
        <OpeningForm kinds={kinds} onSaved={entry => { setCreating(false); setSelected(entry); load(); }} />
      </DialogContent>
    </ScopedControl>
    <ScopedControl as={Dialog} policy={{ action: 'local' }} data-testid="opening-review-dialog" open={!!selected} onOpenChange={v => { if (!busy && !v) { setSelected(null); setEditing(false); } }}>
      <DialogContent data-testid="opening-review-content" className="max-h-[88vh] overflow-y-auto w-[calc(100%-2rem)] max-w-xl"><DialogHeader><DialogTitle>Opening review</DialogTitle><DialogDescription>{selected?.reference}</DialogDescription></DialogHeader>
        {selected && <div className="space-y-4 min-w-0"><p data-testid="opening-review-name" className="font-semibold break-words">{selected.entity_name}</p><p data-testid="opening-review-amount" className="text-2xl font-bold">{formatReportMoney(selected.kind === 'bank' && selected.direction === 'debit' ? -selected.amount : selected.amount)}</p>
          <p data-testid="opening-review-date">Effective {selected.effective_date} · {selected.kind} · {selected.status}</p>
          <p data-testid="opening-review-notes" className="text-sm break-words">{selected.notes}</p>
          <RejectedNote status={selected.checked_status} testId="opening-rejected-note" fix={selected.status === 'posted' ? 'Edit karke (sahi rakam ke saath dobara post hoga)' : 'Edit karke'} />
          {selected.status !== 'cancelled' && (editing
            ? <OpeningEditForm entry={selected} onCancel={() => setEditing(false)} onSaved={async entry => { setSelected(entry); setEditing(false); await load(); }} />
            : <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.edit' }} data-testid="opening-edit" variant="outline" size="sm" disabled={busy} onClick={() => setEditing(true)}>Edit</ScopedControl>)}
          {selected.status === 'draft' && selected.checked_status !== 'rejected' && <><p className="text-sm text-amber-800 bg-amber-50 p-3 rounded-md" data-testid="opening-post-confirmation">Posting locks the date and source (amount stays editable only for bank, wallet and party openings). No new expense, income or funding payment will be created.</p><div className="flex flex-wrap gap-2">
            <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.edit' }} data-testid="opening-confirm-post" disabled={busy} onClick={() => action('post')}>Confirm & post</ScopedControl>
            <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.delete' }} data-testid="opening-cancel-draft" variant="outline" disabled={busy} onClick={() => action('cancel')}>Cancel draft</ScopedControl></div></>}
          {selected.status === 'posted' && !['checked', 'rejected', 'flagged'].includes(selected.checked_status) && <ScopedControl as={Button} policy={{ permission: 'masters.opening_balance.approve' }} data-testid="opening-verify" disabled={busy} onClick={() => action('verify')}>Verify source</ScopedControl>}
          {selected.status === 'posted' && selected.checked_status !== 'rejected' && selected.kind === 'government' && <OpeningSettlement entry={selected} />}
          {selected.status === 'posted' && selected.checked_status !== 'rejected' && ['supplier_retention', 'supplier_tax', 'salary_arrears', 'loan_interest_due', 'loan_interest_credit'].includes(selected.kind) && <SpecialisedSettlement entry={selected} onRecorded={async () => { setSelected((await openingAPI.detail(selected.id)).data.entry); await load(); }} />}
        </div>}
      </DialogContent>
    </ScopedControl>
  </main>;
}