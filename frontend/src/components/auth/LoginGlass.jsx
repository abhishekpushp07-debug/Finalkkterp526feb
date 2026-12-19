// Liquid Glass pieces of the sign-in page; sign-in logic stays in LoginPage.
import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, BarChart3, Building2, Check, CheckCircle, Crown, FlaskConical, HardHat, Shield, Zap } from 'lucide-react';
import { Input } from '../ui/input';
import './LoginGlass.css';

const STATS = [['500+', 'Companies', 'k-revenue'], ['50K+', 'Records', 'k-salary'], ['100+', 'Reports', 'k-expense'], ['99.9%', 'Uptime', 'k-fd']];
const FEATURES = [['Real-time inventory tracking across all sites', 'k-revenue'], ['Complete bill, challan & payment management', 'k-salary'],
  ['100+ powerful reports & dashboards', 'k-expense'], ['Bank-grade security with role-based access', 'k-fd']];
const TRUST = [[Shield, 'Secure', 'k-site'], [Zap, 'Fast', 'k-salary'], [BarChart3, 'Powerful', 'k-expense']];

export const Wordmark = ({ big }) => (
  <div className="lgl-mark">
    <span className="lgl-logo lg-card"><img src="/sitepe-logo.png" alt="SitePe" /></span>
    <div>
      <div className={big ? 'lgl-word lgl-word--big' : 'lgl-word'}><span>site</span><span className="lgl-grad">pe</span></div>
      <div className="lgl-kicker">Construction ERP</div>
    </div>
  </div>
);

export const LoginBrand = () => (
  <section className="lgl-brand lg-rise" data-testid="login-brand">
    <Wordmark />
    <span className="lg-pill k-site lgl-badge"><Crown size={12} /> TRUSTED BY 500+ COMPANIES</span>
    <h1 className="lgl-h1">Build Your<br /><span className="lgl-grad">Construction Empire</span></h1>
    <p className="lgl-lead">The complete construction management platform. Sites, bills, inventory & ledgers — all under one magnificent roof.</p>
    <div className="lgl-stats lg-card">
      {STATS.map(([n, l, k]) => <div key={l} className={k}><b className="lg-ink lg-num">{n}</b><small>{l}</small></div>)}
    </div>
    <ul className="lgl-features">
      {FEATURES.map(([f, k]) => <li key={f}><span className={`lg-bubble ${k}`}><CheckCircle size={11} /></span>{f}</li>)}
    </ul>
  </section>
);

export const GlassField = ({ label, icon: Icon, testId, className = '', ...rest }) => (
  <label className="lgl-field">
    <span className="lgl-label">{label}</span>
    <span className="lgl-field__box">
      <Icon className="lgl-field__icon" aria-hidden="true" />
      <Input data-testid={testId} className={`lg-field h-[52px] rounded-[14px] pl-11 text-[15px] ${className}`} {...rest} />
    </span>
  </label>
);

export const JoinTeamCard = ({ compact }) => (
  <Link data-testid="login-join-team" to="/signup/employee" className="lgl-join lg-card">
    <span className="lg-bubble k-fd lgl-join__icon"><HardHat size={18} /></span>
    <b>Join Team</b>
    <small>{compact ? 'Have an invite?' : 'Have a code? Join now'}</small>
    {!compact && <span className="lgl-join__cta">Join Now <ArrowRight size={10} /></span>}
  </Link>
);

export const TrustRow = () => (
  <div className="lgl-trust">
    {TRUST.map(([Icon, l, k]) => <span key={l} className={k}><Icon size={11} className="lg-ink" />{l}</span>)}
  </div>
);

export const SignInButton = ({ loading, buttonRef, Spinner }) => (
  <button type="submit" disabled={loading} data-testid="login-submit" ref={buttonRef} className="lg-btn lg-btn-primary lgl-submit">
    {loading ? <Spinner className="lgl-spin" /> : <>Sign In <ArrowRight size={17} /></>}
  </button>
);

// Fictional preview-only accounts; panel never renders outside preview/localhost hosts.
const DEMO_ON = /\.preview\.emergentagent\.com$|^localhost$|^127\.0\.0\.1$/.test(window.location.hostname);
const DEMO_ACCOUNTS = [
  { id: 'fu-owner', name: 'Full175 Owner', role: 'Owner · Stock data', code: 'FU1750', phone: '9017532522', c: '#0d9488' },
  { id: 'fu-site-a', name: 'Site A Viewer', role: 'Only Site A', code: 'FU1750', phone: '9017532602', c: '#0891b2' },
  { id: 'fu-read-only', name: 'Read-only', role: 'Reports view', code: 'FU1750', phone: '9017532604', c: '#64748b' },
  { id: 'jo-owner', name: 'Arjun', role: 'Owner', code: 'JO2026', phone: '9000000201', c: '#7c3aed' },
  { id: 'jo-accountant', name: 'Meera', role: 'Accountant', code: 'JO2026', phone: '9000000202', c: '#db2777' },
  { id: 'jo-storekeeper', name: 'Mohan', role: 'Storekeeper', code: 'JO2026', phone: '9000000206', c: '#ea580c' },
];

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

export const CompanyIcon = Building2;
