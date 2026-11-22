import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { FolderOpen, History, LayoutGrid, Loader2, Search, X } from 'lucide-react';
import { apiError, driveHome } from '../services/driveApi';
import { DriveActivity } from '../components/drive/DriveActivity';
import { DriveBrowser } from '../components/drive/DriveBrowser';
import { DriveHome } from '../components/drive/DriveHome';
import { DriveSearch } from '../components/drive/DriveSearch';
import { sizeText } from '../components/drive/driveFormat';

const Stat = ({ label, value, testId }) => (
  <div className="rounded-2xl bg-white/10 px-4 py-3">
    <p className="text-[11px] font-bold uppercase tracking-wider text-slate-300">{label}</p>
    <p className="text-xl font-black tabular-nums text-white" data-testid={testId}>{value}</p>
  </div>
);

const CompanyCard = ({ home }) => (
  <header className="rounded-3xl bg-slate-950 px-6 py-6 text-white shadow-xl md:px-8" data-testid="drive-company-card">
    <div className="flex flex-wrap items-center justify-between gap-5">
      <div className="flex min-w-0 items-center gap-4">
        <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-amber-400 text-slate-950"><FolderOpen className="h-7 w-7" /></span>
        <div className="min-w-0">
          <p className="text-xs font-bold uppercase tracking-wider text-amber-300">Company Drive</p>
          <h1 className="truncate text-3xl font-black tracking-tight md:text-4xl" data-testid="drive-company-name">{home?.company?.name || 'Company'}</h1>
          <p className="mt-1 text-sm text-slate-300" data-testid="drive-storage-label">{home ? (home.storage.ready ? `Files ${home.storage.label} me safe hain` : 'File storage abhi taiyar nahi hai') : 'Khul raha hai…'}</p>
        </div>
      </div>
      {home && (
        <div className="grid grid-cols-3 gap-2">
          <Stat label="Folder" value={home.totals.folders} testId="drive-total-folders" />
          <Stat label="Files" value={home.totals.files} testId="drive-total-files" />
          <Stat label="Size" value={sizeText(home.totals.bytes)} testId="drive-total-size" />
        </div>
      )}
    </div>
  </header>
);

export default function DrivePage() {
  const [params, setParams] = useSearchParams();
  const root = params.get('root');
  const folder = params.get('folder');
  const query = params.get('q') || '';
  const tab = params.get('tab') === 'history' ? 'history' : 'files';
  const [home, setHome] = useState(null);
  const [error, setError] = useState('');
  const [text, setText] = useState(query);
  const loadHome = useCallback(() => driveHome().then(setHome).catch(e => setError(apiError(e, 'Drive nahi khula'))), []);
  useEffect(() => { loadHome(); }, [loadHome]);
  useEffect(() => { setText(query); }, [query]);

  const place = (nextRoot, nextFolder) => setParams({ ...(nextRoot ? { root: nextRoot } : {}), ...(nextFolder ? { folder: nextFolder } : {}) });
  const setTab = next => setParams({ ...(root ? { root } : {}), ...(folder ? { folder } : {}), ...(next === 'history' ? { tab: 'history' } : {}) });
  const search = () => { if (text.trim().length >= 2) setParams({ q: text.trim() }); };
  const tabs = [{ key: 'files', label: 'Folder aur files', icon: LayoutGrid }, { key: 'history', label: root ? 'Is folder ki history' : 'Drive ki history', icon: History }];

  return (
    <div className="mx-auto max-w-[1400px] space-y-6 pb-10" data-testid="drive-page">
      <CompanyCard home={home} />
      {error && <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="drive-error">{error}</p>}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex rounded-full bg-slate-200/70 p-1" role="tablist">
          {tabs.map(t => (
            <button key={t.key} type="button" role="tab" aria-selected={tab === t.key && !query} onClick={() => setTab(t.key)} data-testid={`drive-tab-${t.key}`}
              className={`flex items-center gap-2 rounded-full px-4 py-2 text-sm font-bold transition-colors ${tab === t.key && !query ? 'bg-slate-950 text-white' : 'text-slate-700 hover:bg-white'}`}>
              <t.icon className="h-4 w-4" />{t.label}
            </button>
          ))}
        </div>
        <div className="flex w-full items-center gap-2 sm:w-auto">
          <label className="relative min-w-0 flex-1 sm:w-80">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input value={text} onChange={e => setText(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') search(); }} placeholder="File ka naam likhkar Enter dabaiye…"
              data-testid="drive-search-input" className="h-10 w-full rounded-full border border-slate-300 bg-white pl-9 pr-4 text-sm" />
          </label>
          {query && <button type="button" onClick={() => setParams({})} aria-label="Khoj band kijiye" data-testid="drive-search-clear" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-slate-300 bg-white text-slate-600 transition-colors hover:bg-slate-50"><X className="h-4 w-4" /></button>}
        </div>
      </div>
      {!home && !error && <div className="flex items-center gap-2 py-10 text-sm text-slate-500" data-testid="drive-loading"><Loader2 className="h-4 w-4 animate-spin" />Drive khul raha hai…</div>}
      {query ? <DriveSearch query={query} onPlace={place} />
        : tab === 'history' ? <DriveActivity root={root} />
          : root ? <DriveBrowser root={root} folderId={folder} onHome={() => place()} onFolder={id => place(root, id)} onChanged={loadHome} />
            : home && <DriveHome home={home} onOpen={key => place(key)} />}
    </div>
  );
}
