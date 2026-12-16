// Owner 2026-12-16 ("72 ghante"): an entry's day box. Only today and the 3 days before open (the Owner / Super Admin: any day), with one-tap
// Aaj · Kal · Parson · 3 din pehle and a quiet line under a back-dated day. The server checks the same rule at save (backend/entry_window.py).
// Used through <Input type="date" entry ... />: same value / onChange as a plain date box, so a form changes by one word.
import React, { useEffect, useRef, useState } from 'react';
import axios from '../../services/managedAxios';
import { todayIST } from '../../utils/istDate';

const CHIPS = [['Aaj', 0], ['Kal', 1], ['Parson', 2], ['3 din pehle', 3]];
const DAY_MS = 86400000;
let known = null;

export const shiftDay = (day, n) => new Date(Date.parse(`${day}T00:00:00Z`) - n * DAY_MS).toISOString().slice(0, 10);
const daysBack = (today, day) => Math.round((Date.parse(`${today}T00:00:00Z`) - Date.parse(`${day}T00:00:00Z`)) / DAY_MS);

// kept per sign-in: another person on the same browser asks again (an Owner never gets a staff member's window)
const mine = () => (known && known.token === localStorage.getItem('token') && known.today === todayIST() ? known : null);

export function useEntryWindow() {
  const [win, setWin] = useState(mine);
  useEffect(() => {
    if (mine()) return undefined;
    let live = true;
    const token = localStorage.getItem('token');
    axios.get('/api/auth/entry-window').then(r => { known = { ...r.data, token }; if (live) setWin(known); }).catch(() => {});
    return () => { live = false; };
  }, []);
  return win;
}

function Chips({ today, value, pick, testId }) {
  return (
    <span className="mt-1.5 flex flex-wrap gap-1.5">
      {CHIPS.map(([label, n]) => {
        const day = shiftDay(today, n);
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
  return earliest && saved.current && saved.current < earliest ? saved.current : null;
}

export function EntryDate({ value, onChange, disabled, readOnly, inputRef, min, ...props }) {
  const win = useEntryWindow();
  const today = win?.today || todayIST();
  const earliest = win ? win.earliest : shiftDay(today, 3);
  const testId = props['data-testid'] || 'entry-date';
  const kept = useKeptDay(value, earliest);
  const floor = [kept || earliest, min].filter(Boolean).sort().pop();
  const open = !disabled && !readOnly;
  return (
    <span className="block">
      <input {...props} type="date" ref={inputRef} min={floor} value={value} onChange={onChange} disabled={disabled} readOnly={readOnly} />
      {open && <Chips today={today} value={value} pick={day => onChange?.({ target: { value: day } })} testId={testId} />}
      {open && <Note value={value} today={today} earliest={earliest} kept={kept} testId={testId} />}
    </span>);
}
