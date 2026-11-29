import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { AlertTriangle, ArrowRight, CheckCircle2 } from 'lucide-react';
import { ACCENT, FONT_SANS } from './homeTheme';
import { DotPill } from './HomeKit';
import { insightApi, today } from '../insights/InsightKit';
import { qty } from '../reports/reportFormat';

const need = r => (r.deficit > 0 ? `order ${qty(r.deficit, r.unit)}` : r.quantity < 0 ? 'negative' : 'out of stock');

// Steady Home: until the stock answer comes, its place is held at the card's last height on this screen size (first time: one line).
const heightKey = () => `sp-low-stock-h-${window.innerWidth < 768 ? 'phone' : 'wide'}`;
const lastHeight = () => { try { return Number(localStorage.getItem(heightKey())) || (window.innerWidth < 768 ? 93 : 59); } catch { return 59; } };
const keepHeight = h => { try { localStorage.setItem(heightKey(), String(h)); } catch { /* private mode: hold the default */ } };
const shine = (tk, width, height) => ({ display: 'block', width, height, borderRadius: 999, backgroundSize: '200% 100%', animation: 'spShimmer 1.6s linear infinite',
  backgroundImage: `linear-gradient(90deg, ${tk.inset} 25%, ${tk.border} 50%, ${tk.inset} 75%)` });
const Holder = ({ tk }) => <div data-testid="home-low-stock-loading" aria-hidden="true" style={{ height: lastHeight(), boxSizing: 'border-box', display: 'flex', alignItems: 'center',
  gap: 14, padding: '0 18px', borderRadius: 20, border: `1px solid ${tk.border}`, background: tk.surface }}><span style={shine(tk, 110, 22)} /><span style={shine(tk, '38%', 12)} /></div>;

// Home: one tap from "something is running low" to the order list (same N03 rule and scope as the report).
export const LowStockAlertCard = ({ tk, siteIds, navigate }) => {
  const [rows, setRows] = useState(null);
  const card = useRef(null);
  useLayoutEffect(() => { if (card.current) keepHeight(card.current.offsetHeight); }, [rows]);
  useEffect(() => {
    let live = true;
    const params = { date_to: today(), card: true, ...(siteIds.length ? { sites: siteIds.join(',') } : {}) };
    insightApi.get('/api/inventory-reports/low-stock', { params }).then(r => live && setRows(r.data.sections.breakdown)).catch(() => live && setRows(false));
    return () => { live = false; };
  }, [siteIds]);
  if (rows === null) return <Holder tk={tk} />;
  if (!rows) return null;
  const alert = rows.length > 0;
  const [hex, rgb] = alert ? ACCENT.ember : ACCENT.emerald;
  const sites = new Set(rows.map(r => r.site_id)).size;
  const top = [...rows].sort((a, b) => b.deficit - a.deficit).slice(0, 3);
  return <button ref={card} type="button" onClick={() => navigate('/insights/low-stock')} data-testid="home-low-stock-card" className="sp-rise sp-press"
    style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', width: '100%', textAlign: 'left', padding: '14px 18px', borderRadius: 20, cursor: 'pointer', fontFamily: FONT_SANS,
      background: `linear-gradient(100deg, rgba(${rgb},${tk.mode === 'dark' ? 0.16 : 0.1}), rgba(${rgb},0) 70%), ${tk.surface}`, border: `1px solid rgba(${rgb},0.32)` }}>
    {alert ? <AlertTriangle style={{ width: 18, height: 18, color: hex, flexShrink: 0 }} /> : <CheckCircle2 style={{ width: 18, height: 18, color: hex, flexShrink: 0 }} />}
    <DotPill color={hex} tk={tk}>{alert ? 'Low stock' : 'Stock healthy'}</DotPill>
    <span style={{ flex: 1, minWidth: 200, fontSize: 13, color: tk.textSoft }} data-testid="home-low-stock-text">
      {alert ? <><strong style={{ color: tk.text }}>{rows.length} item{rows.length === 1 ? '' : 's'}</strong> need{rows.length === 1 ? 's' : ''} ordering at <strong style={{ color: tk.text }}>{sites} site{sites === 1 ? '' : 's'}</strong>
        <span style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 8 }}>{top.map((r, i) => <span key={`${r.site_id}|${r.item_id}|${r.unit}`} data-testid={`home-low-stock-chip-${i}`}
          style={{ padding: '3px 10px', borderRadius: 999, background: tk.inset, border: `1px solid ${tk.border}`, fontSize: 11, color: tk.text, maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {r.item} · {r.site} · {need(r)}</span>)}</span></> : 'Every item is above its reorder level.'}
    </span>
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 12, fontWeight: 700, color: hex, whiteSpace: 'nowrap' }}>{alert ? 'See order list' : 'Open'}<ArrowRight style={{ width: 13, height: 13 }} /></span>
  </button>;
};
