import React, { useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import { fieldClass } from '../labour/lrKit';
import { kirayaApi, meterText, routeText, tripApi } from './tripKit';

export const Field = ({ label, children }) => <label className="block space-y-1 text-xs font-bold text-slate-600"><span className="block">{label}</span>{children}</label>;

const TEXT = [['vehicle_no', 'Gaadi no', 20, 'RJ14 GA 1234'], ['from_place', 'Kahan se', 80, 'Khadaan / godown'], ['to_place', 'Kahan tak', 80, 'Site'],
  ['material', 'Kya maal', 80, 'Gitti, ret, eent']];

const Warnings = ({ list }) => list.length > 0 && (
  <div className="space-y-1 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" data-testid="trip-double-fare">
    {list.map(w => <p key={w} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{w}</p>)}
  </div>
);

// Trip: gaadi, kahan se → kahan, maal, supplier challan no (Dohra bhaada warning on blur).
const TripExtra = ({ form, set }) => {
  const [warnings, setWarnings] = useState([]);
  const check = () => {
    const no = form.supplier_challan_no.trim();
    if (!no) { setWarnings([]); return; }
    tripApi.challanCheck(no).then(d => setWarnings(d.warnings || [])).catch(() => setWarnings([]));
  };
  return (<>
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
      {TEXT.map(([k, label, max, hint]) => <Field key={k} label={label}><input className={fieldClass} maxLength={max} placeholder={hint} value={form[k]} onChange={e => set({ [k]: e.target.value })} data-testid={`trip-${k.replace('_', '-')}`} /></Field>)}
    </div>
    <Field label="Supplier challan no (agar supplier ka maal hai)"><input className={`${fieldClass} sm:max-w-xs`} maxLength={40} value={form.supplier_challan_no}
      onChange={e => set({ supplier_challan_no: e.target.value })} onBlur={check} data-testid="trip-challan-no" /></Field>
    <Warnings list={warnings} />
  </>);
};

// Kiraya: machine / gaadi no and the meter (shuru-band); "Matra me bharo" puts the meter's hours on the first line.
const KirayaExtra = ({ form, set, locked }) => {
  const used = form.meter_start !== '' && form.meter_end !== '' ? Math.round(((+form.meter_end || 0) - (+form.meter_start || 0)) * 10000) / 10000 : null;
  const apply = () => set({ lines: form.lines.map((l, i) => (i === 0 ? { ...l, quantity: used } : l)) });
  return (
    <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-4">
      <Field label="Machine / gaadi no"><input className={fieldClass} maxLength={30} placeholder="JCB 3DX 07" value={form.thing_no} onChange={e => set({ thing_no: e.target.value })} data-testid="kr-thing-no" /></Field>
      <Field label="Meter shuru (optional)"><input type="number" min="0" step="any" className={fieldClass} value={form.meter_start} onChange={e => set({ meter_start: e.target.value })} data-testid="kr-meter-start" /></Field>
      <Field label="Meter band"><input type="number" min="0" step="any" className={fieldClass} value={form.meter_end} onChange={e => set({ meter_end: e.target.value })} data-testid="kr-meter-end" /></Field>
      {used !== null && <div className="flex items-center gap-2 pb-1 text-sm" data-testid="kr-meter-used">
        <span className={used < 0 ? 'font-bold text-rose-700' : 'text-slate-700'}>Meter chala: <b>{used}</b></span>
        {used > 0 && form.lines.length > 0 && !locked && <button type="button" onClick={apply} className="rounded-full border border-sky-300 px-2 py-0.5 text-xs font-bold text-sky-800 transition-colors hover:bg-sky-50" data-testid="kr-meter-apply">Matra me bharo</button>}
      </div>}
    </div>
  );
};

const meterNumber = v => (v === '' || v == null ? null : +v);

export const TRIP_BOOK = {
  key: 'trip_register', api: tripApi, p: 'trip', bp: 'tb', name: 'Trip Register', eyebrow: 'Transporter · Gaadi bhaada', who: 'Transporter',
  one: 'trip', ones: 'trips', newLabel: 'Nayi trip', billLabel: 'Trip se bill', create: 'operations.trip_register.create', invoiceKey: 'transporter_bill_no',
  lineLabel: 'Bhaada', addLine: 'Bhaada line', model: 'Trip', noLabel: 'TR No',
  subtitle: "Har trip: tareekh, site, gaadi, kahan se → kahan, maal, transporter ki rate list se bhaada aur katauti (diesel ya maal humne diya). Trip Checking me jaati hai; transporter ka baaki 'Trip se bill' se banta hai, kharcha payment par.",
  Extra: TripExtra, blank: { vehicle_no: '', from_place: '', to_place: '', material: '', supplier_challan_no: '' }, toBody: f => f,
  columns: [['Gaadi', t => <span className="font-mono text-xs">{t.vehicle_no}</span>],
    ['Kahan se → kahan', t => <>{routeText(t)}{t.material && <p className="text-[11px] text-slate-500">Maal: {t.material}</p>}</>]],
  pick: t => `${t.vehicle_no} · ${routeText(t)}`,
};

export const KIRAYA_BOOK = {
  key: 'kiraya_register', api: kirayaApi, p: 'kr', bp: 'kb', name: 'Kiraya Register', eyebrow: 'Kiraya · Machine, gaadi, shuttering', who: 'Kiraya party',
  one: 'entry', ones: 'entries', newLabel: 'Nayi entry', billLabel: 'Register se bill', create: 'operations.kiraya_register.create', invoiceKey: 'party_bill_no',
  lineLabel: 'Istemal', addLine: 'Istemal line', model: 'Kiraya', noLabel: 'KR No',
  subtitle: "Istemal ke hisaab se kiraya: tareekh, site, kya cheez (party ki rate list se), ghanta / din / mahina, meter shuru-band, matra × rate aur katauti. Entry Checking me jaati hai; party ka baaki 'Register se bill' se banta hai, kharcha payment par.",
  Extra: KirayaExtra, blank: { thing_no: '', meter_start: '', meter_end: '' },
  toBody: f => ({ ...f, meter_start: meterNumber(f.meter_start), meter_end: meterNumber(f.meter_end) }),
  columns: [['Machine / gaadi', e => <span className="font-mono text-xs">{e.thing_no || '—'}</span>], ['Meter', e => meterText(e)]],
  pick: e => [e.thing_no, e.meter_start != null ? `meter ${meterText(e)}` : ''].filter(Boolean).join(' · ') || '—',
  registerTab: 'Istemal (register)',
  agreement: { p: 'ka', name: 'Kiraya agreement', tab: 'Agreement (har mahine)', who: 'Kiraya party', item: 'Kya cheez', itemShort: 'Kya cheez',
    itemHint: 'Office kiraya, godam, JCB mahine par', rule: "Tay mahine ka kiraya: har mahine shuru wali tareekh ko poore mahine ka 'dena hai' apne aap banta hai (Checking me jata hai). Kharcha payment par." },
};
