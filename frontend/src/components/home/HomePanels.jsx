import React from 'react';
import { AlertCircle, ArrowRight, Clock, CreditCard, FileText, Receipt, X } from 'lucide-react';
import { Input } from '../ui/input';
import { formatCurrency } from '../../services/api';
import { ACCENT, FONT_SANS } from './homeTheme';
import { DotPill, GhostButton, Panel, PanelTitle } from './HomeKit';

export const WIDGETS = [['kpi_cards', 'KPI Cards'], ['monthly_trend', 'Monthly Trend'], ['site_spending', 'Site Spending'],
  ['party_distribution', 'Party Distribution'], ['expense_categories', 'Expense Categories'], ['top_parties', 'Top Parties'],
  ['quick_actions', 'Quick Actions'], ['recent_activity', 'Recent Activity']];
export const RANGES = [['1M', 30], ['3M', 90], ['6M', 180], ['1Y', 365], ['2Y', 730], ['All', 3650]];
export const rangeFrom = days => new Date(Date.now() - days * 86400000).toISOString().slice(0, 10);

export const WidgetSettings = ({ tk, isVisible, onToggle }) => <Panel tk={tk} testId="widget-settings-panel" style={{ padding: 20 }} className="sp-rise">
  <PanelTitle tk={tk}>Toggle dashboard widgets</PanelTitle>
  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))', gap: 8 }}>
    {WIDGETS.map(([key, label]) => {
      const on = isVisible(key);
      return <label key={key} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 14px', borderRadius: 14, cursor: 'pointer',
        border: `1px solid ${on ? 'rgba(44,198,184,0.4)' : tk.border}`, background: on ? 'rgba(44,198,184,0.08)' : tk.inset, transition: 'background-color .25s ease, border-color .25s ease' }}>
        <input type="checkbox" data-testid={`dashboard-widget-${key.replaceAll('_', '-')}`} checked={on} onChange={() => onToggle(key)} style={{ accentColor: ACCENT.teal[0] }} />
        <span style={{ fontFamily: FONT_SANS, fontSize: 12, fontWeight: 600, color: on ? tk.text : tk.muted }}>{label}</span>
      </label>;
    })}
  </div>
</Panel>;

export const AlertBar = ({ tk, unchecked, pendingUsers, canView, navigate }) => {
  const [hex, rgb] = ACCENT.amber;
  return <div data-testid="alert-bar" className="sp-rise" style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', padding: '14px 18px', borderRadius: 20,
    background: `linear-gradient(100deg, rgba(${rgb},${tk.mode === 'dark' ? 0.16 : 0.12}), rgba(${rgb},0) 70%), ${tk.surface}`, border: `1px solid rgba(${rgb},0.32)`, fontFamily: FONT_SANS }}>
    <AlertCircle style={{ width: 18, height: 18, color: hex, flexShrink: 0 }} />
    <DotPill color={hex} tk={tk}>Needs attention</DotPill>
    <p style={{ flex: 1, minWidth: 180, margin: 0, fontSize: 13, color: tk.textSoft }}>
      {unchecked > 0 && <><strong style={{ color: tk.text }}>{unchecked} entries</strong> pending verification. </>}
      {pendingUsers > 0 && <><strong style={{ color: tk.text }}>{pendingUsers} users</strong> awaiting approval.</>}
    </p>
    {canView && <GhostButton tk={tk} active onClick={() => navigate('/checking')} data-testid="view-unchecked-btn">View<ArrowRight style={{ width: 13, height: 13 }} /></GhostButton>}
  </div>;
};

export const QuickActions = ({ tk, actions, navigate }) => <Panel tk={tk} style={{ padding: 18 }}>
  <PanelTitle tk={tk} color={ACCENT.teal[0]}>Quick actions</PanelTitle>
  <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
    {actions.map(({ testId, label, icon: Icon, accent: [hex, rgb], path }) => <button key={testId} type="button" data-testid={testId} onClick={() => navigate(path)}
      className="sp-press sp-qa" style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 12px', borderRadius: 14, border: `1px solid ${tk.border}`,
        background: tk.inset, cursor: 'pointer', textAlign: 'left', fontFamily: FONT_SANS }}>
      <span style={{ width: 34, height: 34, borderRadius: 11, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', background: `rgba(${rgb},0.14)`, border: `1px solid rgba(${rgb},0.3)` }}>
        <Icon style={{ width: 15, height: 15, color: hex }} /></span>
      <span style={{ flex: 1, fontSize: 13, fontWeight: 700, color: tk.text }}>{label}</span>
      <ArrowRight style={{ width: 13, height: 13, color: tk.faint }} />
    </button>)}
  </div>
</Panel>;

const ACTIVITY = { bill: [Receipt, ACCENT.ember], payment: [CreditCard, ACCENT.emerald], challan: [FileText, ACCENT.teal] };

export const RecentActivity = ({ tk, activities }) => <Panel tk={tk} style={{ padding: 18 }} testId="recent-activity">
  <PanelTitle tk={tk} color={ACCENT.royal[0]} right={activities.length > 0 && <span style={{ fontFamily: FONT_SANS, fontSize: 11, color: tk.faint }}>{activities.length} latest</span>}>Recent activity</PanelTitle>
  {activities.length === 0 ? <div style={{ textAlign: 'center', padding: '32px 0' }}>
    <Clock style={{ width: 32, height: 32, color: tk.faint, margin: '0 auto 8px' }} />
    <p style={{ color: tk.muted, fontSize: 12, fontFamily: FONT_SANS }}>No recent activity</p></div>
    : <div style={{ display: 'flex', flexDirection: 'column' }}>{activities.map((a, i) => {
      const [Icon, [hex, rgb]] = ACTIVITY[a.type] || ACTIVITY.challan;
      return <div key={a.id || i} data-testid={`recent-activity-${i}`} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '11px 4px', borderTop: i ? `1px solid ${tk.border}` : 'none', fontFamily: FONT_SANS }}>
        <span style={{ width: 30, height: 30, borderRadius: 10, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', background: `rgba(${rgb},0.13)` }}>
          <Icon style={{ width: 13, height: 13, color: hex }} /></span>
        <p style={{ flex: 1, minWidth: 0, margin: 0, fontSize: 13, fontWeight: 600, color: tk.text, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{a.title}</p>
        <span style={{ fontSize: 13, fontWeight: 700, fontVariantNumeric: 'tabular-nums', color: a.amount < 0 ? ACCENT.ember[0] : tk.textSoft, whiteSpace: 'nowrap' }}>{a.amount ? formatCurrency(a.amount) : a.status}</span>
      </div>;
    })}</div>}
</Panel>;

const Label = ({ tk, children }) => <p style={{ fontFamily: FONT_SANS, fontSize: 10, fontWeight: 700, color: tk.muted, textTransform: 'uppercase', letterSpacing: '0.22em', margin: '0 0 10px' }}>{children}</p>;
const Choice = ({ tk, active, children, ...rest }) => <button type="button" {...rest} className="sp-press" style={{ padding: '6px 12px', borderRadius: 999, fontFamily: FONT_SANS, fontSize: 11, fontWeight: 700, cursor: 'pointer',
  background: active ? tk.chipActiveBg : 'transparent', color: active ? tk.chipActiveText : tk.textSoft, border: `1px solid ${active ? tk.chipActiveBg : tk.border}`, textTransform: 'capitalize' }}>{children}</button>;
const Check = ({ tk, checked, onChange, children }) => <label style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '7px 10px', borderRadius: 10, cursor: 'pointer' }}>
  <input type="checkbox" checked={checked} onChange={onChange} style={{ accentColor: ACCENT.teal[0] }} />
  <span style={{ fontFamily: FONT_SANS, fontSize: 12, fontWeight: 600, color: tk.textSoft }}>{children}</span></label>;

export const FiltersDrawer = ({ tk, filters, setFilters, sites, partyTypes, onClose, onToggleSite, onAllSites, onToggleParty, onReset }) => <aside data-testid="filters-panel" style={{
  position: 'fixed', right: 0, top: 0, bottom: 0, width: 'min(320px, 100vw)', zIndex: 40, overflowY: 'auto', padding: 22, colorScheme: tk.colorScheme,
  background: tk.mode === 'dark' ? 'rgba(10,14,22,0.92)' : 'rgba(255,255,255,0.96)', backdropFilter: 'blur(20px)', WebkitBackdropFilter: 'blur(20px)',
  borderLeft: `1px solid ${tk.border}`, boxShadow: '-24px 0 60px -20px rgba(0,0,0,0.5)', fontFamily: FONT_SANS }}>
  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 22 }}>
    <p style={{ fontSize: 18, fontWeight: 800, color: tk.text, margin: 0, letterSpacing: '-0.02em' }}>Filters</p>
    <button type="button" onClick={onClose} data-testid="filters-close-btn" aria-label="Close filters" style={{ width: 32, height: 32, borderRadius: 999, display: 'flex', alignItems: 'center', justifyContent: 'center', background: tk.inset, border: `1px solid ${tk.border}`, cursor: 'pointer' }}>
      <X style={{ width: 14, height: 14, color: tk.textSoft }} /></button>
  </div>
  <div style={{ marginBottom: 22 }}>
    <Label tk={tk}>Time frame</Label>
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
      {RANGES.map(([label, days]) => { const fd = rangeFrom(days); return <Choice key={label} tk={tk} active={filters.from_date === fd} onClick={() => setFilters(f => ({ ...f, from_date: fd }))} data-testid={`filter-${label}`}>{label}</Choice>; })}
    </div>
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
      {[['from_date', 'From'], ['to_date', 'To']].map(([key, label]) => <div key={key}><label style={{ fontSize: 10, color: tk.muted }}>{label}</label>
        <Input type="date" className="h-9 text-xs mt-1 rounded-xl" style={{ background: tk.inputBg, color: tk.text, borderColor: tk.border }} value={filters[key]} onChange={e => setFilters(f => ({ ...f, [key]: e.target.value }))} /></div>)}
    </div>
  </div>
  <div style={{ marginBottom: 22 }}>
    <Label tk={tk}>Sites</Label>
    <Choice tk={tk} active={filters.site_ids.length === 0} onClick={onAllSites} data-testid="filter-all-sites">All sites</Choice>
    <div style={{ marginTop: 6 }}>{(sites || []).map(s => <Check key={s.id} tk={tk} checked={filters.site_ids.includes(s.id)} onChange={() => onToggleSite(s.id)}>{s.name}</Check>)}</div>
  </div>
  <div style={{ marginBottom: 22 }}>
    <Label tk={tk}>Party types</Label>
    {partyTypes.map(pt => <Check key={pt.value} tk={tk} checked={filters.party_types.includes(pt.value)} onChange={() => onToggleParty(pt.value)}>{pt.label}</Check>)}
  </div>
  <div style={{ marginBottom: 24 }}>
    <Label tk={tk}>Verification</Label>
    <div style={{ display: 'flex', gap: 6 }}>{['all', 'checked', 'unchecked'].map(s => <Choice key={s} tk={tk} active={filters.checked_status === s} onClick={() => setFilters(f => ({ ...f, checked_status: s }))}>{s}</Choice>)}</div>
  </div>
  <button type="button" onClick={onReset} data-testid="reset-filters-btn" className="sp-press" style={{ width: '100%', padding: 12, borderRadius: 14, fontSize: 12, fontWeight: 700, color: tk.textSoft, background: tk.inset, border: `1px solid ${tk.border}`, cursor: 'pointer' }}>
    Reset to default (1 year)</button>
</aside>;

export const HomeSkeleton = ({ tk }) => {
  const bar = (w, h, r = 8) => <div style={{ width: w, height: h, borderRadius: r, backgroundSize: '200% 100%', animation: 'spShimmer 1.6s linear infinite',
    background: `linear-gradient(90deg, ${tk.inset} 25%, ${tk.border} 50%, ${tk.inset} 75%)` }} />;
  return <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-8">
    <div className="space-y-3">{bar(120, 10)}{bar('min(420px, 80%)', 40, 12)}{bar(260, 12)}</div>
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 340px), 1fr))', gap: 18 }}>
      {[1, 2, 3, 4].map(i => <Panel key={i} tk={tk} style={{ padding: 22, height: 330 }}><div className="space-y-4">{bar(140, 24, 999)}{bar('60%', 34, 10)}{bar('40%', 12)}{bar('100%', 64, 16)}{bar('100%', 46, 16)}</div></Panel>)}
    </div>
  </div>;
};
