import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { errText, fieldClass, lrApi } from '../labour/lrKit';

// Contractor + service ka rate: Labour Register ki entry me apne aap aata hai (wahan badal bhi sakte hain).
export const ServiceRateList = ({ canEdit }) => {
  const [contractors, setContractors] = useState(null);
  const [partyId, setPartyId] = useState('');
  const [draft, setDraft] = useState({});
  const [busy, setBusy] = useState('');
  const load = () => lrApi.contractors().then(d => setContractors(d.contractors || [])).catch(() => setContractors([]));
  useEffect(() => { load(); }, []);
  const party = (contractors || []).find(c => c.id === partyId);
  useEffect(() => { setDraft(Object.fromEntries((party?.services || []).map(s => [s.item_id, { rate: s.rate, unit: s.rate_unit }]))); }, [party]);
  const save = async (s) => {
    setBusy(s.item_id);
    try { await lrApi.saveRate({ party_id: partyId, item_id: s.item_id, rate: +draft[s.item_id].rate || 0, unit: draft[s.item_id].unit }); toast.success(`${s.name} ka rate save ho gaya`); await load(); }
    catch (e) { toast.error(errText(e, 'Rate save nahi hua')); }
    finally { setBusy(''); }
  };
  if (contractors === null) return <Loader2 className="h-5 w-5 animate-spin text-slate-400" />;
  return (
    <div className="space-y-3 rounded-2xl border border-amber-200 bg-amber-50/40 p-4" data-testid="service-rate-list">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-bold text-slate-900">Rate list · contractor + service</p>
          <p className="text-xs text-slate-600">Yahi rate <Link to="/labour-register" className="font-semibold text-amber-800 underline" data-testid="rate-list-register-link">Labour Register</Link> ki entry me apne aap aata hai.</p>
        </div>
        <select className={`${fieldClass} w-full sm:w-72`} value={partyId} onChange={e => setPartyId(e.target.value)} data-testid="rate-list-party">
          <option value="">Contractor chuniye</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name} · {c.party_type.replace(/_/g, ' ')}</option>)}
        </select>
      </div>
      {party && (party.services.length ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="w-full min-w-[560px] text-sm" data-testid="rate-list-table">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase text-slate-500"><tr>{['Service', 'Unit', 'Rate', ''].map(h => <th key={h} className="px-3 py-2">{h}</th>)}</tr></thead>
            <tbody>
              {party.services.map(s => (
                <tr key={s.item_id} className="border-t border-slate-100" data-testid={`rate-row-${s.item_id}`}>
                  <td className="px-3 py-2 font-semibold text-slate-800">{s.category} → {s.name}</td>
                  <td className="px-3 py-2"><select className={fieldClass} disabled={!canEdit} value={draft[s.item_id]?.unit || ''} onChange={e => setDraft(d => ({ ...d, [s.item_id]: { ...d[s.item_id], unit: e.target.value } }))} data-testid={`rate-unit-${s.item_id}`}>
                    {(s.units.length ? s.units : [s.rate_unit]).map(u => <option key={u} value={u}>{u}</option>)}</select></td>
                  <td className="px-3 py-2"><input type="number" min="0" step="any" className={fieldClass} disabled={!canEdit} value={draft[s.item_id]?.rate ?? 0} onChange={e => setDraft(d => ({ ...d, [s.item_id]: { ...d[s.item_id], rate: e.target.value } }))} data-testid={`rate-value-${s.item_id}`} /></td>
                  <td className="px-3 py-2 text-right">{canEdit && <Button size="sm" disabled={busy === s.item_id} onClick={() => save(s)} data-testid={`rate-save-${s.item_id}`}>{busy === s.item_id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <><Save className="mr-1 h-3.5 w-3.5" />Save</>}</Button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <p className="text-sm text-amber-800" data-testid="rate-list-no-services">Is contractor par koi service category nahi judi. Parties me jodiye.</p>)}
    </div>
  );
};
