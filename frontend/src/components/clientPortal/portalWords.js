// Small shared words for Settings > Client Portal.
export const when = iso => {
  if (!iso) return '';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
};

export const STATE_WORDS = {
  ready: '',
  company: 'Company-wide · client ke liye nahi',
  not_ready: 'Abhi client ke liye taiyaar nahi',
};

export const KIND_WORDS = { open: 'Portal khula', report: 'Report dekhi', download: 'Download', alert: 'Guard ne roka' };

// A one-time link opens in exactly one tab: a new tab, or this one only when the browser blocked the new tab.
export const openLink = (url) => {
  const win = window.open(url, '_blank');
  if (win) win.opener = null;
  else window.location.assign(url);
};
