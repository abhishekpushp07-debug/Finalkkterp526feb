import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { CalendarClock, Loader2, Lock, Pencil, Plus } from 'lucide-react';
import { toast } from 'sonner';
import { formatCurrency, formatDate } from '../../services/api';
import { Button } from '../ui/button';
import { ReportModal } from '../ReportModal.jsx';
import { errText, fieldClass } from '../labour/lrKit';
import { Field } from './usageBooks';

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const monthText = m => (m ? `${MONTHS[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}` : '—');
const today = () => new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10);
const CHECK = { checked: ['Checked', 'bg-emerald-50 text-emerald-800'], rejected: ['Rejected', 'bg-rose-50 text-rose-700'], second_opinion: ['Second opinion', 'bg-amber-50 text-amber-800'] };
export const CheckChip = ({ status, testId }) => {
  const [label, cls] = CHECK[status] || ['Checking me', 'bg-slate-100 text-slate-700'];
  return <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-bold ${cls}`} data-testid={testId}>{label}</span>;
};

const NewAgreement = ({ cfg, api, open, parties, sites, onClose, onDone }) => {
  const blank = { party_id: '', site_id: '', item: '', amount: '', gst_percent: '0', start_date: today(), end_date: '', remarks: '' };
  const [f, setF] = useState(blank);
  const [saving, setSaving] = useState(false);
  useEffect(() => { if (open) setF(blank); }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
  const set = v => setF(x => ({ ...x, ...v }));
  const save = async () => {
    setSaving(true);
    try {
      const res = await api.create({ ...f, amount: +f.amount, gst_percent: +f.gst_percent || 0, end_date: f.end_date || null });
      toast.success(res.message); onDone(res.agreement);
    } catch (e) { toast.error(errText(e, 'Agreement nahi bana')); } finally { setSaving(false); }
  };
  const input = (k, props) => <input className={fieldClass} value={f[k]} onChange={e => set({ [k]: e.target.value })} data-testid={`${cfg.p}-new-${k.replace('_', '-')}`} {...props} />;
  return (
    <ReportModal open={open} onClose={onClose} size="lg" testId={`${cfg.p}-new-modal`} subtitle={cfg.name} title="Naya agreement">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Field label={cfg.who}><select className={fieldClass} value={f.party_id} onChange={e => set({ party_id: e.target.value })} data-testid={`${cfg.p}-new-party`}>
          <option value="">Chuniye</option>{parties.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select></Field>
        <Field label="Site"><select className={fieldClass} value={f.site_id} onChange={e => set({ site_id: e.target.value })} data-testid={`${cfg.p}-new-site`}>
          <option value="">Chuniye</option>{sites.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select></Field>
        <div className="sm:col-span-2"><Field label={cfg.item}>{input('item', { maxLength: 120, placeholder: cfg.itemHint })}</Field></div>
        <Field label="Mahine ki rakam (₹)">{input('amount', { type: 'number', min: '0', step: 'any' })}</Field>
        <Field label="GST %">{input('gst_percent', { type: 'number', min: '0', max: '28', step: 'any' })}</Field>
        <Field label="Shuru ki tareekh">{input('start_date', { type: 'date' })}</Field>
        <Field label="Band ki tareekh (optional)">{input('end_date', { type: 'date' })}</Field>
        <div className="sm:col-span-2"><Field label="Remarks">{input('remarks', { maxLength: 500 })}</Field></div>
      </div>
      <p className="rounded-xl bg-sky-50 p-3 text-sm text-sky-900" data-testid={`${cfg.p}-new-rule`}>
        Har mahine {f.start_date ? `${+f.start_date.slice(8, 10)} tareekh` : 'shuru wali tareekh'} ko poore mahine ka 'dena hai' apne aap banega aur Checking me jayega. Kharcha payment par.</p>
      <div className="flex justify-end gap-2 border-t border-slate-100 pt-3">
        <Button type="button" variant="outline" onClick={onClose} data-testid={`${cfg.p}-new-close`}>Band karo</Button>
        <Button type="button" onClick={save} disabled={saving || !f.party_id || !f.site_id || !f.item.trim() || !(+f.amount > 0) || !f.start_date}
          data-access-permission="finance.bill.create" className="bg-sky-700 text-white hover:bg-sky-800" data-testid={`${cfg.p}-new-save`}>
          {saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Agreement banao</Button>
      </div>
    </ReportModal>
  );
};

const MonthRow = ({ cfg, api, agreementId, row, canEdit, onDone }) => {
  const [edit, setEdit] = useState(null);
  const save = async () => {
    try {
      const res = await api.editMonth(agreementId, row.agreement_month, { amount: +edit.amount, reason: edit.reason });
      toast.success(res.message); setEdit(null); onDone();
    } catch (e) { toast.error(errText(e, 'Mahina nahi badla')); }
  };
  const id = row.agreement_month;
  return (<>
    <tr className="border-b border-slate-100 last:border-0" data-testid={`${cfg.p}-month-${id}`}>
      <td className="px-3 py-2 font-semibold text-slate-900">{monthText(id)}</td>
      <td className="px-3 py-2 tabular-nums text-slate-700">{formatDate(row.bill_date)}</td>
      <td className="px-3 py-2 font-mono text-xs text-slate-700">{row.bill_no}</td>
      <td className={`px-3 py-2 text-right font-black tabular-nums ${row.checked_status === 'rejected' ? 'text-slate-400 line-through' : 'text-slate-900'}`} data-testid={`${cfg.p}-month-amount-${id}`}>{formatCurrency(row.grand_total)}</td>
      <td className="px-3 py-2"><CheckChip status={row.checked_status} testId={`${cfg.p}-month-state-${id}`} />{row.edits?.length > 0 && <span className="ml-1 text-[11px] text-slate-500">· {row.edits.length} badlaav</span>}</td>
      <td className="px-3 py-2 text-right">{canEdit && !edit && <button type="button" onClick={() => setEdit({ amount: String(row.subtotal), reason: '' })}
        className="inline-flex items-center gap-1 rounded-full border border-slate-300 px-2 py-0.5 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50" data-testid={`${cfg.p}-month-edit-${id}`}><Pencil className="h-3 w-3" />Edit</button>}</td>
    </tr>
    {edit && <tr className="bg-sky-50/60" data-testid={`${cfg.p}-month-edit-box-${id}`}><td colSpan={6} className="px-3 py-2">
      <div className="flex flex-wrap items-end gap-2">
        <Field label="Is mahine ki rakam (GST se pehle)"><input type="number" min="0" step="any" className={`${fieldClass} w-36`} value={edit.amount} onChange={e => setEdit({ ...edit, amount: e.target.value })} data-testid={`${cfg.p}-month-edit-amount-${id}`} /></Field>
        <div className="min-w-[220px] flex-1"><Field label="Wajah"><input className={fieldClass} maxLength={300} value={edit.reason} onChange={e => setEdit({ ...edit, reason: e.target.value })} data-testid={`${cfg.p}-month-edit-reason-${id}`} /></Field></div>
        <Button type="button" variant="outline" onClick={() => setEdit(null)} data-testid={`${cfg.p}-month-edit-cancel-${id}`}>Chhodo</Button>
        <Button type="button" onClick={save} disabled={edit.reason.trim().length < 3 || !(+edit.amount > 0)} data-access-permission="finance.bill.create" className="bg-sky-700 text-white hover:bg-sky-800" data-testid={`${cfg.p}-month-edit-save-${id}`}>Save · Checking me</Button>
      </div></td></tr>}
  </>);
};

const ChangeBox = ({ cfg, kind, gstNow, onRun }) => {
  const [f, setF] = useState({ from_month: '', amount: '', gst_percent: String(gstNow ?? 0), end_date: today(), reason: '' });
  const rate = kind === 'rate';
  const ok = f.reason.trim().length >= 3 && (rate ? /^\d{4}-\d{2}$/.test(f.from_month) && +f.amount > 0 : Boolean(f.end_date));
  const field = (k, label, props) => <Field label={label}><input className={fieldClass} value={f[k]} onChange={e => setF({ ...f, [k]: e.target.value })} data-testid={`${cfg.p}-${kind}-${k.replace('_', '-')}`} {...props} /></Field>;
  return (
    <div className="flex flex-wrap items-end gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3" data-testid={`${cfg.p}-${kind}-box`}>
      {rate ? <>{field('from_month', 'Kis mahine se', { type: 'month' })}{field('amount', 'Nayi rakam (₹)', { type: 'number', min: '0', step: 'any' })}{field('gst_percent', 'GST %', { type: 'number', min: '0', max: '28', step: 'any' })}</>
        : field('end_date', 'Band ki tareekh', { type: 'date' })}
      <div className="min-w-[200px] flex-1">{field('reason', 'Wajah', { maxLength: 300 })}</div>
      <Button type="button" onClick={() => onRun(rate ? { from_month: f.from_month, amount: +f.amount, gst_percent: +f.gst_percent || 0, reason: f.reason } : { end_date: f.end_date, reason: f.reason })}
        disabled={!ok} data-access-permission="finance.bill.create" className={rate ? 'bg-sky-700 text-white hover:bg-sky-800' : 'bg-rose-700 text-white hover:bg-rose-800'} data-testid={`${cfg.p}-${kind}-save`}>
        {rate ? 'Nayi rakam lagao' : 'Agreement band karo'}</Button>
    </div>
  );
};

const Facts = ({ a }) => (
  <div className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-4" data-testid="agreement-facts">
    {[['Party', a.party_name], ['Site', a.site_name], ['Abhi ki rakam', formatCurrency(a.amount_now)], ['Shuru → band', `${formatDate(a.start_date)} → ${a.end_date ? formatDate(a.end_date) : 'chalu'}`]].map(([k, v]) => (
      <div key={k} className="rounded-xl bg-slate-50 p-2"><p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{k}</p><p className="font-semibold text-slate-900">{v}</p></div>))}
  </div>
);

const Rates = ({ cfg, rates }) => (
  <div className="space-y-1" data-testid={`${cfg.p}-rates`}>
    <p className="text-sm font-bold text-slate-800">Rakam ka itihaas</p>
    {rates.map((r, i) => {
      const replaced = rates.slice(i + 1).some(x => x.from_month === r.from_month);
      return <p key={`${r.from_month}-${r.at}`} className={`text-sm ${replaced ? 'text-slate-400 line-through' : 'text-slate-700'}`} data-testid={`${cfg.p}-rate-${r.from_month}-${i}`}>
        {monthText(r.from_month)} se <b>{formatCurrency(r.amount)}</b>{r.gst_percent > 0 && ` + GST ${r.gst_percent}%`} · <span className="text-slate-500">{r.by_name} · {r.reason}</span></p>;
    })}
  </div>
);

const Detail = ({ cfg, api, id, rights, onClose, onChanged }) => {
  const [a, setA] = useState(null);
  const [box, setBox] = useState('');
  const load = useCallback(() => api.get(id).then(d => setA(d.agreement)).catch(e => toast.error(errText(e, 'Agreement nahi mila'))), [api, id]);
  useEffect(() => { setA(null); setBox(''); if (id) load(); }, [id, load]);
  const can = rights.bill && rights.edit;
  const run = async body => {
    try {
      const res = box === 'rate' ? await api.rate(id, body) : await api.close(id, body);
      toast.success(res.message); setA(res.agreement); setBox(''); onChanged();
    } catch (e) { toast.error(errText(e, 'Badlaav nahi hua')); }
  };
  const changed = () => { load(); onChanged(); };
  return (
    <ReportModal open={Boolean(id)} onClose={onClose} size="xl" testId={`${cfg.p}-detail-modal`} subtitle={cfg.name}
      title={a ? `${a.agreement_no} · ${a.item}${a.status === 'closed' ? ' · band' : ''}` : 'Agreement'}>
      {!a ? <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (<div className="space-y-4">
        <Facts a={a} />
        <div className="overflow-x-auto rounded-xl border border-slate-200">
          <table className="w-full min-w-[640px] text-sm" data-testid={`${cfg.p}-months`}>
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{['Mahina', 'Tareekh', 'Bill', 'Dena hai', 'Haal', ''].map((h, i) => <th key={h || i} className={`px-3 py-2 ${i === 3 ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
            <tbody>
              {a.months.map(r => <MonthRow key={r.id} cfg={cfg} api={api} agreementId={a.id} row={r} canEdit={can} onDone={changed} />)}
              {!a.months.length && <tr><td colSpan={6} className="px-3 py-8 text-center text-slate-500" data-testid={`${cfg.p}-months-empty`}>Abhi koi mahina nahi bana (pehla mahina {formatDate(a.start_date)} ko).</td></tr>}
            </tbody>
          </table>
        </div>
        <p className="text-sm text-slate-600" data-testid={`${cfg.p}-months-total`}>Bane hue mahino ka dena hai (Rejected chhodkar): <b className="tabular-nums text-slate-900">{formatCurrency(a.months_total)}</b> · kharcha payment par</p>
        <Rates cfg={cfg} rates={a.rates} />
        {a.status === 'closed' && <p className="flex items-center gap-2 rounded-xl bg-slate-100 p-3 text-sm text-slate-700" data-testid={`${cfg.p}-closed-note`}><Lock className="h-4 w-4" />Band: {formatDate(a.end_date)} · {a.closed_by_name} · {a.close_reason}</p>}
        {a.status === 'active' && can && <div className="flex flex-wrap gap-2">
          {[['rate', 'Aage ki rakam badlo'], ['close', 'Band karo']].map(([k, label]) => <Button key={k} type="button" variant="outline" onClick={() => setBox(box === k ? '' : k)}
            className={k === 'close' ? 'text-rose-700' : ''} data-testid={`${cfg.p}-${k}-btn`}>{label}</Button>)}
        </div>}
        {box && <ChangeBox key={box} cfg={cfg} kind={box} gstNow={a.rates[a.rates.length - 1]?.gst_percent} onRun={run} />}
      </div>)}
    </ReportModal>
  );
};

const List = ({ cfg, rows, onOpen }) => (
  <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
    <table className="w-full min-w-[900px] text-sm" data-testid={`${cfg.p}-table`}>
      <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
        <tr>{['No', cfg.who, 'Site', cfg.itemShort, 'Mahine ki rakam', 'Shuru → band', 'Mahine bane', 'Haal'].map((h, i) => <th key={h} className={`px-4 py-3 ${i === 4 ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
      <tbody>
        {rows.map(a => (
          <tr key={a.id} onClick={() => onOpen(a.id)} className="cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-sky-50/60" data-testid={`${cfg.p}-row-${a.id}`}>
            <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{a.agreement_no}</td>
            <td className="px-4 py-3 font-semibold text-slate-900">{a.party_name}</td>
            <td className="px-4 py-3 text-slate-700">{a.site_name}</td>
            <td className="px-4 py-3 text-slate-700">{a.item}</td>
            <td className="whitespace-nowrap px-4 py-3 text-right font-black tabular-nums">{formatCurrency(a.amount_now)}</td>
            <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(a.start_date)} → {a.end_date ? formatDate(a.end_date) : 'chalu'}</td>
            <td className="px-4 py-3 text-slate-700">{a.months_made}{a.last_month && <span className="text-slate-500"> · aakhri {monthText(a.last_month)}</span>}</td>
            <td className="px-4 py-3"><span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${a.status === 'active' ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-100 text-slate-600'}`}>{a.status === 'active' ? 'Chalu' : 'Band'}</span></td>
          </tr>))}
        {!rows.length && <tr><td colSpan={8} className="px-4 py-12 text-center text-slate-500" data-testid={`${cfg.p}-empty`}>Koi agreement nahi.</td></tr>}
      </tbody>
    </table>
  </div>
);

// Monthly agreements (Kiraya, later Fees): list, 'Naya agreement', and one agreement's months with Edit, new amount and close.
export const AgreementsPanel = ({ book, parties, sites, rights }) => {
  const cfg = book.agreement;
  const api = book.api.agreements;
  const [status, setStatus] = useState('active');
  const [rows, setRows] = useState(null);
  const [adding, setAdding] = useState(false);
  const [params, setParams] = useSearchParams();
  const [openId, setOpenId] = useState(params.get('agreement'));
  const closeDetail = () => { setOpenId(null); if (params.get('agreement')) setParams({ view: 'agreements' }, { replace: true }); };
  const load = useCallback(() => api.list(status ? { status } : {}).then(d => setRows(d.agreements)).catch(e => toast.error(errText(e, 'Agreements load nahi hue'))), [api, status]);
  useEffect(() => { load(); }, [load]);
  return (
    <div className="space-y-4" data-testid={`${cfg.p}-panel`}>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <p className="flex items-center gap-2 text-sm text-slate-700"><CalendarClock className="h-4 w-4 text-sky-700" />{cfg.rule}</p>
        <div className="flex gap-2">
          <select className={`${fieldClass} w-32`} value={status} onChange={e => setStatus(e.target.value)} data-testid={`${cfg.p}-filter-status`}>
            {[['active', 'Chalu'], ['closed', 'Band'], ['', 'Sab']].map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
          {rights.bill && rights.create && <Button onClick={() => setAdding(true)} data-access-permission="finance.bill.create" className="rounded-full bg-sky-700 text-white hover:bg-sky-800" data-testid={`${cfg.p}-new-btn`}><Plus className="mr-2 h-4 w-4" />Naya agreement</Button>}
        </div>
      </div>
      {rows === null ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : <List cfg={cfg} rows={rows} onOpen={setOpenId} />}
      <NewAgreement cfg={cfg} api={api} open={adding} parties={parties} sites={sites} onClose={() => setAdding(false)} onDone={a => { setAdding(false); load(); setOpenId(a.id); }} />
      <Detail cfg={cfg} api={api} id={openId} rights={rights} onClose={closeDetail} onChanged={load} />
    </div>
  );
};
