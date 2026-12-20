// Home "Recent activity": each line opens that challan, bill or payment (the same page its own list opens).
import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Clock, CreditCard, FileText, Receipt } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { formatCurrency } from '../../services/api';
import { canVisitPage } from '../../services/pagePolicies';
import { ACCENT, FONT_SANS } from './homeTheme';
import { Panel, PanelTitle } from './HomeKit';
import './homeLinks.css';

const ACTIVITY = { bill: [Receipt, ACCENT.ember], payment: [CreditCard, ACCENT.emerald], challan: [FileText, ACCENT.teal] };
const LIST = { challan: '/challans', bill: '/bills', payment: '/payments' };

const Line = ({ tk, a, i, href }) => {
  const [Icon, [hex, rgb]] = ACTIVITY[a.type] || ACTIVITY.challan;
  const style = { '--tint': rgb, display: 'flex', alignItems: 'center', gap: 12, padding: '11px 6px', borderTop: i ? `1px solid ${tk.border}` : 'none', fontFamily: FONT_SANS, textDecoration: 'none', borderRadius: 12 };
  const body = <>
    <span style={{ width: 30, height: 30, borderRadius: 10, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', background: `rgba(${rgb},0.13)` }}>
      <Icon style={{ width: 13, height: 13, color: hex }} /></span>
    <p style={{ flex: 1, minWidth: 0, margin: 0, fontSize: 13, fontWeight: 600, color: tk.text, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{a.title}</p>
    <span style={{ fontSize: 13, fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: a.amount < 0 ? ACCENT.ember[0] : tk.textSoft, whiteSpace: 'nowrap' }}>{a.amount ? formatCurrency(a.amount) : a.status}</span>
    {href && <ArrowUpRight className="hl-arrow" style={{ width: 14, height: 14, color: hex, flexShrink: 0 }} />}
  </>;
  return href
    ? <Link to={href} data-testid={`recent-activity-${i}`} className="hl-row" title="Yeh entry kholo" style={style}>{body}</Link>
    : <div data-testid={`recent-activity-${i}`} style={style}>{body}</div>;
};

export const RecentActivity = ({ tk, activities }) => {
  const { user } = useAuth();
  const hrefOf = a => (LIST[a.type] && a.id && canVisitPage(user, LIST[a.type]) ? `${LIST[a.type]}/${a.id}` : null);
  return <Panel tk={tk} style={{ padding: 18 }} testId="recent-activity">
    <PanelTitle tk={tk} color={ACCENT.royal[0]} right={activities.length > 0 && <span style={{ fontFamily: FONT_SANS, fontSize: 11, color: tk.faint }}>{activities.length} latest</span>}>Recent activity</PanelTitle>
    {activities.length === 0 ? <div style={{ textAlign: 'center', padding: '32px 0' }}>
      <Clock style={{ width: 32, height: 32, color: tk.faint, margin: '0 auto 8px' }} />
      <p style={{ color: tk.muted, fontSize: 12, fontFamily: FONT_SANS }}>No recent activity</p></div>
      : <div style={{ display: 'flex', flexDirection: 'column' }}>{activities.map((a, i) => <Line key={a.id || i} tk={tk} a={a} i={i} href={hrefOf(a)} />)}</div>}
  </Panel>;
};
