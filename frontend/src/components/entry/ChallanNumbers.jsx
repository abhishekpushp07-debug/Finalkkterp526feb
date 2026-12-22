import React from 'react';
import { Plus, Trash2, AlertTriangle } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { formatDate } from '../../services/api';
import { formatReportMoney } from '../../services/reportMoney';

// Company Challan No = the number on the supplier's paper challan. System Challan No = SitePe's own number.
// Both are typed text / read-only text: no list opens on them.
export const MAX_NO = 60;
export const vehicleText = value => String(value || '').toUpperCase();
export const blankChallanRef = () => ({ company_challan_no: '', vehicle_no: '' });

// A save answered "this number already exists": the operator goes back or saves anyway.
export const challanWarning = error => {
  const detail = error?.response?.status === 409 ? error.response.data?.detail : null;
  return detail && typeof detail === 'object' && ['duplicate_company_challan_no', 'bill_challan_warnings'].includes(detail.code) ? detail : null;
};

// Typed challan lines of a bill, ready to save; `bad` = first line that has a vehicle but no challan number.
export const cleanChallanRefs = lines => {
  const refs = (lines || []).map(line => ({ company_challan_no: String(line.company_challan_no || '').trim(), vehicle_no: String(line.vehicle_no || '').trim() }))
    .filter(line => line.company_challan_no || line.vehicle_no);
  return { refs, bad: refs.findIndex(line => !line.company_challan_no) };
};

export const CompanyChallanNoField = ({ value, onChange, testId = 'company-challan-no' }) => (
  <div className="space-y-2">
    <Label htmlFor={testId}>Company Challan No *</Label>
    <Input id={testId} data-testid={testId} value={value || ''} maxLength={MAX_NO} required autoComplete="off" className="input-glossy"
      placeholder="Jaise 4521, A/118, 23-24/77" onChange={e => onChange(e.target.value)} />
    <p className="text-xs text-slate-500">Supplier ke kaagaz par likha number</p>
  </div>
);

export const SystemChallanNoField = ({ value }) => (
  <div className="space-y-2">
    <Label>System Challan No</Label>
    <div data-testid="system-challan-no" className="flex h-10 items-center rounded-md bg-slate-100 px-3 font-mono text-sm text-slate-700">{value || 'Save par apne aap banega'}</div>
    <p className="text-xs text-slate-500">System ka apna number; badla nahi ja sakta</p>
  </div>
);

export const VehicleNoField = ({ value, onChange, testId = 'vehicle-no' }) => (
  <div className="space-y-2">
    <Label htmlFor={testId}>Vehicle No</Label>
    <Input id={testId} data-testid={testId} value={value || ''} maxLength={MAX_NO} autoComplete="off" className="input-glossy uppercase placeholder:normal-case"
      placeholder="Gaadi ka number likhiye, ya khaali chhodiye" onChange={e => onChange(vehicleText(e.target.value))} />
  </div>
);

export const BillChallanLines = ({ lines, onChange }) => {
  const setLine = (index, field, value) => onChange(lines.map((line, i) => (i === index ? { ...line, [field]: value } : line)));
  return (
    <div className="rounded-xl border border-slate-200 p-4 md:col-span-2" data-testid="bill-challans-section">
      <div className="mb-1 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-slate-800">Site Challan No</h2>
        <Button type="button" variant="outline" size="sm" data-testid="bill-challan-add" onClick={() => onChange([...lines, blankChallanRef()])}>
          <Plus className="mr-2 h-4 w-4" />Challan jodo
        </Button>
      </div>
      <p className="mb-4 text-xs text-slate-500">Is bill mein jin challan ka maal hai, unke number likhiye. Challan na ho to khaali chhod dijiye.</p>
      <div className="space-y-3">
        {lines.map((line, i) => (
          <div key={i} data-testid={`bill-challan-line-${i}`} className="grid grid-cols-1 items-start gap-3 rounded-xl bg-slate-50 p-3 sm:grid-cols-[1fr_1fr_auto]">
            <div className="space-y-1">
              <Label htmlFor={`bill-challan-no-${i}`} className="text-xs">Company Challan No</Label>
              <Input id={`bill-challan-no-${i}`} data-testid={`bill-challan-no-${i}`} value={line.company_challan_no || ''} maxLength={MAX_NO} autoComplete="off"
                placeholder="Supplier ke kaagaz par likha number" onChange={e => setLine(i, 'company_challan_no', e.target.value)} />
            </div>
            <div className="space-y-1">
              <Label htmlFor={`bill-challan-vehicle-${i}`} className="text-xs">Vehicle No</Label>
              <Input id={`bill-challan-vehicle-${i}`} data-testid={`bill-challan-vehicle-${i}`} value={line.vehicle_no || ''} maxLength={MAX_NO} autoComplete="off" className="uppercase placeholder:normal-case"
                placeholder="Gaadi ho to likhiye" onChange={e => setLine(i, 'vehicle_no', vehicleText(e.target.value))} />
            </div>
            <Button type="button" variant="ghost" size="sm" aria-label="Challan line hatao" data-testid={`bill-challan-remove-${i}`}
              className="justify-self-end text-red-500 sm:mt-6" onClick={() => onChange(lines.filter((_, x) => x !== i))}>
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        ))}
        {lines.length === 0 && <p className="text-sm text-slate-400" data-testid="bill-challans-empty">Is bill par koi challan nahi likha.</p>}
      </div>
    </div>
  );
};

// A bill made by Convert to bill: one line that starts with the challan's numbers and can be changed on the bill (the challan itself stays as it is).
export const BillSourceChallanLine = ({ line, onChange }) => {
  const set = (field, value) => onChange({ ...line, [field]: value });
  return (
    <div className="rounded-xl border border-slate-200 p-4 md:col-span-2" data-testid="bill-source-challan-section">
      <h2 className="text-base font-semibold text-slate-800">Site Challan No</h2>
      <p className="mb-4 text-xs text-slate-500">Yeh bill challan se bana hai. Number usi challan se aaye hain; zaroorat ho to yahan badal sakte hain. Challan par likha number nahi badlega.</p>
      <div className="grid grid-cols-1 gap-3 rounded-xl bg-slate-50 p-3 sm:grid-cols-3">
        <div className="space-y-1">
          <Label htmlFor="bill-source-company-no" className="text-xs">Company Challan No *</Label>
          <Input id="bill-source-company-no" data-testid="bill-source-company-no" value={line.company_challan_no || ''} maxLength={MAX_NO} autoComplete="off"
            placeholder="Supplier ke kaagaz par likha number" onChange={e => set('company_challan_no', e.target.value)} />
        </div>
        <div className="space-y-1">
          <Label htmlFor="bill-source-system-no" className="text-xs">System Challan No</Label>
          <Input id="bill-source-system-no" data-testid="bill-source-system-no" value={line.system_challan_no || ''} maxLength={MAX_NO} autoComplete="off" className="font-mono"
            placeholder="Khaali = challan ka apna number" onChange={e => set('system_challan_no', e.target.value)} />
        </div>
        <div className="space-y-1">
          <Label htmlFor="bill-source-vehicle-no" className="text-xs">Vehicle No</Label>
          <Input id="bill-source-vehicle-no" data-testid="bill-source-vehicle-no" value={line.vehicle_no || ''} maxLength={MAX_NO} autoComplete="off" className="uppercase placeholder:normal-case"
            placeholder="Gaadi ho to likhiye" onChange={e => set('vehicle_no', vehicleText(e.target.value))} />
        </div>
      </div>
    </div>
  );
};

// Read-only: Company Challan No and System Challan No always side by side, in this order.
export const ChallanRefsTable = ({ refs, testId = 'challan-refs' }) => (
  <div className="overflow-x-auto" data-testid={testId}>
    <table className="w-full text-sm">
      <thead>
        <tr className="text-left text-[11px] uppercase tracking-wide text-slate-500">
          <th className="py-2 pr-4 font-semibold">Company Challan No</th><th className="py-2 pr-4 font-semibold">System Challan No</th><th className="py-2 font-semibold">Vehicle No</th>
        </tr>
      </thead>
      <tbody>
        {(refs || []).map((ref, i) => (
          <tr key={i} className="border-t border-slate-100" data-testid={`${testId}-row-${i}`}>
            <td className="break-all py-2 pr-4 font-semibold text-slate-800">{ref.company_challan_no || '—'}</td>
            <td className="py-2 pr-4 font-mono text-xs text-slate-600">{ref.system_challan_no || '—'}</td>
            <td className="break-all py-2 text-slate-700">{ref.vehicle_no || '—'}{ref.changed_on_bill && <span data-testid={`${testId}-changed-${i}`} className="ml-2 whitespace-nowrap rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">Bill par badla gaya</span>}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const WARNING_TEXT = {
  on_other_challan: m => `Company Challan No ${m.company_challan_no} isi party ke ek aur challan par pehle se hai`,
  on_other_bill: m => `Challan No ${m.company_challan_no} isi party ke ek aur bill par pehle se likha hai`,
  challan_in_system: m => `Challan No ${m.company_challan_no} ka challan system mein pehle se darj hai`,
};

export const ChallanWarningDialog = ({ warning, busy, onBack, onSaveAnyway }) => {
  if (!warning) return null;
  const rows = warning.matches || [];
  return (
    <Dialog open onOpenChange={open => { if (!open && !busy) onBack(); }}>
      <DialogContent data-testid="challan-warning-dialog" className="w-[calc(100%-2rem)] sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-amber-700"><AlertTriangle className="h-5 w-5 shrink-0" />Yeh challan number pehle se hai</DialogTitle>
          <DialogDescription>Save se pehle ek baar mila lijiye. Yeh sirf chetavni hai, rok nahi.</DialogDescription>
        </DialogHeader>
        <div className="max-h-72 space-y-2 overflow-y-auto">
          {rows.map((m, i) => (
            <div key={i} data-testid={`challan-warning-row-${i}`} data-warning-type={m.type} className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm">
              <p className="font-semibold text-amber-900">{(WARNING_TEXT[m.type] || (() => warning.message))(m)}</p>
              <p className="mt-1 text-xs text-amber-800">
                {formatDate(m.date)} · {m.type === 'on_other_bill' ? `Bill ${m.bill_no}` : `System Challan No ${m.challan_no}`} · {formatReportMoney(m.amount)}
              </p>
            </div>
          ))}
          {rows.some(m => m.type === 'challan_in_system') && (
            <p data-testid="challan-warning-convert-hint" className="text-sm text-slate-700">
              Is challan ka bill usi challan se <b>Convert to bill</b> karke banaiye. Seedha bill wahi maal stock mein dobara chadha deta hai.
            </p>
          )}
        </div>
        <DialogFooter className="gap-2">
          <Button type="button" variant="outline" disabled={busy} data-testid="challan-warning-back" onClick={onBack}>Wapas</Button>
          <Button type="button" disabled={busy} data-testid="challan-warning-save-anyway" className="bg-amber-600 text-white hover:bg-amber-700" onClick={onSaveAnyway}>Phir bhi save karo</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
