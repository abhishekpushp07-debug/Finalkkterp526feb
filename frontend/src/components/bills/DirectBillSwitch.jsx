import React, { useState } from 'react';
import { Lock, Unlock } from 'lucide-react';
import { toast } from 'sonner';
import { Link, useSearchParams } from 'react-router-dom';
import { setDirectBill, useDirectBill } from '../../hooks/useDirectBill';

// Owner-only: turn the direct New Bill on/off. Everyone else sees why New Bill is missing.
export const DirectBillSwitch = ({ state }) => {
  const [busy, setBusy] = useState(false);
  if (!state || (state.direct_bill && !state.can_change)) return null;
  const flip = async () => {
    setBusy(true);
    try { const d = await setDirectBill(!state.direct_bill); toast.success(d.direct_bill ? 'Seedha New Bill chalu' : 'Seedha New Bill band'); }
    catch (e) { toast.error(e?.response?.data?.detail || 'Switch nahi badla'); } finally { setBusy(false); }
  };
  const Icon = state.direct_bill ? Unlock : Lock;
  const label = state.direct_bill ? 'New Bill: chalu' : 'New Bill band · bill challan ya Labour Register se';
  if (!state.can_change) return <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1.5 text-[11px] font-bold text-slate-600" data-testid="direct-bill-off-note"><Icon className="h-3.5 w-3.5" />{label}</span>;
  return (
    <button type="button" onClick={flip} disabled={busy} title="Sirf owner: seedha New Bill chalu / band" data-testid="direct-bill-switch"
      className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-[11px] font-bold transition-colors ${state.direct_bill ? 'border-emerald-300 bg-emerald-50 text-emerald-800 hover:bg-emerald-100' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}>
      <Icon className="h-3.5 w-3.5" />{label}
    </button>
  );
};

// /bills/new: a linked adjustment always opens; a fresh direct bill only while the owner keeps New Bill on.
export const DirectBillGate = ({ children }) => {
  const [params] = useSearchParams();
  const state = useDirectBill();
  if (params.get('adjustment_of') || state?.direct_bill) return children;
  if (!state) return <div className="p-10 text-center text-sm text-slate-500" data-testid="direct-bill-gate-loading">…</div>;
  return (
    <div className="mx-auto max-w-xl space-y-3 rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm" data-testid="direct-bill-gate">
      <Lock className="mx-auto h-8 w-8 text-slate-500" />
      <h1 className="text-xl font-black text-slate-900">Seedha New Bill band hai</h1>
      <p className="text-sm text-slate-600">Bill ab challan se (Challans me "Convert to bill") ya Labour Register se ("Register se bill") banta hai, taaki har bill ke peeche asli entry ho.{state.can_change ? ' Owner ke roop me aap Bills page par ise chalu kar sakte hain.' : ''}</p>
      <div className="flex justify-center gap-2">
        <Link to="/challans" className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-bold text-white hover:bg-slate-800" data-testid="direct-bill-gate-challans">Challans</Link>
        <Link to="/labour-register" className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50" data-testid="direct-bill-gate-register">Labour Register</Link>
      </div>
    </div>
  );
};
