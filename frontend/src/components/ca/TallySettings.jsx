// T1: Tally start date, the Tally company's Books beginning date and one switch per section. Every switch starts on
// "CA khud Tally me karta hai"; the Download button opens only when this checklist is green.
import React, { useEffect, useMemo, useState } from 'react';
import { CheckCircle2, Circle, Loader2, Save } from 'lucide-react';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';

const CARD = 'rounded-3xl border border-slate-200 bg-white p-4 sm:p-6';
const init = s => ({ start_date: s.start_date || '', books_from: s.books_from || '', sections: { ...s.sections }, voucher_types: { ...s.voucher_types }, voucher_types_ok: !!s.voucher_types_ok, voucher_types_ok_for: s.voucher_types_ok_for || [], deposit_per_party: !!s.deposit_per_party });

const Check = ({ ok, text, testId }) => (
  <li className={`flex items-center gap-2 text-sm ${ok ? 'text-emerald-800' : 'text-slate-700'}`} data-testid={testId} data-ok={ok ? 'yes' : 'no'}>
    {ok ? <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" /> : <Circle className="h-4 w-4 shrink-0 text-slate-400" />}{text}
  </li>
);

const SectionRow = ({ row, on, canEdit, onFlip }) => (
  <tr className="border-t border-slate-200" data-testid={`tally-section-${row.key}`}>
    <td className="px-3 py-2 font-semibold text-slate-900">{row.label}{row.later && <span className="block text-[11px] font-normal text-slate-500">{row.later}</span>}</td>
    <td className="px-3 py-2">
      <button type="button" role="switch" aria-checked={on} disabled={!canEdit} onClick={onFlip} data-testid={`tally-section-switch-${row.key}`}
        className={`rounded-full border px-3 py-1 text-xs font-bold transition-colors duration-150 disabled:cursor-not-allowed ${on ? 'border-teal-700 bg-teal-700 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}>
        {on ? 'File se bhejo' : 'CA khud Tally me karta hai'}
      </button>
    </td>
    <td className="px-3 py-2 text-right text-xs tabular-nums text-slate-600" data-testid={`tally-section-count-${row.key}`}>
      {row.on ? `${row.vouchers} voucher` : `${row.by_hand} entry · ${fmt(row.by_hand_amount, 'rupee')}`}
    </td>
  </tr>
);

// Pocket 6: one jama ledger per kind (EMD Deposits, Security Deposits Given) or one per department.
const DepositLedger = ({ on, canEdit, onFlip }) => (
  <div className="mt-4 flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 p-3" data-testid="tally-deposit-ledger">
    <p className="text-xs font-bold text-slate-700">Jama (EMD / Security) ka ledger</p>
    <button type="button" role="switch" aria-checked={on} disabled={!canEdit} onClick={onFlip} data-testid="tally-deposit-per-party"
      className={`rounded-full border px-3 py-1 text-xs font-bold transition-colors duration-150 disabled:cursor-not-allowed ${on ? 'border-teal-700 bg-teal-700 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}>
      {on ? 'Har department ka alag ledger' : 'Ek ledger: EMD Deposits / Security Deposits Given'}
    </button>
  </div>
);

// T2: the voucher type names of the CA's Tally (found in the uploaded list, else ticked once by hand).
const VoucherTypes = ({ used, form, setForm, listed, canEdit }) => {
  if (!used.length) return null;
  const known = new Set(listed.map(n => n.toLowerCase()));
  return (
    <div className="mt-4 rounded-xl border border-slate-200 p-3" data-testid="tally-voucher-types">
      <p className="text-xs font-bold text-slate-700">Voucher type ke naam (Tally me jaise hain)</p>
      <div className="mt-2 flex flex-wrap gap-3">{used.map(kind => (
        <label key={kind} className="text-[11px] font-semibold text-slate-600">{kind}
          <input value={form.voucher_types[kind] || ''} maxLength={60} disabled={!canEdit} onChange={e => setForm(f => ({ ...f, voucher_types: { ...f.voucher_types, [kind]: e.target.value }, voucher_types_ok: false }))}
            data-testid={`tally-vtype-${kind}`} className={`mt-1 block h-8 w-40 rounded-md border px-2 text-sm text-slate-900 ${listed.length && !known.has((form.voucher_types[kind] || '').trim().toLowerCase()) ? 'border-red-400' : 'border-slate-300'}`} />
        </label>))}</div>
      {listed.length ? <p className="mt-2 text-[11px] text-slate-500">Tally list se milaya jaata hai; laal = list me nahi mila.</p>
        : <label className="mt-2 flex items-center gap-2 text-xs font-semibold text-slate-800">
          <input type="checkbox" checked={form.voucher_types_ok && used.every(k => form.voucher_types_ok_for.includes(k))} disabled={!canEdit} onChange={e => setForm(f => ({ ...f, voucher_types_ok: e.target.checked, voucher_types_ok_for: e.target.checked ? used : [] }))} data-testid="tally-vtype-ok" className="h-4 w-4 accent-teal-700" />
          Ye voucher type naam meri Tally me bilkul aise hi hain</label>}
    </div>
  );
};

export const TallySettings = ({ data, canEdit, onSave, busy }) => {
  const saved = data.settings;
  const [form, setForm] = useState(() => init(saved));
  useEffect(() => { setForm(init(saved)); }, [saved]);
  const dirty = useMemo(() => JSON.stringify(form) !== JSON.stringify(init(saved)), [form, saved]);
  const flip = key => setForm(f => ({ ...f, sections: { ...f.sections, [key]: !f.sections[key] } }));
  const date = (key, label) => (
    <label className="block text-xs font-bold text-slate-700">{label}
      <input type="date" value={form[key]} disabled={!canEdit} onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))} data-testid={`tally-${key.replace('_', '-')}`}
        className="mt-1 block h-9 w-48 rounded-lg border border-slate-300 bg-white px-2 text-sm font-normal text-slate-900 disabled:bg-slate-50" />
    </label>
  );
  return (
    <div className={CARD} data-testid="tally-settings">
      <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Tally settings (ek baar)</h3>
      <ul className="mt-3 space-y-1.5" data-testid="tally-checklist">
        <Check ok={!!saved.start_date} text={saved.start_date ? `Tally start date: ${fmt(saved.start_date, 'date')}` : 'Tally start date likhiye'} testId="tally-check-start" />
        <Check ok={!!saved.books_from} text={saved.books_from ? `Books beginning: ${fmt(saved.books_from, 'date')}` : 'Tally company ki Books beginning date likhiye'} testId="tally-check-books" />
        <Check ok={Object.values(saved.sections).some(Boolean)} text="Kam se kam ek section 'File se bhejo' par" testId="tally-check-sections" />
      </ul>
      {data.before_start.count > 0 && <p className="mt-3 text-xs text-slate-600" data-testid="tally-before-start">{data.before_start.count} entry ({fmt(data.before_start.amount, 'rupee')}) Tally start date se pehle ki hain: ye kabhi file me nahi jaayengi.</p>}
      <div className="mt-4 flex flex-wrap gap-4">{date('start_date', 'Tally start date')}{date('books_from', 'Tally Books beginning date')}</div>
      <div className="mt-4 overflow-x-auto rounded-xl border border-slate-200">
        <table className="w-full min-w-[560px] text-sm">
          <tbody>{data.sections.map(row => <SectionRow key={row.key} row={row} on={!!form.sections[row.key]} canEdit={canEdit} onFlip={() => flip(row.key)} />)}</tbody>
        </table>
      </div>
      <DepositLedger on={form.deposit_per_party} canEdit={canEdit} onFlip={() => setForm(f => ({ ...f, deposit_per_party: !f.deposit_per_party }))} />
      <VoucherTypes used={data.types_used} form={form} setForm={setForm} listed={data.tally_list?.voucher_types || []} canEdit={canEdit} />
      {canEdit ? (dirty && (
        <button type="button" disabled={busy} onClick={() => onSave({ start_date: form.start_date || null, books_from: form.books_from || null, sections: form.sections, voucher_types: form.voucher_types, voucher_types_ok: form.voucher_types_ok, voucher_types_ok_for: form.voucher_types_ok_for, deposit_per_party: form.deposit_per_party })} data-testid="tally-settings-save"
          className="mt-4 inline-flex items-center gap-2 rounded-full bg-teal-700 px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-teal-800 disabled:opacity-50">
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}Settings save karo
        </button>))
        : <p className="mt-3 text-xs text-slate-500" data-testid="tally-settings-readonly">Ye settings Owner badalte hain.</p>}
    </div>
  );
};
