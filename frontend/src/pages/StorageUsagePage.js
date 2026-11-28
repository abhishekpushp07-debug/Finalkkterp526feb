import React, { useCallback, useEffect, useState } from 'react';
import { HardDrive, Loader2, RefreshCw } from 'lucide-react';
import api from '../services/managedAxios';
import { apiError } from '../services/driveApi';
import { sizeText, whenText } from '../components/drive/driveFormat';
import { Tile } from '../components/tracking/TrackingParts';
import { StorageFoundation } from '../components/storage/StorageFoundation';
import { ShelfStrip } from '../components/storage/ShelfStrip';
import { useAuth } from '../context/AuthContext';

const monthName = key => (/^\d{4}-\d{2}$/.test(key) ? new Date(`${key}-01T00:00:00`).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' }) : 'Taarikh nahi');

const Breakdown = ({ title, rows, testId, name = r => r.name }) => {
  const top = Math.max(1, ...rows.map(r => r.bytes + r.removed_bytes));
  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={testId}>
      <h2 className="border-b border-slate-100 px-5 py-3 text-base font-black text-slate-900 md:text-lg">{title}</h2>
      {!rows.length && <p className="px-5 py-6 text-sm text-slate-500">Abhi koi file nahi.</p>}
      <ul className="divide-y divide-slate-100">
        {rows.map(row => (
          <li key={row.key || 'none'} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-4 px-5 py-3" data-testid={`${testId}-row-${row.key || 'none'}`}>
            <div className="min-w-0">
              <p className="truncate text-sm font-bold text-slate-900">{name(row)}</p>
              <div className="mt-1.5 flex h-2 overflow-hidden rounded-full bg-slate-100">
                <span className="h-full bg-teal-600" style={{ width: `${(row.bytes / top) * 100}%` }} />
                <span className="h-full bg-slate-300" style={{ width: `${(row.removed_bytes / top) * 100}%` }} />
              </div>
              <p className="mt-1 text-xs text-slate-500">{row.files} file{row.removed_files ? ` · ${row.removed_files} hatayi gayi (${sizeText(row.removed_bytes)})` : ''}</p>
            </div>
            <p className="text-right text-sm font-black tabular-nums text-slate-900">{sizeText(row.bytes + row.removed_bytes)}</p>
          </li>
        ))}
      </ul>
    </section>
  );
};

export default function StorageUsagePage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const load = useCallback(() => {
    setLoading(true);
    api.get('/api/storage/usage').then((res) => { setData(res.data); setError(''); })
      .catch(e => setError(apiError(e, 'Storage ka hisaab load nahi hua'))).finally(() => setLoading(false));
  }, []);
  useEffect(() => { load(); }, [load]);
  const { user } = useAuth();
  const t = data?.totals;
  return (
    <div className="mx-auto max-w-[1400px] space-y-6 pb-10" data-testid="storage-usage-page">
      <header className="rounded-3xl bg-slate-950 px-6 py-6 text-white shadow-xl md:px-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-teal-400 text-slate-950"><HardDrive className="h-6 w-6" /></span>
            <div>
              <h1 className="text-3xl font-black tracking-tight md:text-4xl" data-testid="storage-usage-title">Photo Storage ka Hisaab</h1>
              <p className="mt-1 max-w-2xl text-sm text-slate-300">Company ki photos, PDF aur Drive ki files kitni jagah le rahi hain: mahine, entry type, site aur file type ke hisaab se.</p>
            </div>
          </div>
          <button type="button" onClick={load} disabled={loading} data-testid="storage-usage-refresh" className="flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-bold text-white transition-colors hover:bg-white/20 disabled:opacity-50">
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />Refresh
          </button>
        </div>
      </header>
      {error && <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="storage-usage-error">{error}</p>}
      {!data && loading && <div className="flex items-center gap-2 py-10 text-sm text-slate-500" data-testid="storage-usage-loading"><Loader2 className="h-4 w-4 animate-spin" />Hisaab ban raha hai…</div>}
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Tile label="Storage me kul" value={sizeText(t.stored_bytes)} sub="Chalu + hatayi gayi files" tone="sky" testId="storage-total-size" />
            <Tile label="Chalu files" value={t.files} sub={sizeText(t.bytes)} tone="green" testId="storage-live-files" />
            <Tile label="Hatayi gayi (abhi rakhi hain)" value={t.removed_files} sub={sizeText(t.removed_bytes)} testId="storage-removed-files" />
            <Tile label="Abhi yahan save hoti hain" value={data.storage?.label || 'Taiyar nahi'} sub={data.storage?.message || `Hisaab bana: ${whenText(data.generated_at)}`} testId="storage-driver" />
          </div>
          {data.shelves && <ShelfStrip shelves={data.shelves} stored={t.stored_bytes} />}
          {user?.is_owner && <StorageFoundation onChanged={load} />}
          <div className="grid gap-5 xl:grid-cols-2">
            <Breakdown title="Mahine ke hisaab se" rows={data.by_month} testId="storage-by-month" name={r => monthName(r.key)} />
            <Breakdown title="Entry type ke hisaab se" rows={data.by_module} testId="storage-by-module" />
            <Breakdown title="Site ke hisaab se (top 40)" rows={data.by_site} testId="storage-by-site" />
            <div className="space-y-5">
              <Breakdown title="File type" rows={data.by_kind} testId="storage-by-kind" />
              <Breakdown title="Kahan rakhi hain" rows={data.by_driver} testId="storage-by-driver" />
            </div>
          </div>
          <ul className="space-y-1 rounded-2xl border border-slate-200 bg-white px-5 py-4 text-sm text-slate-600" data-testid="storage-notes">
            <li>Hari patti = chalu files, grey patti = hatayi gayi files.</li>
            {data.notes.map(note => <li key={note}>{note}</li>)}
          </ul>
        </>
      )}
    </div>
  );
}
