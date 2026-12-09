// Plan 10 Dec pocket 4: overdue jama — the Dashboard card (opens the Jama Book) and the party page line. Sirf jaankari, kisi jod mein nahi.
import React, { useCallback, useEffect, useState } from 'react';
import { ArrowRight, CalendarX2, RotateCw } from 'lucide-react';
import axios from '../../services/managedAxios';
import { formatCurrency } from '../../services/api';

const useOverdue = params => {
  const [state, setState] = useState({ data: null, failed: false });
  const [turn, setTurn] = useState(0);
  const key = JSON.stringify(params);
  useEffect(() => {
    if (key === 'null') return undefined;
    let live = true;
    setState(s => ({ ...s, failed: false }));
    axios.get('/api/deposits/overdue', { params: JSON.parse(key), _cancelGroup: 'jama-overdue' })
      .then(r => live && setState({ data: r.data, failed: false }))
      .catch(e => live && e?.code !== 'ERR_CANCELED' && setState({ data: null, failed: true }));   // R-BUG-188: a failed read says so
    return () => { live = false; };
  }, [key, turn]);
  return { ...state, retry: useCallback(() => setTurn(n => n + 1), []) };
};

const Failed = ({ retry, testId, style, className }) => (
  <div role="alert" className={className} style={style} data-testid={`${testId}-failed`}>
    <span>Overdue jama ki jaankari load nahi hui.</span>
    <button type="button" onClick={retry} data-testid={`${testId}-retry`}
      className="ml-2 inline-flex items-center gap-1 rounded-full border border-rose-300 bg-white px-2.5 py-0.5 text-xs font-bold text-rose-800 transition-colors hover:bg-rose-50">
      <RotateCw className="h-3 w-3" />Dobara dekhein
    </button>
  </div>
);

export const JamaOverdueCard = ({ tk, siteIds, navigate }) => {
  const { data, failed, retry } = useOverdue(siteIds.length ? { site_ids: siteIds.join(',') } : {});
  if (failed) return <Failed retry={retry} testId="home-jama-overdue" style={{ padding: '12px 18px', borderRadius: 20, fontSize: 13, color: '#9f1239', border: '1px solid rgba(225,29,72,0.28)', background: tk.surface }} />;
  if (!data?.count) return null;
  const where = siteIds.length ? `&sites=${encodeURIComponent(siteIds.join(','))}` : '';   // R-BUG-179: the Jama Book opens on the same sites
  return (
    <button type="button" onClick={() => navigate(`/company-report?drill=jama_outstanding${where}`)} data-testid="home-jama-overdue-card" className="sp-rise sp-press"
      style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', width: '100%', textAlign: 'left', padding: '14px 18px', borderRadius: 20, cursor: 'pointer',
        background: `linear-gradient(100deg, rgba(225,29,72,${tk.mode === 'dark' ? 0.16 : 0.08}), rgba(225,29,72,0) 70%), ${tk.surface}`, border: '1px solid rgba(225,29,72,0.28)' }}>
      <CalendarX2 style={{ width: 18, height: 18, color: '#be123c', flexShrink: 0 }} />
      <span style={{ flex: 1, minWidth: 200, fontSize: 13, color: tk.textSoft }} data-testid="home-jama-overdue-text">
        <strong style={{ color: tk.text }} data-testid="home-jama-overdue-count">{data.count} jama overdue</strong> · kul <strong style={{ color: tk.text }} data-testid="home-jama-overdue-total">{formatCurrency(data.amount)}</strong>
        {' '}· sabse purana {data.oldest_days} din (sirf jaankari, kharcha nahi badalta)
        <span style={{ display: 'flex', flexWrap: 'wrap', gap: '4px 12px', marginTop: 4, fontSize: 12 }} data-testid="home-jama-overdue-rows">
          {data.rows.slice(0, 6).map((r, i) => (   // R-BUG-196: each overdue jama with its own remaining amount
            <span key={`${r.reference}-${i}`} data-testid={`home-jama-overdue-row-${i}`}>{r.reference} · baaki <strong style={{ color: tk.text }}>{formatCurrency(r.amount)}</strong> · {r.due_text}</span>
          ))}
          {data.rows.length > 6 && <span data-testid="home-jama-overdue-more">+{data.rows.length - 6} aur (Jama Book me)</span>}
        </span>
      </span>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, fontWeight: 700, color: '#be123c', whiteSpace: 'nowrap' }}>Jama Book<ArrowRight style={{ width: 13, height: 13 }} /></span>
    </button>
  );
};

export const PartyJamaOverdue = ({ partyId }) => {
  const { data, failed, retry } = useOverdue(partyId ? { party_id: partyId } : null);
  if (!partyId) return null;
  if (failed) return <Failed retry={retry} testId="party-jama-overdue" className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-900" />;
  if (!data?.count) return null;
  return (
    <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-900" data-testid="party-jama-overdue">
      <b data-testid="party-jama-overdue-count">{data.count} jama overdue</b> · {formatCurrency(data.amount)} · sabse purana {data.oldest_days} din
      <ul className="mt-1 space-y-0.5 text-[11px] text-rose-800" data-testid="party-jama-overdue-list">
        {data.rows.map((r, i) => (   // R-BUG-180: every overdue jama with its own remaining amount
          <li key={`${r.reference}-${i}`} data-testid={`party-jama-overdue-row-${i}`}>{r.reference} ({r.kind}) · baaki <b>{formatCurrency(r.amount)}</b> · {r.due_text}</li>
        ))}
      </ul>
    </div>
  );
};
