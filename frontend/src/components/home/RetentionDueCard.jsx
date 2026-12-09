import React, { useEffect, useState } from 'react';
import { ArrowRight, Hourglass } from 'lucide-react';
import axios from '../../services/managedAxios';
import { formatCurrency } from '../../services/api';
import { ACCENT, FONT_SANS } from './homeTheme';
import { DotPill } from './HomeKit';

// Home: Govt retention whose return date has passed and is still not back. Shows only when there is some.
export const RetentionDueCard = ({ tk, siteIds, navigate }) => {
  const [due, setDue] = useState(null);
  useEffect(() => {
    let live = true;
    const params = siteIds.length ? { site_ids: siteIds.join(',') } : {};
    axios.get('/api/outstanding/retention-due', { params, _cancelGroup: 'home-retention-due' }).then(r => live && setDue(r.data)).catch(() => live && setDue(null));
    return () => { live = false; };
  }, [siteIds]);
  const held = due?.te_held?.bills ? due.te_held : null;   // owner 9 Dec: Time Extension rok, its own line
  if (!due?.bills && !held) return null;
  const [hex, rgb] = ACCENT.ember;
  return <button type="button" onClick={() => navigate('/outstanding/receivables')} data-testid="home-retention-due-card" className="sp-rise sp-press"
    style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', width: '100%', textAlign: 'left', padding: '14px 18px', borderRadius: 20, cursor: 'pointer', fontFamily: FONT_SANS,
      background: `linear-gradient(100deg, rgba(${rgb},${tk.mode === 'dark' ? 0.16 : 0.1}), rgba(${rgb},0) 70%), ${tk.surface}`, border: `1px solid rgba(${rgb},0.32)` }}>
    <Hourglass style={{ width: 18, height: 18, color: hex, flexShrink: 0 }} />
    <DotPill color={hex} tk={tk}>Retention due</DotPill>
    <span style={{ flex: 1, minWidth: 200, fontSize: 13, color: tk.textSoft }} data-testid="home-retention-due-text">
      {due.bills > 0 && <><strong style={{ color: tk.text }} data-testid="home-retention-due-total">{formatCurrency(due.total)}</strong> retention is due and not back yet
      ({due.bills} RA bill{due.bills === 1 ? '' : 's'}, {due.sites.length} site{due.sites.length === 1 ? '' : 's'})</>}
      {held && <span style={{ display: 'block', marginTop: due.bills ? 6 : 0 }} data-testid="home-te-held-line">
        Time Extension rok <strong style={{ color: tk.text }} data-testid="home-te-held-total">{formatCurrency(held.total)}</strong> ({held.bills} RA bill{held.bills === 1 ? '' : 's'}) · wapsi: {held.rows[0]?.due_on || 'pata nahi'}{held.bills > 1 ? ' (sabse pehle)' : ''}
      </span>}
      <span style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>{due.sites.slice(0, 3).map((s, i) => <span key={s.site_id || i} data-testid={`home-retention-due-chip-${i}`}
        style={{ padding: '3px 10px', borderRadius: 999, background: tk.inset, border: `1px solid ${tk.border}`, fontSize: 11, color: tk.text, maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
        {s.site} · {formatCurrency(s.amount)}</span>)}</span>
    </span>
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, fontWeight: 700, color: hex, whiteSpace: 'nowrap' }}>Open receivables<ArrowRight style={{ width: 13, height: 13 }} /></span>
  </button>;
};
