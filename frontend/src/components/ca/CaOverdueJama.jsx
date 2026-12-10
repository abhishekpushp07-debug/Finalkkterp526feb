// Plan 10 Dec (R-BUG-198): the overdue jama of the sites shared with this CA link. Sirf jaankari, kisi jod mein nahi.
import React, { useCallback, useEffect, useState } from 'react';
import { CalendarX2, RotateCw } from 'lucide-react';
import { fmt } from '../universal/bookFormat';

export const CaOverdueJama = ({ source }) => {
  const [state, setState] = useState({ data: null, failed: false });
  const load = useCallback(() => {
    setState(s => ({ ...s, failed: false }));
    source.overdueJama().then(data => setState({ data, failed: false })).catch(() => setState({ data: null, failed: true }));
  }, [source]);
  useEffect(() => { load(); }, [load]);
  const { data, failed } = state;
  if (failed) return (
    <p role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-900" data-testid="ca-overdue-jama-failed">
      Overdue jama ki jaankari load nahi hui.
      <button type="button" onClick={load} data-testid="ca-overdue-jama-retry" className="ml-2 inline-flex items-center gap-1 rounded-full border border-rose-300 bg-white px-2.5 py-0.5 font-bold">
        <RotateCw className="h-3 w-3" />Dobara dekhein
      </button>
    </p>
  );
  if (!data?.count) return null;
  return (
    <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-900" data-testid="ca-overdue-jama">
      <p className="flex items-center gap-1.5"><CalendarX2 className="h-4 w-4" />
        <b data-testid="ca-overdue-jama-count">{data.count} jama overdue</b> · kul <b data-testid="ca-overdue-jama-total">{fmt(data.amount, 'rupee')}</b> · sabse purana {data.oldest_days} din (sirf jaankari)
      </p>
      {data.amounts_upto && data.amounts_upto !== data.as_of && <p className="mt-0.5 text-[11px] text-rose-700" data-testid="ca-overdue-jama-upto">Rakam {data.amounts_upto} tak (share kiya period) · overdue aaj {data.as_of} ke hisaab se</p>}
      <ul className="mt-1.5 space-y-0.5 text-[11px] text-rose-800" data-testid="ca-overdue-jama-list">
        {data.rows.map((r, i) => (
          <li key={`${r.reference}-${i}`} data-testid={`ca-overdue-jama-row-${i}`}>{r.reference} ({r.kind}) · baaki <b>{fmt(r.amount, 'rupee')}</b> · {r.due_text}</li>
        ))}
      </ul>
    </div>
  );
};
