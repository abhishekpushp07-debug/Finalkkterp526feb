import React, { useState } from 'react';
import { BookOpen, ChevronDown, Layers, ListChecks, Pencil, Plus, Receipt } from 'lucide-react';
import { formatCurrency } from '../../../services/api';
import { Button } from '../../ui/button';
import { ReasonBox, scApi } from './scKit';
import { ThekaCard } from './ThekaCard';
import { DealEntries } from './DealEntries';

const ASK = {
  status: d => ({ text: d.status === 'active' ? 'Deal band hoga: iske kisi stage me nayi entry nahi banegi. Sab stage, bill aur history dikhte rahenge.' : 'Deal dobara chalu hoga.',
    confirm: d.status === 'active' ? 'Haan, band karo' : 'Haan, chalu karo', run: r => scApi.editDeal(d.id, { status: d.status === 'active' ? 'closed' : 'active', reason: r }) }),
  delete: d => ({ text: 'Khaali deal delete hoga (History me rahega). Stage ya entry ho to delete nahi hota; tab Band kariye.', confirm: 'Haan, delete karo', tone: 'rose', run: r => scApi.removeDeal(d.id, r) }),
};

const billsOf = stages => new Set(stages.flatMap(t => (t.billing?.bills || []).map(b => b.id))).size;

// C2: one deal of one contractor at one site, with all its stages (each a Subcontract on one Work, any pay mix).
export const DealCard = ({ deal, stages, siblings, money, manage, canBill, onAddStage, onEditDeal, onBill, onOpenEntry, onLedger, cardProps }) => {
  const [ask, setAsk] = useState(null);
  const [open, setOpen] = useState(false);
  const done = deal.entries || {};
  const box = ask && ASK[ask](deal);
  const worth = stages.reduce((s, t) => s + (t.worth?.total || 0), 0);
  return (
    <section className={`space-y-3 rounded-2xl border-2 bg-white/80 p-4 backdrop-blur-sm ${deal.status === 'active' ? 'border-amber-200' : 'border-slate-200 opacity-80'}`} data-testid={`sc-deal-${deal.id}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-lg font-black text-slate-900" data-testid={`sc-deal-name-${deal.id}`}><Layers className="h-4 w-4 text-amber-600" />{deal.name}
            {deal.kind === 'auto' && <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-bold text-rose-800" data-testid={`sc-deal-auto-${deal.id}`}>Bina deal entry se bana · theek kariye</span>}
            {deal.status !== 'active' && <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[11px] font-bold text-slate-600">Band</span>}</p>
          <p className="text-xs text-slate-500" data-testid={`sc-deal-meta-${deal.id}`}>{deal.party_name} · {stages.length} stage{money && worth > 0 ? ` · kimat ${formatCurrency(worth)}` : ''}{money ? ` · ${billsOf(stages)} bill` : ''}{deal.note ? ` · ${deal.note}` : ''}</p>
          {done.rate_list > 0 && <p className="text-xs font-semibold text-rose-800" data-testid={`sc-deal-rate-list-${deal.id}`}>Rate list entries: {done.rate_list}{money ? ` · ${formatCurrency(done.rate_list_amount)}` : ''} (bina stage, contractor ki rate list se)</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          {canBill && money && stages.length > 0 && <Button size="sm" className="bg-emerald-700 text-white hover:bg-emerald-800" onClick={() => onBill(deal)} data-testid={`sc-deal-bill-${deal.id}`}><Receipt className="mr-1 h-3.5 w-3.5" />Deal ka bill</Button>}
          {money && <Button size="sm" variant="outline" onClick={() => onLedger(deal)} data-testid={`sc-deal-ledger-${deal.id}`}><BookOpen className="mr-1 h-3.5 w-3.5" />Ledger</Button>}
          {done.count > 0 && <Button size="sm" variant="outline" onClick={() => setOpen(o => !o)} aria-expanded={open} data-testid={`sc-deal-entries-btn-${deal.id}`}>
            <ListChecks className="mr-1 h-3.5 w-3.5" />Entries ({done.count})<ChevronDown className={`ml-1 h-3.5 w-3.5 transition-transform ${open ? 'rotate-180' : ''}`} /></Button>}
          {manage && deal.status === 'active' && <Button size="sm" className="bg-amber-600 text-white hover:bg-amber-700" onClick={() => onAddStage(deal)} data-testid={`sc-deal-add-stage-${deal.id}`}><Plus className="mr-1 h-3.5 w-3.5" />Stage jodo</Button>}
          {manage && <>
            <Button size="sm" variant="outline" onClick={() => onEditDeal(deal)} data-testid={`sc-deal-edit-${deal.id}`}><Pencil className="mr-1 h-3.5 w-3.5" />Badlo</Button>
            <Button size="sm" variant="outline" onClick={() => setAsk('status')} data-testid={`sc-deal-toggle-${deal.id}`}>{deal.status === 'active' ? 'Band' : 'Chalu'}</Button>
            {!stages.length && !done.count && <Button size="sm" variant="outline" className="text-rose-700" onClick={() => setAsk('delete')} data-testid={`sc-deal-delete-${deal.id}`}>Delete</Button>}
          </>}
        </div>
      </div>
      {box && <ReasonBox {...box} testId={`sc-deal-ask-${deal.id}`} onClose={() => setAsk(null)} onDone={() => { setAsk(null); cardProps.onChanged(); }} />}
      {open && <DealEntries deal={deal} siblings={siblings} money={money} manage={manage} onOpenEntry={onOpenEntry} onChanged={cardProps.onChanged} />}
      {stages.length ? <div className="grid gap-3 xl:grid-cols-2">{stages.map(t => <ThekaCard key={t.id} theka={deal.status === 'active' ? t : { ...t, deal_closed: true }} money={money} manage={manage} stage {...cardProps} />)}</div>
        : !done.rate_list && <p className="rounded-xl border border-dashed border-slate-300 px-3 py-4 text-center text-xs text-slate-500" data-testid={`sc-deal-empty-${deal.id}`}>Is deal me abhi koi stage nahi. "Stage jodo" se Work chuniye aur uska tareeka (Fixed / Kaam rate / Haazri rate, koi bhi mix) bhariye.</p>}
    </section>
  );
};
