import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Pencil, Receipt } from 'lucide-react';
import { formatCurrency, formatDate } from '../../../services/api';
import { useAuth } from '../../../context/AuthContext';
import { Button } from '../../ui/button';
import { today } from './scKit';
import { RetentionReleaseDialog } from './RetentionReleaseDialog';

const Fixed = ({ fixed }) => (
  <p className="text-[11px] text-slate-600" data-testid="sc-fixed-billed">Fixed bill: <b>{formatCurrency(fixed.billed)}</b> / {formatCurrency(fixed.amount)}
    {fixed.milestones.map(m => <span key={m.id} className={`ml-1.5 rounded px-1 ${m.left <= 0 ? 'bg-emerald-100 text-emerald-800' : m.billed > 0 ? 'bg-amber-100 text-amber-800' : 'bg-slate-100'}`}>{m.name} {m.left <= 0 ? 'poora' : m.billed > 0 ? `baaki ${formatCurrency(m.left)}` : 'baaki'}</span>)}
    {fixed.kist.total > 0 && <span className="ml-1.5 rounded bg-slate-100 px-1">Kist baaki {formatCurrency(fixed.kist.left)}</span>}</p>
);

const BillRow = ({ b, canEdit, canRelease, onEdit, onRelease }) => {
  const due = b.release_on && b.release_on <= today() && b.retention_held > 0;
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-slate-100 py-1.5 text-xs last:border-0" data-testid={`sc-bill-${b.id}`}>
      <Link to={`/bills/${b.id}`} className="font-bold text-teal-700 hover:underline" data-testid={`sc-bill-link-${b.id}`}>{b.bill_no}</Link>
      <span className="text-slate-500">{formatDate(b.bill_date)} · {b.checked_status === 'checked' ? 'Checked' : 'Checking baaki'}</span>
      <span className="ml-auto font-semibold tabular-nums">{formatCurrency(b.shared ? b.share : b.grand_total)}{b.shared && <span className="font-normal text-slate-500"> (is Work ka; bill {formatCurrency(b.grand_total)})</span>}</span>
      {b.retention_amount > 0 && <span className={`w-full rounded px-1.5 py-0.5 ${due ? 'bg-rose-100 text-rose-800' : 'bg-violet-100 text-violet-800'}`} data-testid={`sc-bill-retention-${b.id}`}>
        Retention roka {formatCurrency(b.retention_held)}{b.retention_held < b.retention_amount ? ` (${formatCurrency(b.retention_amount - b.retention_held)} chhoota)` : ''}{b.release_on ? ` · chhootne ki tareekh ${formatDate(b.release_on)}${due ? ' · chhootne layak' : ''}` : ''}</span>}
      <span className="flex gap-1.5">
        {canEdit && <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => onEdit(b)} data-testid={`sc-bill-edit-${b.id}`}><Pencil className="mr-1 h-3 w-3" />Bill badlo</Button>}
        {canRelease && b.retention_held > 0 && <Button size="sm" variant="outline" className="h-7 px-2 text-xs text-violet-800" onClick={() => onRelease(b)} data-testid={`sc-bill-release-${b.id}`}><ArrowUpRight className="mr-1 h-3 w-3" />Retention chhodo</Button>}
      </span>
    </div>
  );
};

// Money view on a theka card: Fixed billed / left, its bills with retention held, "Bill banao" / "Bill badlo" / "Retention chhodo".
export const ThekaBills = ({ theka, canBill, onBill, onChanged }) => {
  const { hasPermission } = useAuth();
  const [release, setRelease] = useState(null);
  const [all, setAll] = useState(false);
  const b = theka.billing;
  if (!b) return null;
  const held = b.bills.reduce((s, x) => s + (x.retention_held || 0), 0);
  return (
    <div className="space-y-1.5 rounded-lg border border-emerald-100 bg-emerald-50/40 px-3 py-2" data-testid={`sc-bills-${theka.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-[11px] font-extrabold uppercase tracking-wider text-emerald-800">Bills{held > 0 && <span className="ml-2 normal-case tracking-normal text-violet-800" data-testid={`sc-held-${theka.id}`}>· retention roka {formatCurrency(held)}</span>}</p>
        {canBill && <Button size="sm" className="h-7 bg-emerald-700 px-2 text-xs text-white hover:bg-emerald-800" onClick={() => onBill(theka)} data-testid={`sc-theka-bill-${theka.id}`}><Receipt className="mr-1 h-3 w-3" />Bill banao</Button>}
      </div>
      {b.fixed && <Fixed fixed={b.fixed} />}
      {b.bills.length > 3 && <button type="button" className="text-[11px] font-semibold text-emerald-800 hover:underline" onClick={() => setAll(!all)} data-testid={`sc-bills-all-${theka.id}`}>{all ? 'Sirf naye 3 bills dikhao' : `Sab ${b.bills.length} bills dikhao`}</button>}
      {b.bills.length ? (all ? b.bills : b.bills.slice(-3)).map(x => <BillRow key={x.id} b={x} canEdit={hasPermission('bill_edit')} canRelease={hasPermission('bill_edit')} onEdit={bill => onBill(theka, bill.id)} onRelease={setRelease} />)
        : <p className="text-[11px] text-slate-500">Abhi koi bill nahi.</p>}
      <RetentionReleaseDialog bill={release} onClose={() => setRelease(null)} onDone={() => { setRelease(null); onChanged(); }} />
    </div>
  );
};
