import React, { useState } from 'react';
import { ChevronRight } from 'lucide-react';
import { ScopedControl } from './ScopedControl';

const LOCAL = { action: 'local' };
export const COLS = [['view', 'View'], ['add', 'Add'], ['edit', 'Edit'], ['check', 'Check'], ['export', 'Export']];
const stateOf = (keys, have) => (!keys.length ? 'na' : keys.every(k => have.has(k)) ? 'full' : keys.some(k => have.has(k)) ? 'part' : 'none');
const allKeys = columns => COLS.flatMap(([col]) => columns[col]);

// Ticking Add or Edit also gives that part's View and the lists its forms read; unticking removes only the keys of that tick.
export const applyTick = (selected, row, columns, cols, turnOn) => {
  const keys = cols.flatMap(col => columns[col]);
  if (!turnOn) return selected.filter(k => !keys.includes(k));
  const extra = cols.some(col => col === 'add' || col === 'edit') ? [...row.needs, ...columns.view] : [];
  return [...new Set([...selected, ...keys, ...extra])];
};

const Tick = ({ keys, have, locked, disabled, onToggle, testId, label }) => {
  const st = stateOf(keys, have);
  if (st === 'na') return <span className="text-slate-300">—</span>;
  const fromRole = keys.every(k => locked.has(k));
  return (
    <label className="inline-flex flex-col items-center gap-0.5">
      <ScopedControl as="input" policy={LOCAL} type="checkbox" className="h-4 w-4 accent-slate-900" checked={st === 'full'} disabled={disabled || fromRole}
        ref={el => { if (el) el.indeterminate = st === 'part'; }} onChange={() => onToggle(st !== 'full')} data-testid={testId} aria-label={label} />
      {st === 'part' && <span className="text-[10px] text-amber-700">thoda</span>}
      {fromRole && <span className="text-[10px] text-slate-500">role se</span>}
    </label>
  );
};

// Section access grid: tick a section and every sub-section comes with it; open the section to remove any part.
export const SectionGrid = ({ layout, have, locked, selected, onChange, disabled, prefix = 'section' }) => {
  const [open, setOpen] = useState({});
  const toggle = (row, columns, cols) => turnOn => onChange(applyTick(selected, row, columns, cols, turnOn));
  const all = COLS.map(([col]) => col);
  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200" data-testid={`${prefix}-grid`}>
      <table className="w-full min-w-[620px] text-sm">
        <thead><tr className="bg-slate-100 text-left"><th className="px-3 py-2 font-bold text-slate-700">Section</th><th className="px-2 py-2 text-center font-bold text-slate-700">Poora</th>{COLS.map(([k, l]) => <th key={k} className="px-2 py-2 text-center font-bold text-slate-700">{l}</th>)}</tr></thead>
        <tbody>
          {layout.map(row => (
            <React.Fragment key={row.section}>
              <tr className="border-t border-slate-200" data-testid={`${prefix}-row-${row.section}`}>
                <td className="px-3 py-2">
                  <ScopedControl as="button" policy={LOCAL} type="button" aria-expanded={!!open[row.section]} onClick={() => setOpen(o => ({ ...o, [row.section]: !o[row.section] }))} data-testid={`${prefix}-expand-${row.section}`}
                    className="flex items-center gap-1.5 text-left font-semibold text-slate-900 transition-colors duration-150 hover:text-teal-700">
                    <ChevronRight className={`h-4 w-4 shrink-0 text-slate-400 transition-transform duration-150 ${open[row.section] ? 'rotate-90' : ''}`} />{row.section}
                    <span className="text-[11px] font-normal text-slate-500">· {row.parts.length} hisse</span>
                  </ScopedControl>
                </td>
                <td className="px-2 py-2 text-center"><Tick keys={allKeys(row.columns)} have={have} locked={locked} disabled={disabled} onToggle={toggle(row, row.columns, all)} testId={`${prefix}-all-${row.section}`} label={`${row.section} poora`} /></td>
                {COLS.map(([col]) => <td key={col} className="px-2 py-2 text-center"><Tick keys={row.columns[col]} have={have} locked={locked} disabled={disabled} onToggle={toggle(row, row.columns, [col])} testId={`${prefix}-tick-${row.section}-${col}`} label={`${row.section} ${col}`} /></td>)}
              </tr>
              {open[row.section] && row.parts.map(part => (
                <tr key={part.key} className="border-t border-slate-100 bg-slate-50/80" data-testid={`${prefix}-part-${part.key}`}>
                  <td className="py-1.5 pl-9 pr-3 text-[13px] text-slate-700">{part.label}</td>
                  <td className="px-2 py-1.5 text-center"><Tick keys={allKeys(part.columns)} have={have} locked={locked} disabled={disabled} onToggle={toggle(row, part.columns, all)} testId={`${prefix}-part-all-${part.key}`} label={`${part.label} poora`} /></td>
                  {COLS.map(([col]) => <td key={col} className="px-2 py-1.5 text-center"><Tick keys={part.columns[col]} have={have} locked={locked} disabled={disabled} onToggle={toggle(row, part.columns, [col])} testId={`${prefix}-part-tick-${part.key}-${col}`} label={`${part.label} ${col}`} /></td>)}
                </tr>
              ))}
            </React.Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
};
