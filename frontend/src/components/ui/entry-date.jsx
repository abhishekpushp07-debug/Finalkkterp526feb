// Owner 2026-12-16 ("72 ghante"): an entry's day box. Only today and the 3 days before open (the Owner / Super Admin: any day), with one-tap
// Aaj · Kal · Parson · 3 din pehle and a quiet line under a back-dated day. The server checks the same rule at save (backend/entry_window.py).
// Used through <Input type="date" entry ... />: same value / onChange as a plain date box, so a form changes by one word.
import React, { useRef, useState } from 'react';
import { todayIST } from '../../utils/istDate';
import { useEntryWindow } from './entry-window';

const CHIPS = [['Aaj', 0], ['Kal', 1], ['Parson', 2], ['3 din pehle', 3]];
const DAY_MS = 86400000;

export const shiftDay = (day, n) => new Date(Date.parse(`${day}T00:00:00Z`) - n * DAY_MS).toISOString().slice(0, 10);
const daysBack = (today, day) => Math.round((Date.parse(`${today}T00:00:00Z`) - Date.parse(`${day}T00:00:00Z`)) / DAY_MS);

function Chips({ today, value, pick, testId, kept }) {
  return (
    <span className="mt-1.5 flex flex-wrap gap-1.5">
      {[...CHIPS.map(([label, n]) => [label, n, shiftDay(today, n)]), ...(kept ? [[`Apni tareekh · ${kept}`, 'own', kept]] : [])].map(([label, n, day]) => {
        const on = (value || '').slice(0, 10) === day;
        return (
          <button key={n} type="button" onClick={() => pick(day)} data-testid={`${testId}-chip-${n}`} aria-pressed={on}
            className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold transition-[background-color,color,box-shadow] duration-150 ${on
              ? 'border-primary bg-primary text-primary-foreground shadow-sm' : 'border-slate-200 bg-white text-slate-600 hover:border-primary/60 hover:text-slate-900'}`}>
            {label}
          </button>);
      })}
    </span>);
}

function Note({ value, today, earliest, kept, testId }) {
  const day = (value || '').slice(0, 10);
  if (!day || day >= today) return null;
  if (earliest && day < earliest && day !== kept) {
    return <span className="mt-1.5 block rounded-md bg-sky-50 px-2 py-1 text-[11px] text-sky-800" data-testid={`${testId}-outside`}>
      Sirf aaj aur pichhle 3 din ki entry ho sakti hai. Isse purani entry Owner kar sakte hain.</span>;
  }
  return <span className="mt-1 block text-[11px] text-slate-500" data-testid={`${testId}-back`}>Yeh entry {daysBack(today, day)} din purani tareekh par jayegi</span>;
}

// an edit of an older entry keeps its own day (the server lets an unchanged day stay)
function useKeptDay(value, earliest) {
  const saved = useRef('');
  if (!saved.current && value) saved.current = value.slice(0, 10);
  const kept = earliest && saved.current && saved.current < earliest ? saved.current : null;
  return [kept, Boolean(kept) && (value || '').slice(0, 10) === kept];   // held: that own day is still in the box (shown as it is, changed by a chip)
}

export function EntryDate({ value, onChange, disabled, readOnly, inputRef, min, ...props }) {
  const win = useEntryWindow();
  const today = win?.today || todayIST();
  const earliest = win ? win.earliest : shiftDay(today, 3);
  const testId = props['data-testid'] || 'entry-date';
  const [kept, held] = useKeptDay(value, earliest);
  const [tried, setTried] = useState('');
  const floor = [earliest, min].filter(Boolean).sort().pop();   // R-BUG-603: the picker offers only the window (never the days in between)
  // R-BUG-540: an edit of an older entry keeps its own day or takes one inside the window, never a day in between
  const change = e => { const day = (e.target.value || '').slice(0, 10); const ok = !kept || !day || day >= earliest || day === kept; setTried(ok ? '' : day); if (ok) onChange?.(e); };
  const open = !disabled && !readOnly;
  return (
    <span className="block">
      <input {...props} type="date" ref={inputRef} min={floor} value={value} onChange={change} disabled={disabled} readOnly={readOnly || held} />
      {open && <Chips today={today} value={value} pick={day => change({ target: { value: day } })} testId={testId} kept={kept} />}
      {open && <Note value={tried || value} today={today} earliest={earliest} kept={kept} testId={testId} />}
    </span>);
}
