import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRightLeft, CheckCircle2, Loader2, ShieldCheck, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { apiError } from '../../services/driveApi';
import { sizeText, whenText } from '../drive/driveFormat';

const STEPS = { save: 'Save', read: 'Padha', delete: 'Delete', read_again: 'Dobara padha: "nahi hai"', stopped: 'Ruk gaya' };
// The built-in storage cannot delete: say what really happened there.
const BLANKED = { delete: 'Khaali ki gayi (yahan delete hota hi nahi)', read_again: 'Dobara padha: sirf khaali parchi mili' };
const stepText = (result, step) => (result.steps.some(s => s.how === 'blanked') && BLANKED[step.step]) || STEPS[step.step] || step.step;
const BTN = 'inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-bold transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50';
const pair = n => `${n?.files ?? 0} file · ${sizeText(n?.bytes)}`;

const Mark = ({ ok }) => (ok ? <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" /> : <XCircle className="h-4 w-4 shrink-0 text-red-600" />);

const MoveResult = ({ job }) => {
  if (job.status === 'running') {
    const pct = job.total ? Math.round(((job.done || 0) / job.total) * 100) : 0;
    return (
      <div className="rounded-xl bg-slate-50 px-4 py-3" data-testid="storage-move-progress">
        <p className="flex items-center gap-2 text-sm font-semibold text-slate-700"><Loader2 className="h-4 w-4 animate-spin" />{job.done || 0} / {job.total ?? '…'} file ho gayi</p>
        <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200"><span className="block h-full bg-teal-600 transition-[width] duration-300" style={{ width: `${pct}%` }} /></div>
      </div>
    );
  }
  if (job.status !== 'done') return <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="storage-move-error">{job.error || 'Kaam poora nahi hua.'}</p>;
  return (
    <div className={`rounded-xl border px-4 py-3 ${job.equal ? 'border-emerald-200 bg-emerald-50/60' : 'border-red-200 bg-red-50'}`} data-testid="storage-move-result">
      <p className="flex items-center gap-2 text-sm font-black text-slate-900" data-testid="storage-move-equal"><Mark ok={job.equal} />{job.equal ? 'Pehle = Baad' : 'Ginti ya size nahi mila'}</p>
      <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm text-slate-700">
        <dt className="font-semibold">Pehle (built-in me)</dt><dd className="tabular-nums" data-testid="storage-move-before">{pair(job.before)}</dd>
        <dt className="font-semibold">Baad: Supabase me</dt><dd className="tabular-nums" data-testid="storage-move-moved">{pair(job.moved)} · dobara padh kar fingerprint mila</dd>
        <dt className="font-semibold">Baad: wahin reh gayi</dt><dd className="tabular-nums" data-testid="storage-move-left">{pair(job.left)}</dd>
      </dl>
      {!!job.kept?.length && (
        <ul className="mt-2 space-y-1 text-xs text-slate-700" data-testid="storage-move-kept">
          {job.kept.slice(0, 20).map(item => <li key={item.id || item.name} data-testid="storage-move-kept-row"><span className="font-semibold">{item.name}</span> ({sizeText(item.bytes)}): {item.reason}</li>)}
        </ul>
      )}
      <p className="mt-2 text-xs text-slate-500">{whenText(job.finished_at)} · {job.by_name}</p>
    </div>
  );
};

const TestResult = ({ job }) => {
  if (job.status === 'running') return <p className="flex items-center gap-2 rounded-xl bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-700" data-testid="storage-delete-test-running"><Loader2 className="h-4 w-4 animate-spin" />Test file par jaanch chal rahi hai…</p>;
  if (job.status !== 'done') return <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="storage-delete-test-error">{job.error || 'Jaanch poori nahi hui.'}</p>;
  return (
    <div className={`rounded-xl border px-4 py-3 ${job.passed ? 'border-emerald-200 bg-emerald-50/60' : 'border-red-200 bg-red-50'}`} data-testid="storage-delete-test-result">
      <p className="flex items-center gap-2 text-sm font-black text-slate-900" data-testid="storage-delete-test-passed"><Mark ok={job.passed} />{job.passed ? 'Delete sach me hota hai' : 'Delete saabit nahi hua'}</p>
      {job.results.map(result => (
        <div key={result.storage} className="mt-3" data-testid={`storage-delete-test-${result.storage}`}>
          <p className="text-xs font-extrabold uppercase tracking-wider text-slate-500">{result.label}</p>
          {result.result === 'not_connected' && <p className="mt-1 text-sm text-amber-800">Supabase juda nahi hai, isliye asli delete ki jaanch nahi ho saki.</p>}
          <ul className="mt-1 space-y-1">
            {result.steps.map(step => (
              <li key={step.step} className="flex items-center gap-2 text-sm text-slate-800" data-testid={`storage-delete-test-${result.storage}-${step.step}`}>
                <Mark ok={step.ok} />{stepText(result, step)}{step.note ? `: ${step.note}` : ''}
              </li>
            ))}
          </ul>
          {result.result === 'blanked' && <p className="mt-1 text-xs text-slate-600">Yahan se file mitane ki ijazat platform nahi deta. File ki jagah ek khaali parchi likh di jati hai; asli file padhi nahi ja sakti.</p>}
        </div>
      ))}
      <p className="mt-2 text-xs text-slate-500">{whenText(job.finished_at)} · {job.by_name}</p>
    </div>
  );
};

export const StorageFoundation = ({ onChanged }) => {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState('');
  const wasRunning = useRef(false);
  const load = useCallback(() => api.get('/api/storage/foundation').then(res => setData(res.data)).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);
  const running = data?.move?.status === 'running' || data?.delete_test?.status === 'running';
  useEffect(() => {
    if (wasRunning.current && !running) onChanged?.();
    wasRunning.current = running;
    if (!running) return undefined;
    const timer = setInterval(load, 2000);
    return () => clearInterval(timer);
  }, [running, load, onChanged]);
  const start = (kind) => {
    setBusy(kind);
    api.post(`/api/storage/jobs/${kind}`).then(load).catch(e => toast.error(apiError(e, 'Kaam shuru nahi hua'))).finally(() => setBusy(''));
  };
  if (!data) return null;
  const { register, supabase } = data;
  const moving = busy === 'move' || data.move?.status === 'running';
  const testing = busy === 'delete_test' || data.delete_test?.status === 'running';
  return (
    <section className="rounded-2xl border border-slate-200 bg-white" data-testid="storage-foundation">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-3">
        <h2 className="text-base font-black text-slate-900 md:text-lg">Storage ki buniyaad <span className="text-sm font-semibold text-slate-500">(sirf owner)</span></h2>
        <span className={`rounded-full px-3 py-1 text-xs font-bold ${supabase.answers ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-900'}`} data-testid="storage-supabase-chip">
          {supabase.answers ? 'Supabase juda hai' : (supabase.problem || (supabase.connected ? 'Supabase jawab nahi de raha' : 'Supabase juda nahi hai'))}
        </span>
      </div>
      <div className="grid gap-6 px-5 py-5 xl:grid-cols-2">
        <div className="space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-black text-slate-900"><ArrowRightLeft className="h-4 w-4 text-teal-700" />Purani files Supabase me lana</h3>
          <p className="text-sm text-slate-700" data-testid="storage-builtin-count">
            Built-in storage me abhi: <span className="font-black tabular-nums">{register.builtin_files} file · {sizeText(register.builtin_bytes)}</span>
            {register.builtin_files > 0 && ` (chalu ${register.builtin_in_use} · hatayi gayi ${register.builtin_removed})`}
          </p>
          <button type="button" className={`${BTN} bg-teal-700 text-white hover:bg-teal-800`} disabled={moving || !supabase.answers || !register.builtin_files} onClick={() => start('move')} data-testid="storage-move-start">
            {moving ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRightLeft className="h-4 w-4" />}Supabase me lao
          </button>
          {data.move && <MoveResult job={data.move} />}
          <p className="text-xs leading-relaxed text-slate-500">Pehle copy, phir Supabase se dobara padh kar fingerprint ka milaan, tab hi file ka pata badalta hai. Jo file na mile woh jahan thi wahin rehti hai. Built-in storage wali purani copy ko yeh button nahi chhuta.</p>
        </div>
        <div className="space-y-3">
          <h3 className="flex items-center gap-2 text-sm font-black text-slate-900"><ShieldCheck className="h-4 w-4 text-teal-700" />Delete ki jaanch (test file par)</h3>
          <p className="text-sm text-slate-700">Ek chhoti test file: save → padhna → delete → dobara padhne par "nahi hai".</p>
          <button type="button" className={`${BTN} border border-slate-300 bg-white text-slate-800 hover:border-slate-500`} disabled={testing} onClick={() => start('delete_test')} data-testid="storage-delete-test-start">
            {testing ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}Delete test chalao
          </button>
          {data.delete_test && <TestResult job={data.delete_test} />}
          <p className="text-xs leading-relaxed text-slate-500">Yeh sirf test file par hota hai. Is screen se kisi entry ki photo nahi mit'ti.</p>
        </div>
      </div>
    </section>
  );
};
