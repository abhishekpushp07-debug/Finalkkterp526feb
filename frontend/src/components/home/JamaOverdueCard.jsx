// Plan 10 Dec pocket 4: overdue jama — the Dashboard card (opens the Jama Book) and the party page line. Sirf jaankari, kisi jod mein nahi.
import React, { useEffect, useState } from 'react';
import { ArrowRight, CalendarX2 } from 'lucide-react';
import axios from '../../services/managedAxios';
import { formatCurrency } from '../../services/api';

const useOverdue = params => {
  const [data, setData] = useState(null);
  const key = JSON.stringify(params);
  useEffect(() => {
    if (key === 'null') return undefined;
    let live = true;
    axios.get('/api/deposits/overdue', { params: JSON.parse(key), _cancelGroup: 'jama-overdue' }).then(r => live && setData(r.data)).catch(() => live && setData(null));
    return () => { live = false; };
  }, [key]);
  return data;
};

export const JamaOverdueCard = ({ tk, siteIds, navigate }) => {
  const data = useOverdue(siteIds.length ? { site_ids: siteIds.join(',') } : {});
  if (!data?.count) return null;
  return (
    <button type="button" onClick={() => navigate('/company-report?drill=jama_outstanding')} data-testid="home-jama-overdue-card" className="sp-rise sp-press"
      style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', width: '100%', textAlign: 'left', padding: '14px 18px', borderRadius: 20, cursor: 'pointer',
        background: `linear-gradient(100deg, rgba(225,29,72,${tk.mode === 'dark' ? 0.16 : 0.08}), rgba(225,29,72,0) 70%), ${tk.surface}`, border: '1px solid rgba(225,29,72,0.28)' }}>
      <CalendarX2 style={{ width: 18, height: 18, color: '#be123c', flexShrink: 0 }} />
      <span style={{ flex: 1, minWidth: 200, fontSize: 13, color: tk.textSoft }} data-testid="home-jama-overdue-text">
        <strong style={{ color: tk.text }} data-testid="home-jama-overdue-count">{data.count} jama overdue</strong> · kul <strong style={{ color: tk.text }} data-testid="home-jama-overdue-total">{formatCurrency(data.amount)}</strong>
        {' '}· sabse purana {data.oldest_days} din (sirf jaankari, kharcha nahi badalta)
      </span>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, fontWeight: 700, color: '#be123c', whiteSpace: 'nowrap' }}>Jama Book<ArrowRight style={{ width: 13, height: 13 }} /></span>
    </button>
  );
};

export const PartyJamaOverdue = ({ partyId }) => {
  const data = useOverdue(partyId ? { party_id: partyId } : null);
  if (!partyId || !data?.count) return null;
  return (
    <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-900" data-testid="party-jama-overdue">
      <b data-testid="party-jama-overdue-count">{data.count} jama overdue</b> · {formatCurrency(data.amount)} · sabse purana {data.oldest_days} din
      <span className="mt-1 block text-[11px] text-rose-800">{data.rows.slice(0, 3).map(r => `${r.reference} (${r.kind}) ${r.due_text}`).join(' · ')}</span>
    </div>
  );
};
