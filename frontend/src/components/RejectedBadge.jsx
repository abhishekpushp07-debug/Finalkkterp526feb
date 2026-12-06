import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { XCircle } from 'lucide-react';
import { rejectedAPI } from '../services/api';

// One answer per minute for every badge on screen: the last 30 days (IST) of final Rejected entries, own sites only.
let cache = { at: 0, promise: null };
const loadRejectedCounts = () => {
  if (!cache.promise || Date.now() - cache.at > 60000) {
    const promise = rejectedAPI.counts().then(r => r.data).catch(() => { cache = { at: 0, promise: null }; return null; });
    cache = { at: Date.now(), promise };
  }
  return cache.promise;
};

const useRejectedCounts = () => {
  const [data, setData] = useState(null);
  useEffect(() => { let live = true; loadRejectedCounts().then(d => live && setData(d)); return () => { live = false; }; }, []);
  return data;
};

// Module list pages that open straight on their Rejected entries of these 30 days.
export const REJECTED_LIST_ROUTES = { bills: '/bills', payments: '/payments', challans: '/challans', expenses: '/expenses', govt_receipts: '/receipts' };

const day = d => new Date(`${d}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
const tip = data => `${day(data.from)} – ${day(data.to)}: final Rejected entries, kisi total mein nahi gine`;
const pill = { display: 'inline-flex', alignItems: 'center', gap: 3, border: 'none', borderRadius: 999, fontWeight: 800, cursor: 'pointer',
  background: 'rgba(225,29,72,0.09)', color: '#be123c', transition: 'background-color .15s ease' };

/** Filters a list page's own state: ?checked_status=rejected&from_date=..&to_date=.. (from the Checking page chips). */
export const rejectedFromUrl = () => {
  const q = new URLSearchParams(window.location.search);
  return q.get('checked_status') === 'rejected'
    ? { checked_status: 'rejected', from_date: q.get('from_date') || '', to_date: q.get('to_date') || '' } : {};
};

export const RejectedBadge = ({ module, onShow }) => {
  const data = useRejectedCounts();
  const row = data?.modules?.find(m => m.key === module);
  if (!row?.count) return null;
  return (
    <button type="button" data-testid={`rejected-badge-${module}`} title={tip(data)} onClick={() => onShow?.(data.from, data.to)}
      style={{ ...pill, fontSize: 9, padding: '1px 7px', marginLeft: 6, verticalAlign: 'middle' }}>
      <XCircle style={{ width: 9, height: 9 }} />{row.count} Rejected · 30 din
    </button>
  );
};

export const RejectedStrip = () => {
  const data = useRejectedCounts();
  const navigate = useNavigate();
  const rows = (data?.modules || []).filter(m => m.count);
  if (!rows.length) return null;
  const open = m => navigate(`${REJECTED_LIST_ROUTES[m.key]}?checked_status=rejected&from_date=${data.from}&to_date=${data.to}`);
  return (
    <div data-testid="rejected-strip" title={tip(data)}
      style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 6, padding: '10px 14px', background: '#fff', borderRadius: 14, border: '1px solid #fecdd3' }}>
      <span style={{ fontSize: 11, fontWeight: 800, color: '#9f1239' }}>Pichhle 30 din mein Rejected (kisi total mein nahi):</span>
      {rows.map(m => (
        <button key={m.key} type="button" data-testid={`rejected-strip-${m.key}`} disabled={!REJECTED_LIST_ROUTES[m.key]}
          onClick={() => REJECTED_LIST_ROUTES[m.key] && open(m)}
          style={{ ...pill, fontSize: 11, padding: '3px 10px', cursor: REJECTED_LIST_ROUTES[m.key] ? 'pointer' : 'default' }}>
          {m.label} <span data-testid={`rejected-strip-count-${m.key}`}>{m.count}</span>
        </button>
      ))}
    </div>
  );
};
