import React, { useEffect, useState } from 'react';
import { Loader2, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../../services/managedAxios';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';

// C7 (owner 2026-12-07): the Old Deals tab is gone. While old deals are left, the Owner retires them here once:
// their bills become Rejected (count nowhere), entries leave the old part, the deals are marked deleted (history kept).
export const OldDealsRetire = ({ onDone }) => {
  const [left, setLeft] = useState(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { axios.get('/api/labour-register/deals/retire').then(r => setLeft(r.data)).catch(() => setLeft(null)); }, []);
  if (!left?.deals) return null;
  const go = async () => {
    setBusy(true);
    try {
      const { data } = await axios.post('/api/labour-register/deals/retire', { reason: reason.trim() });
      toast.success(data.message); setLeft(null); onDone();
    } catch (e) { toast.error(errText(e, 'Purane deal nahi hate')); } finally { setBusy(false); }
  };
  return (
    <section className="space-y-2 rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 p-4" data-testid="sc-old-deals">
      <p className="text-sm font-black text-slate-900">Purane Deals (Old Deals tab) abhi bache hain: {left.deals} deal · {left.bills} bill · {left.entries} entry</p>
      <p className="text-xs text-slate-600">Hatane par: unke bill Rejected (kisi total, ledger, report me nahi), Fixed hisse ki ₹0 entry cancel, baaki entry contractor ke apne-aap wale deal me (rakam wahi), deal delete (history me sab rahega).</p>
      <div className="flex flex-wrap gap-2">
        <input className={`${fieldClass} max-w-md`} value={reason} maxLength={300} placeholder="Wajah (zaroori), jaise: sirf testing thi" onChange={e => setReason(e.target.value)} data-testid="sc-old-deals-reason" />
        <Button disabled={busy || reason.trim().length < 3} onClick={go} className="bg-rose-700 text-white hover:bg-rose-800" data-testid="sc-old-deals-retire">
          {busy ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Trash2 className="mr-1 h-4 w-4" />}Purane deal hatao</Button>
      </div>
    </section>
  );
};
