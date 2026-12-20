// Home and Company Insights tokens for the Night ('dark') and Day ('light') looks.
export const FONT_SANS = "'Plus Jakarta Sans', 'Manrope', 'Inter', sans-serif";
export const FONT_SERIF = "'Cormorant Garamond', 'Noto Serif', Georgia, serif";
export const FONT_MONO = "'JetBrains Mono', ui-monospace, monospace";

export const HOME_TOKENS = {
  dark: {
    mode: 'dark',
    canvas: 'var(--lg-aurora)', blur: 'blur(20px) saturate(170%)',
    surface: 'rgba(15,21,38,0.56)', surfaceHi: 'rgba(24,32,54,0.66)', inset: 'rgba(255,255,255,0.04)', panel: 'radial-gradient(42% 4px at 50% 0, rgba(255,255,255,0.55), transparent), linear-gradient(160deg, rgba(255,255,255,0.05), transparent 42%), rgba(15,21,38,0.56)',
    border: 'rgba(255,255,255,0.11)', borderHi: 'rgba(255,255,255,0.24)', borderSoft: 'rgba(255,255,255,0.075)',
    text: '#F5F7FB', textSoft: '#C7CFDB', muted: '#8A94A6', faint: '#5B6577',
    chipBg: 'rgba(255,255,255,0.05)', chipActiveBg: 'rgba(255,255,255,0.16)', chipActiveText: '#FFFFFF',
    shadow: 'inset 0 1px 1px rgba(255,255,255,0.14), 0 24px 48px -28px rgba(0,0,0,0.9), 0 2px 8px rgba(0,0,0,0.35)', soft: 'inset 0 1.5px 1px rgba(255,255,255,0.16), inset 0 -1px 2px rgba(0,0,0,0.22), 0 26px 50px -26px rgba(0,0,0,0.85), 0 4px 12px -4px rgba(0,0,0,0.4)',
    grid: 'rgba(255,255,255,0.06)', axis: '#8A94A6', tooltipBg: '#101828', tooltipBorder: 'rgba(255,255,255,0.12)',
    inputBg: 'rgba(255,255,255,0.04)', colorScheme: 'dark',
  },
  light: {
    mode: 'light',
    canvas: 'var(--lg-aurora)', blur: 'blur(20px) saturate(170%)',
    surface: 'rgba(255,255,255,0.64)', surfaceHi: 'rgba(255,255,255,0.8)', inset: 'rgba(15,23,42,0.03)', panel: 'radial-gradient(42% 4px at 50% 0, #FFFFFF, transparent), linear-gradient(160deg, rgba(255,255,255,0.55), transparent 42%), rgba(255,255,255,0.64)',
    border: 'rgba(15,23,42,0.08)', borderHi: 'rgba(15,23,42,0.18)', borderSoft: 'rgba(15,23,42,0.055)',
    text: '#0B1220', textSoft: '#334155', muted: '#64748B', faint: '#94A3B8',
    chipBg: 'rgba(255,255,255,0.55)', chipActiveBg: '#FFFFFF', chipActiveText: '#0B1220',
    shadow: 'inset 0 1px 1px rgba(255,255,255,0.9), 0 18px 40px -28px rgba(15,23,42,0.35), 0 1px 3px rgba(15,23,42,0.06)', soft: 'inset 0 1.5px 1px #FFFFFF, inset 0 -1px 2px rgba(15,23,42,0.05), 0 20px 44px -26px rgba(15,23,42,0.32), 0 2px 6px rgba(15,23,42,0.05)',
    grid: 'rgba(15,23,42,0.06)', axis: '#64748B', tooltipBg: '#0B1220', tooltipBorder: 'rgba(15,23,42,0.1)',
    inputBg: '#FFFFFF', colorScheme: 'light',
  },
};

// Restrained accent set: [solid, rgb]
export const ACCENT = {
  ember: ['#F0644F', '240,100,79'], royal: ['#4F7CFF', '79,124,255'], emerald: ['#2BC48A', '43,196,138'],
  amber: ['#F2A93B', '242,169,59'], violet: ['#9B7BFF', '155,123,255'], teal: ['#2CC6B8', '44,198,184'],
};

export { useHomeMode } from '../../services/look';

export const hexRgb = hex => `${parseInt(hex.slice(1, 3), 16)},${parseInt(hex.slice(3, 5), 16)},${parseInt(hex.slice(5, 7), 16)}`;

// Elite card: dark Liquid Glass — top glow, the kind's colour rising from a corner, see-through body over the aurora.
export const brushedMetal = rgb => [
  'radial-gradient(42% 5px at 50% 0, rgba(255,255,255,0.75), transparent)',
  `radial-gradient(120% 95% at 102% 104%, rgba(${rgb},0.34), transparent 56%)`,
  `linear-gradient(160deg, rgba(${rgb},0.16), rgba(${rgb},0.03) 55%, transparent)`,
  'radial-gradient(85% 70% at -4% -6%, rgba(255,255,255,0.09), transparent 60%)',
  'linear-gradient(158deg, rgba(30,36,58,0.6) 0%, rgba(16,20,36,0.62) 42%, rgba(8,10,20,0.72) 100%)',
].join(',');

export const CHROME_TEXT = {
  background: 'linear-gradient(180deg, #FFFFFF 0%, #E7E9EE 34%, #A3A9B4 54%, #F2F3F6 74%, #9CA1AB 100%)',
  WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent',
  filter: 'drop-shadow(0 1px 0 rgba(0,0,0,0.55))',
};

export const ROSE_CHROME_TEXT = { ...CHROME_TEXT, background: 'linear-gradient(180deg, #FFE4E1 0%, #FDA4AF 40%, #E11D48 62%, #FECDD3 82%, #F43F5E 100%)' };
