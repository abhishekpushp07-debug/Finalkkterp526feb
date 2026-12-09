// Pocket 12: Business aur CA ka milaan. Read only, loaded on demand (it reads the whole period once).
import React, { useEffect, useState } from 'react';
import { Loader2, RotateCw, Scale } from 'lucide-react';
import { moneyText } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { problem } from './caApi';

const Money = ({ value, testId }) => <span className="tabular-nums" data-testid={testId}>{moneyText(value)}</span>;

const Totals = ({ data }) => (
  <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3" data-testid="milaan-totals">
    {[[data.business.sites_only ? 'Business (aapki sites)' : 'Business (Dashboard)', data.business, 'business'], ['Tally (saari In Audit entries)', data.tally, 'tally'],
      ['Farak (Business − Tally)', data.gap, 'gap']].map(([label, row, key]) => (
      <div key={key} className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3">
        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">{label}</p>
        <p className="mt-1 text-sm text-slate-700">Kharcha <b><Money value={row.kharcha} testId={`milaan-${key}-kharcha`} /></b></p>
        <p className="text-sm text-slate-700">Income <b><Money value={row.income} testId={`milaan-${key}-income`} /></b></p>
        <p className="text-sm text-slate-700">Munafa <b><Money value={row.profit} testId={`milaan-${key}-profit`} /></b></p>
      </div>
    ))}
  </div>
);

const Lines = ({ lines }) => (
  <div className="mt-4 overflow-x-auto rounded-2xl border border-slate-200">
    <table className="w-full min-w-[720px] text-sm" data-testid="milaan-lines">
      <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
        <tr><th className="px-3 py-2">Wajah</th><th className="px-3 py-2">Business me</th><th className="px-3 py-2">Tally me</th>
          <th className="px-3 py-2 text-right">Gin-ti</th><th className="px-3 py-2 text-right">Rakam</th><th className="px-3 py-2 text-right">Kharcha farak</th><th className="px-3 py-2 text-right">Income farak</th></tr>
      </thead>
      <tbody>
        {lines.map(l => (
          <tr key={l.key} className="border-t border-slate-100" data-testid={`milaan-line-${l.key}`}>
            <td className="px-3 py-2 font-semibold text-slate-800">{l.label}</td><td className="px-3 py-2 text-slate-600">{l.business}</td><td className="px-3 py-2 text-slate-600">{l.tally}</td>
            <td className="px-3 py-2 text-right tabular-nums">{l.count}</td><td className="px-3 py-2 text-right"><Money value={l.amount} /></td>
            <td className="px-3 py-2 text-right">{l.kharcha_effect ? <Money value={l.kharcha_effect} /> : '—'}</td>
            <td className="px-3 py-2 text-right">{l.income_effect ? <Money value={l.income_effect} /> : '—'}</td>
          </tr>
        ))}
        {!lines.length && <tr><td colSpan={7} className="px-3 py-4 text-center text-slate-500" data-testid="milaan-no-lines">Is period me in wajahon ki koi entry nahi.</td></tr>}
      </tbody>
    </table>
  </div>
);

const Rest = ({ data }) => (
  <div className="mt-3 space-y-1 text-sm text-slate-700" data-testid="milaan-rest">
    <p>In wajahon se: kharcha <b><Money value={data.explained.kharcha} testId="milaan-explained-kharcha" /></b>, income <b><Money value={data.explained.income} testId="milaan-explained-income" /></b></p>
    <p>Baaki farak: kharcha <b><Money value={data.rest.kharcha} testId="milaan-rest-kharcha" /></b>, income <b><Money value={data.rest.income} testId="milaan-rest-income" /></b>, munafa <b><Money value={data.rest.profit} testId="milaan-rest-profit" /></b></p>
    <p className="text-xs text-slate-500">{data.not_in_file.count} entry In Audit nahi (cash / wallet) · {data.not_in_file.skipped} entry file me nahi ja sakti ({moneyText(data.not_in_file.skipped_amount)})</p>
    {data.business.company_level && <p className="text-xs text-slate-500" data-testid="milaan-company-level">{data.business.company_level}</p>}
    <p className="text-xs text-slate-500" data-testid="milaan-note">{data.note}</p>
  </div>
);

export const MilaanCard = ({ source, query }) => {
  const [want, setWant] = useState(0);
  const [state, setState] = useState({ data: null, error: '', busy: false });
  useEffect(() => {
    if (!want) return undefined;
    let live = true;
    setState(s => ({ ...s, busy: true, error: '' }));
    source.milaan(query).then(data => live && setState({ data, error: '', busy: false }))
      .catch(async e => { const error = await problem(e, 'Milaan nahi bana, dobara dabaiye'); if (live) setState({ data: null, error, busy: false }); });
    return () => { live = false; };
  }, [source, query, want]);
  useEffect(() => { setState({ data: null, error: '', busy: false }); setWant(0); }, [query]);
  const { data, error, busy } = state;
  return (
    <section className="mt-6 rounded-3xl border border-slate-200 bg-white p-5" data-testid="milaan-card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="flex items-center gap-2 text-lg font-bold text-slate-900" style={SERIF}><Scale className="h-5 w-5 text-teal-700" />Business aur CA ka milaan</h3>
          <p className="text-xs text-slate-500">Sirf dekhne ke liye: koi figure nahi badalta.</p>
        </div>
        <button type="button" onClick={() => setWant(n => n + 1)} disabled={busy} className="inline-flex items-center gap-2 rounded-full bg-slate-900 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-slate-700 disabled:opacity-60" data-testid="milaan-load-btn">
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCw className="h-4 w-4" />}{data ? 'Dobara dekhein' : 'Milaan dekhein'}
        </button>
      </div>
      {error && <p className="mt-3 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-800" data-testid="milaan-error">{error}</p>}
      {data && <><Totals data={data} /><Lines lines={data.lines} /><Rest data={data} /></>}
    </section>
  );
};
