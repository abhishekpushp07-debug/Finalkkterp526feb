import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Settings2 } from 'lucide-react';
import { partyTypeAPI } from '../../services/api';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';

// Phase 2.2: every party type has its 'hisaab ka tareeka'. System types are fixed; an owner-made type picks one of these.
export const HISAAB_CHOICES = [
  { key: 'kaam', title: 'Kaam', note: 'Labour Register, deal, subcontract' },
  { key: 'trip', title: 'Trip', note: 'Gaadi bhaada: trip se bill' },
  { key: 'kiraya', title: 'Kiraya', note: 'Machine / gaadi / godam ka kiraya' },
  { key: 'fees', title: 'Fees', note: 'Consultant ki fees' },
  { key: 'govt', title: 'Govt', note: 'Sarkari demand' },
];

export const HisaabPick = ({ value, onChange, testId = 'hisaab-pick' }) => (
  <div className="grid grid-cols-2 gap-2 sm:grid-cols-3" role="radiogroup" data-testid={testId}>
    {HISAAB_CHOICES.map(c => (
      <button key={c.key} type="button" role="radio" aria-checked={value === c.key} onClick={() => onChange(c.key)} data-testid={`${testId}-${c.key}`}
        className={`rounded-xl border px-3 py-2 text-left transition-[border-color,background-color] duration-150 ${value === c.key ? 'border-blue-600 bg-blue-50 ring-1 ring-blue-200' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
        <span className="block text-sm font-semibold text-slate-800">{c.title}</span>
        <span className="block text-[11px] text-slate-500">{c.note}</span>
      </button>
    ))}
  </div>
);

const TypeRow = ({ type, canEdit, onSaved }) => {
  const [saving, setSaving] = useState(false);
  const change = async key => {
    if (key === type.hisaab_model) return;
    setSaving(true);
    try { await partyTypeAPI.update(type.id, { hisaab_model: key }); toast.success(`${type.label}: hisaab ${key}`); onSaved(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Save nahi hua'); }
    finally { setSaving(false); }
  };
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3" data-testid={`hisaab-row-${type.code}`}>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <span className="text-sm font-bold text-slate-800">{type.label}</span>
        <span className="text-xs text-slate-500" data-testid={`hisaab-current-${type.code}`}>
          {type.hisaab_title} · {type.hisaab_note}{type.hisaab_fixed ? ' (fix)' : !type.hisaab_saved ? ' (naam se, badal sakte hain)' : ''}
        </span>
      </div>
      {!type.hisaab_fixed && canEdit && <div className={saving ? 'pointer-events-none opacity-60' : ''}><HisaabPick value={type.hisaab_model} onChange={change} testId={`hisaab-edit-${type.code}`} /></div>}
    </div>
  );
};

export const PartyTypeModelsButton = ({ types, canEdit, onSaved }) => {
  const [open, setOpen] = useState(false);
  useEffect(() => { if (open) onSaved(); }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} data-testid="party-type-hisaab-btn" title="Har type ka hisaab ka tareeka"
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border-2 border-dashed border-slate-300 transition-colors duration-150 hover:border-blue-400">
        <Settings2 className="h-3.5 w-3.5 text-slate-500" />
      </button>
      <ReportModal open={open} onClose={() => setOpen(false)} title="Party Types · Hisaab ka tareeka" palette={PALETTE[1]} size="md" testId="party-type-hisaab-modal">
        <p className="mb-3 text-xs text-slate-500">Har type ki entry uske apne form mein hoti hai. Kharcha hamesha payment se ginta hai; entry / bill sirf baaki banata hai. Challan sirf Supplier ka.</p>
        <div className="space-y-2">{types.map(t => <TypeRow key={t.id || t.code} type={t} canEdit={canEdit} onSaved={onSaved} />)}</div>
      </ReportModal>
    </>
  );
};
