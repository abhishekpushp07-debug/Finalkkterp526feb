import React, { useEffect, useRef, useState } from 'react';
import { canPermission, canVisitPage } from '../../services/pagePolicies';
import { FIGURES, showcaseApi } from '../../services/homeShowcase';
import { SectionHead } from './HomeKit';
import { RoyalCard } from './RoyalCard';
import { RoyalStyles } from './RoyalStyles';

// Live figure of a card: 'loading' until the one small call returns, then the figure, or nothing without that page's right.
const useFigures = (user, ready, refresh = 0) => {
  const [data, setData] = useState(null);
  const asked = useRef(null);   // the refresh number already asked (Pocket 5: another user's save asks again)
  const latest = useRef(0);   // R-BUG-275: only the newest ask may paint (an older answer arriving last never wins)
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);
  useEffect(() => {
    if (!ready || asked.current === refresh) return undefined;   // after Home's own data, once per visit and once per seen save
    const mine = ++latest.current;   // at once: an older answer landing during the short wait below can no longer paint
    const wait = setTimeout(() => {
      asked.current = refresh;
      setData(null);
      showcaseApi.figures(refresh > 0).then(d => mounted.current && mine === latest.current && setData(d))
        .catch(() => mounted.current && mine === latest.current && setData({}));
    }, 300);
    return () => clearTimeout(wait);
  }, [user?.id, ready, refresh]);
  return id => (canPermission(user, FIGURES[id].need) ? (data ? FIGURES[id].pick(data) || undefined : 'loading') : undefined);
};

// Home showcase: Universal Report as the big card, then the gateway row. Only opens pages the user can already open.
export const RoyalShowcase = ({ tk, user, navigate, companyName, siteCount = 0, onInsights, ready = true, refresh = 0 }) => {
  const universal = (user?.is_owner || user?.is_super_admin) && canVisitPage(user, '/universal-report');
  const figure = useFigures(user, ready, refresh);
  const companyWide = user?.is_owner || user?.is_admin || user?.is_super_admin || !user?.assigned_site_ids?.length;
  const row = [
    companyWide && { testId: 'company-insights-btn', theme: 'emerald', tab: 'Live', eyebrow: 'Company insights', title: 'Company Insights', value: companyName || 'Company',
      sub: 'Live KPIs · 3 Tabs · Financials, Status and Ad-Hoc', cta: 'Open insights', image: '/home/silk-insights.webp', alt: 'Gold silk on emerald', open: onInsights, figure: figure('insights') },
    canVisitPage(user, '/company-report') && { testId: 'kpi-company-report', theme: 'ruby', tab: 'Sites', eyebrow: 'Current status', title: 'Current Status',
      sub: 'Condition of all sites — in a glance.', cta: 'Open report', image: '/home/silk-status.webp', alt: 'Blood-red silk with a gold edge on black', open: () => navigate('/company-report'),
      figure: { value: siteCount.toLocaleString('en-IN'), caption: `${siteCount === 1 ? 'Site' : 'Sites'} · Drilldown` } },
    canVisitPage(user, '/dues-advance-book') && { testId: 'royal-card-dues', theme: 'sapphire', tab: 'Dues Book', eyebrow: 'Dues & Advance Book', title: 'Dues & Advance Book',
      sub: 'Kisko dena hai, kisse lena hai. Har individual ka hisaab, site-wise.', cta: 'Open book', image: '/home/silk-dues.webp', alt: 'Blue and silver silk',
      open: () => navigate('/dues-advance-book'), figure: figure('dues') },
    canVisitPage(user, '/reports/cash-day-book') && { testId: 'royal-card-cash', theme: 'copper', tab: 'Cash Book', eyebrow: 'Cash Day Book', title: 'Cash Day Book',
      sub: 'Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise.', cta: 'Open day book', image: '/home/silk-cash.webp', alt: 'Copper silk on black',
      open: () => navigate('/reports/cash-day-book'), figure: figure('cash') },
  ].filter(Boolean);
  return <section data-testid="royal-showcase" className={`royal-box${tk.mode === 'light' ? ' royal-light' : ''}`}>
    <RoyalStyles />
    <SectionHead tk={tk} right="Showcase">Signature · {row.length + (universal ? 1 : 0)}</SectionHead>
    {universal && <RoyalCard hero testId="royal-card-universal" theme="amethyst" tab="Universal" eyebrow="Universal Report · Owner and Super Admin" title="Universal Report"
      sub="The whole business, one book. Current Status, Company Insights, stock, Work Programme, dues and every party's position."
      cta="Open report" image="/home/silk-universal.webp" alt="Purple and silver silk" figure={figure('universal')} onClick={() => navigate('/universal-report')} />}
    <div className="royal-row" data-testid="royal-row" data-n={row.length}>
      {row.map((card, i) => <RoyalCard key={card.testId} {...card} onClick={card.open} delay={120 + i * 90} />)}
    </div>
  </section>;
};
