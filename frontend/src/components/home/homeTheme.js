import { useCallback, useEffect, useState } from 'react';

// Scoped look for Home (/dashboard) and Company Insights only — the rest of the ERP keeps its theme.
export const FONT_SANS = "'Plus Jakarta Sans', 'Manrope', 'Inter', sans-serif";
export const FONT_SERIF = "'Cormorant Garamond', 'Noto Serif', Georgia, serif";
export const FONT_MONO = "'JetBrains Mono', ui-monospace, monospace";

export const HOME_TOKENS = {
  dark: {
    mode: 'dark',
    canvas: 'radial-gradient(1100px 520px at 88% -8%, rgba(79,124,255,0.13), transparent 62%), radial-gradient(900px 480px at -12% 108%, rgba(20,184,166,0.07), transparent 60%), #07090E',
    surface: '#0D121C', surfaceHi: '#121a28', inset: 'rgba(255,255,255,0.025)',
    border: 'rgba(255,255,255,0.08)', borderHi: 'rgba(255,255,255,0.18)',
    text: '#F5F7FB', textSoft: '#C7CFDB', muted: '#8A94A6', faint: '#5B6577',
    chipBg: 'transparent', chipActiveBg: '#F5F7FB', chipActiveText: '#0A0E16',
    shadow: '0 24px 48px -28px rgba(0,0,0,0.9), 0 2px 8px rgba(0,0,0,0.35)',
    grid: 'rgba(255,255,255,0.05)', axis: '#8A94A6', tooltipBg: '#121A28', tooltipBorder: 'rgba(255,255,255,0.12)',
    inputBg: 'rgba(255,255,255,0.04)', colorScheme: 'dark',
  },
  light: {
    mode: 'light',
    canvas: 'radial-gradient(1100px 520px at 88% -8%, rgba(79,124,255,0.08), transparent 62%), radial-gradient(900px 480px at -12% 108%, rgba(20,184,166,0.06), transparent 60%), #F3F5F9',
    surface: '#FFFFFF', surfaceHi: '#F8FAFC', inset: 'rgba(15,23,42,0.025)',
    border: 'rgba(15,23,42,0.08)', borderHi: 'rgba(15,23,42,0.18)',
    text: '#0B1220', textSoft: '#334155', muted: '#64748B', faint: '#94A3B8',
    chipBg: '#FFFFFF', chipActiveBg: '#0B1220', chipActiveText: '#FFFFFF',
    shadow: '0 18px 40px -28px rgba(15,23,42,0.35), 0 1px 3px rgba(15,23,42,0.06)',
    grid: 'rgba(15,23,42,0.06)', axis: '#64748B', tooltipBg: '#0B1220', tooltipBorder: 'rgba(15,23,42,0.1)',
    inputBg: '#FFFFFF', colorScheme: 'light',
  },
};

// Restrained accent set: [solid, rgb]
export const ACCENT = {
  ember: ['#F0644F', '240,100,79'], royal: ['#4F7CFF', '79,124,255'], emerald: ['#2BC48A', '43,196,138'],
  amber: ['#F2A93B', '242,169,59'], violet: ['#9B7BFF', '155,123,255'], teal: ['#2CC6B8', '44,198,184'],
};

const KEY = 'sp-home-mode';

export const useHomeMode = () => {
  const [mode, setMode] = useState(() => (typeof window !== 'undefined' && localStorage.getItem(KEY)) || 'dark');
  useEffect(() => { localStorage.setItem(KEY, mode); }, [mode]);
  const toggle = useCallback(() => setMode(m => (m === 'dark' ? 'light' : 'dark')), []);
  return [mode === 'light' ? 'light' : 'dark', toggle];
};

export const hexRgb = hex => `${parseInt(hex.slice(1, 3), 16)},${parseInt(hex.slice(3, 5), 16)},${parseInt(hex.slice(5, 7), 16)}`;

// Elite card: charcoal brushed metal — static light band, accent glow, two hairline layers.
export const brushedMetal = rgb => [
  'linear-gradient(112deg, rgba(255,255,255,0) 28%, rgba(255,255,255,0.045) 44%, rgba(255,255,255,0.075) 50%, rgba(255,255,255,0) 64%)',
  `radial-gradient(120% 95% at 102% 104%, rgba(${rgb},0.20), transparent 56%)`,
  'radial-gradient(85% 70% at -4% -6%, rgba(255,255,255,0.07), transparent 60%)',
  'repeating-linear-gradient(0deg, rgba(255,255,255,0.024) 0px, rgba(255,255,255,0.024) 1px, transparent 1px, transparent 3px)',
  'repeating-linear-gradient(0deg, rgba(0,0,0,0.20) 0px, rgba(0,0,0,0.20) 1px, transparent 1px, transparent 7px)',
  'linear-gradient(158deg, #2A2D34 0%, #17191E 42%, #0C0D10 100%)',
].join(',');

export const CHROME_TEXT = {
  background: 'linear-gradient(180deg, #FFFFFF 0%, #E7E9EE 34%, #A3A9B4 54%, #F2F3F6 74%, #9CA1AB 100%)',
  WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent',
  filter: 'drop-shadow(0 1px 0 rgba(0,0,0,0.55))',
};

export const ROSE_CHROME_TEXT = { ...CHROME_TEXT, background: 'linear-gradient(180deg, #FFE4E1 0%, #FDA4AF 40%, #E11D48 62%, #FECDD3 82%, #F43F5E 100%)' };
