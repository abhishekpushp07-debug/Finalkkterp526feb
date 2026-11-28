import React from 'react';
import { Archive, CheckCircle2, XCircle } from 'lucide-react';
import { sizeText, whenText } from '../drive/driveFormat';

const pair = n => `${n?.files ?? 0} file · ${sizeText(n?.bytes)}`;

const LastRun = ({ run }) => {
  if (!run) return <p className="text-sm text-slate-600" data-testid="shelf-last-run">Abhi tak koi raat ka archive nahi chala.</p>;
  const stuck = (run.kept_count || 0) + (run.not_tried || 0);
  const ok = run.test_passed && !stuck;
  return (
    <div className={`rounded-xl border px-4 py-3 ${ok ? 'border-slate-200 bg-slate-50' : 'border-red-200 bg-red-50'}`} data-testid="shelf-last-run" data-ok={ok ? 'yes' : 'no'}>
      <p className="flex items-center gap-2 text-sm font-bold text-slate-900">
        {ok ? <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" /> : <XCircle className="h-4 w-4 shrink-0 text-red-600" />}
        <span data-testid="shelf-last-run-text">{!run.test_passed ? 'Raat ki jaanch pass nahi hui, isliye koi photo nahi hili.'
          : run.moved.files ? `${pair(run.moved)} archive me gayi.` : 'Koi photo 120 din se purani nahi thi.'}
          {run.more ? ' Baaki agli raat.' : ''}</span>
      </p>
      {stuck > 0 && <p className="mt-1 text-sm font-semibold text-red-800" data-testid="shelf-last-run-stuck">{stuck} photo archive me nahi ja saki. Koi photo hili nahi; wajah neeche likhi hai.</p>}
      {!!run.kept?.length && <ul className="mt-1 space-y-0.5 text-xs text-slate-700" data-testid="shelf-last-run-kept">
        {run.kept.slice(0, 10).map((item, i) => <li key={`${item.name}-${i}`} className="[overflow-wrap:anywhere]"><span className="font-semibold">{item.name}</span> ({sizeText(item.bytes)}): {item.reason}</li>)}
      </ul>}
      {run.twice > 0 && <p className="mt-1 text-xs text-slate-600" data-testid="shelf-last-run-twice">{run.twice} photo archive me pahunch gayi, par purani copy abhi working me bhi hai. Agli raat hategi.</p>}
      <p className="mt-1 text-xs text-slate-500">{whenText(run.at)}</p>
    </div>
  );
};

// Working shelf + Archive shelf = everything in storage.
export const ShelfStrip = ({ shelves, stored }) => {
  const { working, archive } = shelves;
  const whole = Math.max(1, working.bytes + archive.bytes);
  const rows = shelves.by_site.filter(site => site.working_files + site.archive_files > 0);
  return (
    <section className="rounded-2xl border border-slate-200 bg-white" data-testid="shelf-strip">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-3">
        <h2 className="flex items-center gap-2 text-base font-black text-slate-900 md:text-lg"><Archive className="h-4 w-4 text-indigo-700" />Working aur Archive shelf</h2>
        <span className={`rounded-full px-3 py-1 text-xs font-bold ${shelves.on ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-900'}`} data-testid="shelf-state" data-on={shelves.on ? 'yes' : 'no'}>
          {shelves.on ? `Archive chalu: ${shelves.days} din se purani photos` : 'Archive band: Supabase juda nahi hai'}
        </span>
      </div>
      <div className="space-y-4 px-5 py-5">
        <div className="flex h-3 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
          <span className="h-full bg-teal-600" style={{ width: `${(working.bytes / whole) * 100}%` }} />
          <span className="h-full bg-indigo-500" style={{ width: `${(archive.bytes / whole) * 100}%` }} />
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-teal-200 bg-teal-50/50 px-4 py-3" data-testid="shelf-working">
            <p className="text-xs font-extrabold uppercase tracking-wider text-teal-800">Working</p>
            <p className="mt-1 text-2xl font-black tabular-nums text-slate-900" data-testid="shelf-working-size">{sizeText(working.bytes)}</p>
            <p className="text-xs text-slate-600" data-testid="shelf-working-files">{working.files} file · nayi photos, Drive, aur har photo ki chhoti preview</p>
          </div>
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 px-4 py-3" data-testid="shelf-archive">
            <p className="text-xs font-extrabold uppercase tracking-wider text-indigo-800">Archive</p>
            <p className="mt-1 text-2xl font-black tabular-nums text-slate-900" data-testid="shelf-archive-size">{sizeText(archive.bytes)}</p>
            <p className="text-xs text-slate-600" data-testid="shelf-archive-files">{archive.files} file · {shelves.days} din se purani asli photos; tap karne par khulti hain</p>
          </div>
        </div>
        <p className="text-xs font-semibold text-slate-600" data-testid="shelf-sum" data-equal={working.bytes + archive.bytes === stored ? 'yes' : 'no'}>
          Working {sizeText(working.bytes)} + Archive {sizeText(archive.bytes)} = Storage me kul {sizeText(stored)}
        </p>
        <LastRun run={shelves.last_run} />
        {shelves.parked > 0 && <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900" data-testid="shelf-parked">
          <p className="font-semibold" data-testid="shelf-parked-text">{shelves.parked} purani photo archive me nahi ja sakti: storage me uski file nahi mili, ya file ka size register se alag hai. Archive ne unhe chhua nahi aur dobara nahi chhuega.</p>
          <ul className="mt-1 space-y-0.5" data-testid="shelf-parked-files">
            {(shelves.parked_files || []).map((file, i) => <li key={`${file.name}-${i}`} className="[overflow-wrap:anywhere]"><span className="font-semibold">{file.name}</span>: {file.reason}</li>)}
          </ul>
        </div>}
        {rows.length > 0 && <div className="overflow-x-auto rounded-xl border border-slate-200">
          <table className="w-full min-w-[420px] text-sm" data-testid="shelf-by-site">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr><th className="px-4 py-2">Site</th><th className="px-4 py-2 text-right">Working</th><th className="px-4 py-2 text-right">Archive</th></tr>
            </thead>
            <tbody>{rows.map(site => (
              <tr key={site.key || 'none'} className="border-t border-slate-100" data-testid={`shelf-site-${site.key || 'none'}`}>
                <td className="px-4 py-2 font-semibold text-slate-900 [overflow-wrap:anywhere]">{site.name}</td>
                <td className="whitespace-nowrap px-4 py-2 text-right tabular-nums text-slate-700" data-testid={`shelf-site-working-${site.key || 'none'}`}>{sizeText(site.working_bytes)} <span className="text-xs text-slate-400">· {site.working_files}</span></td>
                <td className="whitespace-nowrap px-4 py-2 text-right tabular-nums text-slate-700" data-testid={`shelf-site-archive-${site.key || 'none'}`}>{sizeText(site.archive_bytes)} <span className="text-xs text-slate-400">· {site.archive_files}</span></td>
              </tr>))}</tbody>
          </table>
        </div>}
        <p className="text-xs leading-relaxed text-slate-500">Photo tab archive me jati hai jab entry ki tareekh aur upload, dono {shelves.days} din se purane hon. Pehle archive me copy, storage se size aur fingerprint ka milaan, tab hi file ka pata badalta hai, aur sabse aakhir me purani copy hat'ti hai. Koi kadam fail ho to photo jahan thi wahin rehti hai.</p>
      </div>
    </section>
  );
};
