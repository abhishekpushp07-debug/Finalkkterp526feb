import React, { useMemo, useState } from 'react';
import { Folder, MapPin, Search } from 'lucide-react';
import { sizeText } from './driveFormat';

const RootCard = ({ row, site, onOpen }) => (
  <button type="button" onClick={() => onOpen(row.key)} data-testid={`drive-root-${row.key}`}
    className={`flex items-center gap-3 rounded-2xl border bg-white p-4 text-left transition-colors ${site ? 'border-slate-200 hover:border-teal-400' : 'border-amber-200 hover:border-amber-400'}`}>
    <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl ${site ? 'bg-teal-100 text-teal-700' : 'bg-amber-100 text-amber-600'}`}>
      {site ? <MapPin className="h-6 w-6" /> : <Folder className="h-6 w-6" />}
    </span>
    <span className="min-w-0 flex-1">
      <span className="block truncate text-sm font-bold text-slate-900">{row.name}</span>
      <span className="block truncate text-xs text-slate-500">{row.files} file · {sizeText(row.bytes)}{row.code ? ` · ${row.code}` : ''}</span>
    </span>
    {row.status === 'inactive' && <span className="shrink-0 rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-600">Inactive</span>}
  </button>
);

export const DriveHome = ({ home, onOpen }) => {
  const [find, setFind] = useState('');
  const sites = useMemo(() => home.sites.filter(s => `${s.name} ${s.code || ''}`.toLowerCase().includes(find.trim().toLowerCase())), [home.sites, find]);
  return (
    <div className="space-y-8" data-testid="drive-home">
      {home.sections.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base font-black text-slate-900 md:text-lg">Company ke folder</h2>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3" data-testid="drive-section-list">
            {home.sections.map(row => <RootCard key={row.key} row={row} onOpen={onOpen} />)}
          </div>
        </section>
      )}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-black text-slate-900 md:text-lg">Site ke folder <span className="text-sm font-semibold text-slate-500">({home.sites.length})</span></h2>
          {home.sites.length > 8 && (
            <label className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input value={find} onChange={e => setFind(e.target.value)} placeholder="Site dhoondhiye…" data-testid="drive-site-filter" className="h-10 w-full rounded-full border border-slate-300 bg-white pl-9 pr-4 text-sm" />
            </label>
          )}
        </div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3" data-testid="drive-site-list">
          {sites.map(row => <RootCard key={row.key} row={row} site onOpen={onOpen} />)}
        </div>
        {!sites.length && <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-600" data-testid="drive-no-sites">{home.sites.length ? 'Is naam ki koi site nahi mili.' : 'Aapko abhi koi site nahi di gayi hai, isliye site ka folder nahi dikh raha.'}</p>}
      </section>
    </div>
  );
};
