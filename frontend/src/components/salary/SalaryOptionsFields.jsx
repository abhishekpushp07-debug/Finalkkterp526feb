import React from 'react';
import { Input } from '../ui/input';

export const BLANK_OPTIONS = {
  pf_enabled: false, esi_enabled: false,
  hra_enabled: false, hra_type: 'fixed', hra_value: '',
  salary_tds_enabled: false, salary_tds_type: 'fixed', salary_tds_value: '',
  other_enabled: false, other_name: '', other_effect: 'add', other_type: 'fixed', other_value: '',
};

export const optionsOf = staff => Object.fromEntries(Object.entries(BLANK_OPTIONS).map(([key, blank]) =>
  [key, key.endsWith('_value') ? (staff[key] || '') : staff[key] ?? blank]));

export const optionsPayload = form => Object.fromEntries(Object.keys(BLANK_OPTIONS).map(key =>
  [key, key.endsWith('_value') ? parseFloat(form[key]) || 0 : form[key]]));

const AMOUNT_ROWS = [['hra', 'HRA'], ['salary_tds', 'Salary TDS'], ['other', 'Others']];

export const optionsError = form => {
  for (const [key, label] of AMOUNT_ROWS) {
    if (!form[`${key}_enabled`]) continue;
    const value = parseFloat(form[`${key}_value`]);
    if (!(value > 0)) return `${label}: enter an amount above 0`;
    if (form[`${key}_type`] === 'pct_of_basic' && value > 100) return `${label}: percent cannot be more than 100`;
  }
  return form.other_enabled && !form.other_name.trim() ? 'Others: give it a name' : null;
};

const amountText = (staff, key) => staff[`${key}_type`] === 'pct_of_basic' ? `${staff[`${key}_value`]}%` : `₹${staff[`${key}_value`]}`;
export const optionTags = staff => [
  staff.pf_enabled && 'PF', staff.esi_enabled && 'ESI',
  staff.hra_enabled && `HRA ${amountText(staff, 'hra')}`,
  staff.salary_tds_enabled && `Salary TDS ${amountText(staff, 'salary_tds')}`,
  staff.other_enabled && `${staff.other_name} ${staff.other_effect === 'cut' ? '−' : '+'}${amountText(staff, 'other')}`,
  staff.advance_recovery_monthly > 0 && `Advance −₹${staff.advance_recovery_monthly}/month`,
].filter(Boolean);

const Chip = ({ on, onClick, testId, children }) => (
  <button type="button" onClick={onClick} aria-pressed={on} data-testid={testId}
    className={`h-8 rounded-md border px-2.5 text-[11px] font-semibold transition-colors ${on ? 'border-blue-600 bg-blue-600 text-white' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'}`}>{children}</button>
);

const Tick = ({ checked, onChange, testId, children }) => (
  <label className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
    <input type="checkbox" checked={checked} onChange={onChange} data-testid={testId} />{children}
  </label>
);

const AmountRow = ({ form, set, name, label, note, children }) => {
  const on = form[`${name}_enabled`], pct = form[`${name}_type`] === 'pct_of_basic';
  return (
    <div className="rounded-lg border border-slate-200 p-2.5" data-testid={`salary-opt-${name}-row`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Tick checked={on} onChange={e => set({ [`${name}_enabled`]: e.target.checked })} testId={`salary-opt-${name}`}>{label}</Tick>
        <span className="text-[10px] text-slate-500">{note}</span>
      </div>
      {on && <div className="mt-2 flex flex-wrap items-center gap-2">
        {children}
        <Chip on={!pct} onClick={() => set({ [`${name}_type`]: 'fixed' })} testId={`salary-opt-${name}-fixed`}>₹ per month</Chip>
        <Chip on={pct} onClick={() => set({ [`${name}_type`]: 'pct_of_basic' })} testId={`salary-opt-${name}-pct`}>% of Base Salary</Chip>
        <Input type="number" min="0" step="0.01" className="h-8 w-28 text-xs" placeholder={pct ? '%' : '₹'} value={form[`${name}_value`]}
          onChange={e => set({ [`${name}_value`]: e.target.value })} data-testid={`salary-opt-${name}-value`} />
      </div>}
    </div>
  );
};

export const SalaryOptionsFields = ({ form, setForm }) => {
  const set = patch => setForm(f => ({ ...f, ...patch }));
  return (
    <div className="space-y-2 border-t pt-3" data-testid="salary-options">
      <p className="text-xs font-semibold text-violet-700">Salary options</p>
      <div className="flex flex-wrap items-center gap-4 rounded-lg border border-slate-200 p-2.5">
        <Tick checked={form.pf_enabled} onChange={e => set({ pf_enabled: e.target.checked })} testId="salary-opt-pf">PF (12%)</Tick>
        <Tick checked={form.esi_enabled} onChange={e => set({ esi_enabled: e.target.checked })} testId="salary-opt-esi">ESI (0.75%)</Tick>
        <span className="ml-auto text-[10px] text-slate-500">Cut from salary</span>
      </div>
      <AmountRow form={form} set={set} name="hra" label="HRA" note="Added to salary" />
      <AmountRow form={form} set={set} name="salary_tds" label="Salary TDS" note="Cut from salary" />
      <AmountRow form={form} set={set} name="other" label="Others" note={form.other_effect === 'cut' ? 'Cut from salary' : 'Added to salary'}>
        <Input className="h-8 w-full text-xs sm:w-40" placeholder="Name, e.g. Mobile allowance" maxLength={40} value={form.other_name}
          onChange={e => set({ other_name: e.target.value })} data-testid="salary-opt-other-name" />
        <div className="flex w-full gap-2 sm:w-auto">
          <Chip on={form.other_effect !== 'cut'} onClick={() => set({ other_effect: 'add' })} testId="salary-opt-other-add">Add to salary</Chip>
          <Chip on={form.other_effect === 'cut'} onClick={() => set({ other_effect: 'cut' })} testId="salary-opt-other-cut">Cut from salary</Chip>
        </div>
      </AmountRow>
    </div>
  );
};
