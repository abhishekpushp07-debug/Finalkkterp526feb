// Liquid Glass pieces of the sign-in page (one screen, no scrolling); sign-in logic stays in LoginPage.
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Building2, Check, CheckCircle, Crown, FlaskConical, HardHat, Shield, UserX } from 'lucide-react';
import { Input } from '../ui/input';
import './LoginGlass.css';

const STATS = [['500+', 'Companies', 'k-revenue'], ['50K+', 'Records', 'k-salary'], ['100+', 'Reports', 'k-expense'], ['99.9%', 'Uptime', 'k-fd']];
const FEATURES = [['Real-time inventory tracking across all sites', 'k-revenue'], ['Complete bill, challan & payment management', 'k-salary'],
  ['100+ powerful reports & dashboards', 'k-expense'], ['Bank-grade security with role-based access', 'k-fd']];
const TILES = [
  ['login-create-company', '/signup/company', 'Create Company', 'Start free today', Building2, 'k-site'],
  ['login-join-team', '/signup/employee', 'Join Team', 'Have an invite?', HardHat, 'k-fd'],
  ['login-privacy-link', '/privacy', 'Privacy Policy', 'How we keep your data', Shield, 'k-bank'],
  ['login-delete-account-link', '/delete-account', 'Delete account', 'Remove your account', UserX, 'k-expense'],
];

// Fictional preview-only accounts; never shown outside preview/localhost hosts.
const DEMO_ON = /\.preview\.emergentagent\.com$|^localhost$|^127\.0\.0\.1$/.test(window.location.hostname);
const DEMO_ACCOUNTS = [
  { id: 'fu-owner', name: 'Full175 Owner', role: 'Owner · Stock data', code: 'FU1750', phone: '9017532522', c: '#0d9488' },
  { id: 'fu-site-a', name: 'Site A Viewer', role: 'Only Site A', code: 'FU1750', phone: '9017532602', c: '#0891b2' },
  { id: 'fu-read-only', name: 'Read-only', role: 'Reports view', code: 'FU1750', phone: '9017532604', c: '#64748b' },
  { id: 'jo-owner', name: 'Arjun', role: 'Owner', code: 'JO2026', phone: '9000000201', c: '#7c3aed' },
  { id: 'jo-accountant', name: 'Meera', role: 'Accountant', code: 'JO2026', phone: '9000000202', c: '#db2777' },
  { id: 'jo-storekeeper', name: 'Mohan', role: 'Storekeeper', code: 'JO2026', phone: '9000000206', c: '#ea580c' },
];

export const Wordmark = () => (
  <div className="lgl-mark">
    <span className="lgl-logo lg-card"><img src="/sitepe-logo.png" alt="SitePe" /></span>
    <div>
      <div className="lgl-word"><span>site</span><span className="lgl-grad">pe</span></div>
      <div className="lgl-kicker">Construction ERP</div>
    </div>
  </div>
);

export const LoginBrand = ({ formData, onPick }) => (
  <section className="lgl-brand lg-rise" data-testid="login-brand">
    <Wordmark />
    <span className="lg-pill k-site lgl-badge"><Crown size={12} /> TRUSTED BY 500+ COMPANIES</span>
    <h1 className="lgl-h1">Build Your<br /><span className="lgl-grad">Construction Empire</span></h1>
    <p className="lgl-lead">The complete construction management platform. Sites, bills, inventory & ledgers — all under one magnificent roof.</p>
    <div className="lgl-stats lg-card">
      {STATS.map(([n, l, k]) => <div key={l} className={k}><b className="lg-ink lg-num">{n}</b><small>{l}</small></div>)}
    </div>
    {DEMO_ON ? <DemoAccounts formData={formData} onPick={onPick} /> : (
      <ul className="lgl-features">
        {FEATURES.map(([f, k]) => <li key={f}><span className={`lg-bubble ${k}`}><CheckCircle size={11} /></span>{f}</li>)}
      </ul>
    )}
  </section>
);

export const GlassField = ({ label, icon: Icon, testId, className = '', ...rest }) => (
  <label className="lgl-field">
    <span className="lgl-label">{label}</span>
    <span className="lgl-field__box">
      <Icon className="lgl-field__icon" aria-hidden="true" />
      <Input data-testid={testId} className={`lg-field lgl-input rounded-[14px] pl-11 text-[15px] ${className}`} {...rest} />
    </span>
  </label>
);

export const SignInButton = ({ loading, buttonRef, Spinner }) => (
  <button type="submit" disabled={loading} data-testid="login-submit" ref={buttonRef} className="lg-btn lg-btn-primary lgl-submit">
    {loading ? <Spinner className="lgl-spin" /> : <>Sign In <ArrowRight size={17} /></>}
  </button>
);

// The four ways out of the sign-in page, as one 2×2 block of glass tiles.
export const LoginTiles = () => (
  <nav aria-label="More" className="lgl-tiles" data-testid="login-tiles">
    {TILES.map(([id, to, title, sub, Icon, kind]) => (
      <Link key={id} to={to} data-testid={id} className={`lgl-tile lg-card ${kind}`}>
        <span className="lg-orb lgl-tile__orb"><Icon /></span>
        <span className="lgl-tile__text"><b data-testid={`${id}-title`}>{title}</b><small>{sub}</small></span>
      </Link>
    ))}
  </nav>
);

const DemoChip = ({ a, active, onPick }) => (
  <button type="button" data-testid={`demo-login-${a.id}`} aria-pressed={active} onClick={() => onPick(a)}
    className="demo-chip" style={{ '--c': a.c }}>
    {active && <Check className="demo-chip__tick" />}
    <span className="demo-chip__name"><i />{a.name}</span>
    <span className="demo-chip__role">{a.role}</span>
    <span className="demo-chip__id">{a.code} · {a.phone}</span>
  </button>
);

export const DemoAccounts = ({ formData, onPick }) => {
  if (!DEMO_ON) return null;
  return (
    <div data-testid="demo-login-panel" className="lgl-demo lg-card">
      <div className="lgl-demo__head">
        <span><FlaskConical size={13} /> Demo IDs</span>
        <small>Preview only · tap to fill</small>
      </div>
      <div className="lgl-demo__grid">
        {DEMO_ACCOUNTS.map(a => (
          <DemoChip key={a.id} a={a} onPick={onPick} active={formData.companyCode === a.code && formData.phone === a.phone} />
        ))}
      </div>
    </div>
  );
};

// Phone: the preview demo IDs open from a small pill, so the page still fits one screen.
export const DemoToggle = ({ formData, onPick }) => {
  const [open, setOpen] = useState(false);
  if (!DEMO_ON) return null;
  return (
    <div className="lgl-demo-pop">
      <button type="button" className="lg-pill k-site" aria-expanded={open} onClick={() => setOpen(o => !o)} data-testid="demo-login-toggle">
        <FlaskConical size={12} /> Demo IDs
      </button>
      {open && <div className="lgl-demo-pop__panel"><DemoAccounts formData={formData} onPick={a => { onPick(a); setOpen(false); }} /></div>}
    </div>
  );
};

export const CompanyIcon = Building2;
