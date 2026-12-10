import React from 'react';
import { ChevronRight } from 'lucide-react';
import { activate } from './HomeKit';
import { folderPath, useBox } from './royalShape';

// Jewel themes of the Home showcase: body, edge light, glow (rgb), title metal, full-stop colour, tab text.
export const ROYAL = {
  amethyst: { body: 'linear-gradient(152deg, #3D1D72 0%, #24114A 42%, #0E0619 100%)', edge: ['#F5F2FB', '#A898D2'], glow: '150,96,255',
    metal: 'linear-gradient(180deg, #FFFFFF 0%, #ECE8F6 48%, #B3AACB 100%)', dot: '#D8CCF4', tab: '#D9CEF3' },
  emerald: { body: 'linear-gradient(152deg, #0F4D38 0%, #082B1F 46%, #03100B 100%)', edge: ['#F6DE9C', '#B48C3F'], glow: '34,170,112',
    metal: 'linear-gradient(180deg, #FFF8E6 0%, #F2E2B6 48%, #C9A55B 100%)', dot: '#E9C46A', tab: '#EBD39A' },
  sapphire: { body: 'linear-gradient(152deg, #183E94 0%, #0D2152 46%, #050B1D 100%)', edge: ['#F2F5FB', '#93A7D6'], glow: '74,124,255',
    metal: 'linear-gradient(180deg, #FFFFFF 0%, #E6ECF7 48%, #A9B6D2 100%)', dot: '#C9D6F2', tab: '#CCD8F4' },
  copper: { body: 'linear-gradient(152deg, #2E1C12 0%, #160E09 46%, #070504 100%)', edge: ['#F6C29A', '#A65A2E'], glow: '222,126,62',
    metal: 'linear-gradient(180deg, #FFF1E6 0%, #F3CDAE 48%, #C27A4A 100%)', dot: '#E9965C', tab: '#EFC09C' },
  ruby: { body: 'linear-gradient(152deg, #5C0D18 0%, #33070F 46%, #110306 100%)', edge: ['#F6DE9C', '#B48C3F'], glow: '196,30,58',
    metal: 'linear-gradient(180deg, #FFF8E6 0%, #F2E2B6 48%, #C9A55B 100%)', dot: '#E9C46A', tab: '#EBD39A' },
};

const metal = background => ({ background, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent' });

const Edge = ({ id, box, path, edge }) => <svg className="royal-edge" width={box.w} height={box.h} aria-hidden="true">
  <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={edge[0]} stopOpacity="0.85" />
    <stop offset="0.5" stopColor={edge[1]} stopOpacity="0.35" /><stop offset="1" stopColor={edge[1]} stopOpacity="0.12" /></linearGradient></defs>
  <path d={path} fill="none" stroke={`url(#${id})`} strokeWidth="2.4" /></svg>;

// One showcase card: folder silhouette, silk art in an inner frame, a big metal title with its full stop.
// Live figure line: a shimmer while it loads, then the number and what it is.
const Figure = ({ testId, figure }) => <p className="royal-figure" data-testid={`${testId}-figure`}>
  {figure === 'loading' ? <span className="royal-skel" data-testid={`${testId}-figure-loading`} />
    : <><b data-testid={`${testId}-figure-value`}>{figure.value}</b><span data-testid={`${testId}-figure-caption`}>{figure.caption}</span>
      {figure.extra && <span className="royal-figure-extra" data-testid={`${testId}-figure-extra`}>{figure.extra}</span>}</>}</p>;

export const RoyalCard = ({ testId, theme, tab, eyebrow, title, value, sub, cta, image, alt, onClick, figure, hero = false, delay = 0 }) => {
  const [ref, box] = useBox();
  const t = ROYAL[theme];
  const path = box ? folderPath(box.w, box.h, hero ? 28 : 24, tab.length + 2) : null;
  return <div className="sp-rise royal-slot" style={{ animationDelay: `${delay}ms` }}>
    <div className={`royal-card${hero ? ' royal-hero' : ''}`} style={{ '--glow': t.glow }}>
      <article ref={ref} role="button" tabIndex={0} onClick={onClick} onKeyDown={e => activate(e, onClick)} data-testid={testId} aria-label={`${title}: ${cta}`}
        className="royal-body" style={{ background: t.body, clipPath: path ? `path('${path}')` : undefined, borderRadius: path ? 0 : 26 }}>
        {path && <Edge id={`${testId}-edge`} box={box} path={path} edge={t.edge} />}
        <span className="royal-tab" style={{ color: t.tab }} data-testid={`${testId}-tab`}>— {tab}</span>
        <div className="royal-frame"><img src={image} alt={alt} loading={hero ? 'eager' : 'lazy'} fetchpriority={hero ? 'high' : undefined} decoding="async" width={hero ? 1100 : 640} height={hero ? 738 : 640} /></div>
        <div className="royal-copy">
          <p className="royal-eyebrow">{eyebrow}</p>
          {figure && <Figure testId={testId} figure={figure} />}
          <p className="royal-title" role="heading" aria-level={hero ? 2 : 3}><span data-testid={`${testId}-label`} style={metal(t.metal)}>{title}</span><span aria-hidden="true" style={{ color: t.dot }}>.</span></p>
          {value && <p className="royal-value" data-testid={`${testId}-value`}>{value}</p>}
          {sub && <p className="royal-sub">{sub}</p>}
          <span className="royal-cta" data-testid={`${testId}-cta`}>{cta}<ChevronRight style={{ width: 14, height: 14 }} /></span>
        </div>
        <span className="royal-dots" style={{ color: t.dot }} aria-hidden="true"><i /><i /><i /></span>
      </article>
    </div>
  </div>;
};
