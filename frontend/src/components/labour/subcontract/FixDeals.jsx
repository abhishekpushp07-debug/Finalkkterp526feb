import React, { useState } from 'react';
import { AlertTriangle, Pencil } from 'lucide-react';
import { formatCurrency } from '../../../services/api';
import { Button } from '../../ui/button';

const FIRST = 6;
const jump = id => document.querySelector(`[data-testid="sc-deal-${id}"]`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });

// C4 "Fix deals": deals made by themselves for entries written without a deal (priced from the contractor's rate list).
// Name one (it becomes a normal deal), or open its entries and move them to the right deal / stage.
export const FixDeals = ({ deals, money, manage, onName }) => {
  const [all, setAll] = useState(false);
  const auto = deals.filter(d => d.kind === 'auto' && d.status === 'active');
  if (!auto.length) return null;
  const shown = all ? auto : auto.slice(0, FIRST);
  return (
    <section className="space-y-2 rounded-2xl border-2 border-rose-200 bg-rose-50/70 p-4" data-testid="sc-fix-deals">
      <p className="flex items-center gap-2 text-sm font-black text-rose-900"><AlertTriangle className="h-4 w-4" />Fix deals · {auto.length} deal apne aap bane</p>
      <p className="text-xs text-rose-800">Entry bina deal ke likhi gayi, to contractor ki rate list se yeh deal bana. Naam dijiye (asli deal ban jayega) ya Entries khol kar sahi deal / stage me daaliye.</p>
      <div className="space-y-1.5">{shown.map(d => (
        <div key={d.id} className="flex flex-wrap items-center gap-2 rounded-xl bg-white px-3 py-2 text-xs" data-testid={`sc-fix-row-${d.id}`}>
          <button type="button" onClick={() => jump(d.id)} className="font-bold text-slate-900 underline decoration-rose-300 underline-offset-2 transition-colors hover:text-rose-700" data-testid={`sc-fix-jump-${d.id}`}>{d.party_name}</button>
          <span className="text-slate-500">{d.name}{d.site_name ? ` · ${d.site_name}` : ''}</span>
          <span className="ml-auto tabular-nums font-semibold text-slate-700">{d.entries?.count || 0} entry{money ? ` · ${formatCurrency(d.entries?.amount || 0)}` : ''}</span>
          {manage && <Button size="sm" variant="outline" className="h-7 px-2" onClick={() => onName(d)} data-testid={`sc-fix-name-${d.id}`}><Pencil className="mr-1 h-3 w-3" />Naam do</Button>}
        </div>))}
      </div>
      {auto.length > FIRST && <button type="button" onClick={() => setAll(v => !v)} className="text-xs font-bold text-rose-800 underline underline-offset-2 transition-colors hover:text-rose-950"
        data-testid="sc-fix-more">{all ? 'Kam dikhaiye' : `Sab ${auto.length} dikhaiye`}</button>}
    </section>
  );
};
