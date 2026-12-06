import React from 'react';
import { Link } from 'react-router-dom';
import { Check, PencilLine, Trash2 } from 'lucide-react';
import { entryLink, historyLink } from '../tracking/entryLinks';
import { whenText } from '../drive/driveFormat';

const money = v => (typeof v === 'number' ? `₹${v.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : null);
const words = key => key.replace(/[._]/g, ' ');
const linkOf = a => (a.module === 'uploaded_files' ? '/drive?tab=history' : entryLink(a.module, a.record_id, a.parent_id));

// One red alert: which checked entry, who changed or removed it, and exactly what changed.
export const AlertCard = ({ alert, busy, onSeen }) => {
  const removed = alert.change === 'removed';
  const link = linkOf(alert);
  const oldAmount = money(alert.amount_old);
  const newAmount = money(alert.amount_new);
  return (
    <article data-testid={`owner-alert-${alert.id}`} data-seen={alert.seen}
      className={`overflow-hidden rounded-2xl border bg-white ${alert.seen ? 'border-slate-200' : 'border-red-300 shadow-sm shadow-red-100'}`}>
      <div className={`flex flex-wrap items-start gap-3 px-5 py-4 ${alert.seen ? '' : 'bg-red-50/70'}`}>
        <span className={`mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${alert.seen ? 'bg-slate-100 text-slate-500' : 'bg-red-600 text-white'}`}>
          {removed ? <Trash2 className="h-5 w-5" /> : <PencilLine className="h-5 w-5" />}
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-base font-black text-slate-950" data-testid={`owner-alert-title-${alert.id}`}>
            {alert.label}{alert.number ? ` ${alert.number}` : ''}{alert.name ? ` · ${alert.name}` : ''}
          </p>
          <p className="mt-0.5 text-sm text-slate-700" data-testid={`owner-alert-who-${alert.id}`}>
            <b className="text-red-700">{alert.user_name || 'Kisi ne'}</b> ne check ho chuki entry {removed ? 'hata di' : 'badal di'} · {whenText(alert.created_at)}
          </p>
          <p className="mt-0.5 text-xs text-slate-500">
            {alert.site_name ? `${alert.site_name} · ` : ''}Pehle check ki thi: {alert.checked_by_name || '—'}{alert.checked_at ? ` (${whenText(alert.checked_at)})` : ''}
            {oldAmount && (newAmount && newAmount !== oldAmount ? ` · Rakam ${oldAmount} se ${newAmount}` : ` · Rakam ${oldAmount}`)}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {link && <Link to={link} data-testid={`owner-alert-entry-${alert.id}`} className="tap-32 rounded-full border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50">Entry kholiye</Link>}
          <Link to={historyLink(alert.module, alert.record_id)} data-testid={`owner-alert-history-${alert.id}`} className="tap-32 rounded-full border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50">History</Link>
          {alert.seen
            ? <span className="flex items-center gap-1 rounded-full bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-600" data-testid={`owner-alert-seen-${alert.id}`}><Check className="h-3.5 w-3.5" />Dekh liya{alert.seen_by_name ? ` · ${alert.seen_by_name}` : ''}</span>
            : <button type="button" disabled={busy} onClick={() => onSeen(alert.id)} data-testid={`owner-alert-mark-${alert.id}`} className="rounded-full bg-slate-950 px-3 py-1.5 text-xs font-bold text-white transition-colors hover:bg-slate-800 disabled:opacity-50">Dekh liya</button>}
        </div>
      </div>
      {alert.changes?.length > 0 && (
        <div className="overflow-x-auto border-t border-slate-100" data-testid={`owner-alert-changes-${alert.id}`}>
          <table className="w-full min-w-[420px] text-sm">
            <thead><tr className="bg-slate-50 text-left text-[11px] font-bold uppercase tracking-wider text-slate-500"><th className="px-5 py-2">Kya badla</th><th className="px-3 py-2">Pehle</th><th className="px-3 py-2">Ab</th></tr></thead>
            <tbody>
              {alert.changes.map(c => (
                <tr key={c.field} className="border-t border-slate-100">
                  <td className="px-5 py-2 font-semibold capitalize text-slate-800">{words(c.field)}</td>
                  <td className="break-words px-3 py-2 text-slate-500 line-through">{c.old}</td>
                  <td className="break-words px-3 py-2 font-semibold text-red-700">{c.new}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {alert.more_changes > 0 && <p className="px-5 py-2 text-xs text-slate-500">aur {alert.more_changes} badlaav · History me poore dikhenge</p>}
        </div>
      )}
    </article>
  );
};
