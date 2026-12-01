import React, { useEffect, useMemo, useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { formatDate, formatRate } from '../../../services/api';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { blankLine, lineBody, lineReady, RateLineFields } from './RateLineFields';
import { isRate, KIND_LABEL, scApi, today } from './scKit';

const Versions = ({ line }) => {
  const now = [...line.versions].reverse().find(v => v.from_date <= today());
  return (
  <div className="rounded-xl border border-slate-200" data-testid="sc-line-versions">
    {line.versions.map(v => (
      <div key={v.from_date} className="flex flex-wrap justify-between gap-2 border-b border-slate-100 px-3 py-2 text-xs last:border-0" data-testid={`sc-line-version-${v.from_date}`}>
        <span className="font-bold text-slate-800">{formatRate(v.rate)} / {line.unit}{v === now && <span className="ml-2 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800" data-testid="sc-line-version-today">Aaj ka rate</span>}</span>
        <span className="text-slate-600">{formatDate(v.from_date)} se · {v.set_by_name || '—'}{v.reason ? ` · ${v.reason}` : ''}</span>
      </div>
    ))}
  </div>
  );
};

// mode 'add': a new Kaam / Haazri rate on a theka. mode 'rate': a new rate from a date (old entries keep the old rate).
export const LineDialog = ({ mode, theka, line, contractors, onClose, onSaved }) => {
  const [row, setRow] = useState(blankLine('work'));
  const [change, setChange] = useState({ rate: '', from_date: today(), reason: '' });
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (mode) { setRow(blankLine('work')); setChange({ rate: '', from_date: today(), reason: '' }); } }, [mode, line]);
  const services = useMemo(() => contractors.find(c => c.id === theka?.party_id)?.services || [], [contractors, theka]);
  const ready = mode === 'add' ? lineReady(row) : isRate(change.rate) && change.from_date && change.reason.trim().length >= 3;
  const save = async () => {
    setBusy(true);
    try {
      const res = mode === 'add' ? await scApi.addLine(theka.id, lineBody(row))
        : await scApi.changeLine(theka.id, line.id, { action: 'rate', rate: Number(change.rate), from_date: change.from_date, reason: change.reason.trim() });
      toast.success(res.message); onSaved();
    } catch (e) { toast.error(errText(e, 'Rate save nahi hua')); } finally { setBusy(false); }
  };
  if (!mode) return null;
  const title = mode === 'add' ? 'Rate jodo' : `Rate badlo · ${line?.item_name || ''}`;
  return (
    <ReportModal open={Boolean(mode)} onClose={onClose} title={title} subtitle={`${theka?.party_name || ''} · ${theka?.work_name || ''}`} size="lg" testId="sc-line-modal">
      <div className="space-y-4 overflow-y-auto p-5">
        {mode === 'add' ? <RateLineFields line={row} services={services} onChange={setRow} testId="sc-add-line" /> : <>
          <p className="text-xs text-slate-600">{KIND_LABEL[line.kind]}: naya rate chuni tareekh se lagega. Usse pehle ki entries purane rate par rahengi. Usi tareekh ka rate dobara likhne par woh badal jaata hai.</p>
          <Versions line={line} />
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-xs font-bold text-slate-600">Naya rate (₹ / {line.unit})<input className={fieldClass} inputMode="decimal" value={change.rate} onChange={e => setChange({ ...change, rate: e.target.value })} data-testid="sc-rate-new" /></label>
            <label className="text-xs font-bold text-slate-600">Kab se<input type="date" className={fieldClass} value={change.from_date} onChange={e => setChange({ ...change, from_date: e.target.value })} data-testid="sc-rate-from" /></label>
          </div>
          <label className="block text-xs font-bold text-slate-600">Wajah (zaroori; history me rahegi)<input className={fieldClass} maxLength={300} value={change.reason} onChange={e => setChange({ ...change, reason: e.target.value })} data-testid="sc-rate-reason" /></label>
        </>}
        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose} data-testid="sc-line-close">Band karo</Button>
          <Button type="button" onClick={save} disabled={busy || !ready} className="bg-slate-900 text-white hover:bg-slate-800" data-testid="sc-line-save">
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>
        </div>
      </div>
    </ReportModal>
  );
};
