// Home "Top parties by billing": each card opens that party's ledger for the same dates and sites the figures were read for.
import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { formatCurrency } from '../../services/api';
import { canVisitPage } from '../../services/pagePolicies';
import { Panel, PanelTitle } from './HomeKit';
import { ACCENT, FONT_SANS } from './homeTheme';
import './homeLinks.css';

const TOP = [ACCENT.teal, ACCENT.royal, ACCENT.violet, ACCENT.amber, ACCENT.ember, ACCENT.emerald];

const ledgerHref = (party, period, sites) => {
  const query = new URLSearchParams({ party: party.id, name: party.name, to: period?.to || '' });
  if (period?.from) query.set('from', period.from);
  if (sites?.length) query.set('site', sites.join(','));
  return `/ledgers?${query.toString()}`;
};

const PartyCard = ({ tk, p, i, href }) => {
  const [hex, rgb] = TOP[i % TOP.length];
  const style = { '--tint': rgb, background: `linear-gradient(140deg, rgba(${rgb},0.14), rgba(${rgb},0) 60%), ${tk.inset}`, borderRadius: 16, padding: '14px 16px',
    border: `1px solid ${tk.border}`, fontFamily: FONT_SANS, minWidth: 0, textDecoration: 'none', display: 'block' };
  const body = <>
    <p style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, fontWeight: 700, color: tk.textSoft, margin: '0 0 6px' }}>
      <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{p.name}</span>
      {href && <ArrowUpRight className="hl-arrow" style={{ width: 14, height: 14, color: hex }} />}</p>
    <p style={{ fontSize: 18, fontWeight: 800, color: tk.text, margin: '0 0 2px', letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums' }}>{formatCurrency(p.amount)}</p>
    <p style={{ fontSize: 10, color: hex, margin: 0, fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase' }}>{p.bills} bills</p>
  </>;
  return href
    ? <Link to={href} data-testid={`top-party-${i}`} className="hl-card" title="Is party ki ledger kholo" style={style}>{body}</Link>
    : <div data-testid={`top-party-${i}`} style={style}>{body}</div>;
};

export const TopParties = ({ tk, parties, period, sites }) => {
  const { user } = useAuth();
  const canLedger = canVisitPage(user, '/ledgers');
  return <Panel tk={tk}>
    <div style={{ padding: '20px' }} data-testid="top-parties">
      <PanelTitle tk={tk} color={ACCENT.teal[0]}>Top parties by billing</PanelTitle>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 10 }}>
        {parties.map((p, i) => <PartyCard key={p.id || i} tk={tk} p={p} i={i} href={canLedger && p.id ? ledgerHref(p, period, sites) : null} />)}
      </div>
    </div>
  </Panel>;
};
