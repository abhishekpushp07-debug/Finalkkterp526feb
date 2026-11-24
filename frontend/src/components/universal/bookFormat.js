// How the book writes a number. Same rules as backend/universal_book/blocks.py, so screen, PDF and Excel agree to the rupee.
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const TEXT = ['text', 'date', 'month'];

const halfUp = (value, places = 0) => Math.floor(Math.abs(Number(value)) * 10 ** places + 0.5);
const minus = (value, digits) => (Number(value) < 0 && digits ? '−' : '');

const grouped = (whole) => {
  const text = String(whole), parts = [];
  let head = text.slice(0, -3);
  while (head.length > 2) { parts.unshift(head.slice(-2)); head = head.slice(0, -2); }
  if (head) parts.unshift(head);
  return [...parts, text.slice(-3)].join(',');
};

export const moneyText = (value, unit = 'exact', compact = false) => {
  const number = Number(value || 0);
  for (const [word, size, wanted] of [[' Cr', 1e7, 'cr'], [' L', 1e5, 'lakh']]) {
    if (unit === wanted || (unit === 'auto' && compact && Math.abs(number) >= size)) {
      const digits = halfUp(number / size, 2);
      return `${minus(number, digits)}₹${grouped(Math.floor(digits / 100))}.${String(digits % 100).padStart(2, '0')}${word}`;
    }
  }
  const digits = halfUp(number);
  return `${minus(number, digits)}₹${grouped(digits)}`;
};

export const fmt = (value, kind = 'text', unit = 'auto', compact = false) => {
  if (value === null || value === undefined || value === '') return '—';
  if (kind === 'date') {
    const [y, m, d] = String(value).slice(0, 10).split('-');
    return MONTHS[m - 1] && d ? `${d} ${MONTHS[m - 1]} ${y}` : String(value);
  }
  if (kind === 'month') { const [y, m] = String(value).split('-'); return MONTHS[m - 1] && y ? `${MONTHS[m - 1]} ${y}` : String(value); }
  if (kind === 'text' || !Number.isFinite(Number(value))) return String(value);
  if (kind === 'money') return moneyText(value, unit, compact);
  if (kind === 'rupee') { const digits = halfUp(value, 2); return `${minus(value, digits)}${grouped(Math.floor(digits / 100))}.${String(digits % 100).padStart(2, '0')}`; }
  if (kind === 'qty' || kind === 'num') {
    const digits = halfUp(value, 3), part = String(digits % 1000).padStart(3, '0').replace(/0+$/, '');
    return minus(value, digits) + grouped(Math.floor(digits / 1000)) + (part ? `.${part}` : '');
  }
  if (kind === 'count') { const digits = halfUp(value); return minus(value, digits) + grouped(digits); }
  if (kind === 'pct') { const digits = halfUp(value, 1); return `${minus(value, digits)}${grouped(Math.floor(digits / 10))}.${digits % 10} %`; }
  return String(value);
};

export const isNumber = col => !TEXT.includes(col.kind);
export const kindOf = (row, col) => (col.kind === 'auto' ? row.kind || 'money' : col.kind);
export const cellText = (row, col, unit) => fmt(row[col.key], kindOf(row, col), unit);

// How a figure moved from the earlier period, in words.
export const delta = (now, was, kind, unit, short = false) => {
  if (was === null || was === undefined || now === null || now === undefined || TEXT.includes(kind)) return '';
  const diff = now - was;
  if (Math.abs(diff) < 0.005) return now ? 'same as earlier' : '';
  const moved = `${diff > 0 ? '▲' : '▼'} ${fmt(Math.abs(diff), kind, unit, true)}${was ? ` (${fmt(Math.abs(diff / Math.abs(was) * 100), 'pct')})` : ''}`;
  return short ? moved : `${moved} · earlier ${fmt(was, kind, unit, true)}`;
};

// The line under every book: do its figures tie back to their sources?
export const verdict = (meta) => {
  if (meta?.failed?.length) return { words: `${meta.failed.length} chapter could not be read`, ok: false };
  const checks = meta?.checks;
  if (!checks) return { words: '', ok: false };
  return checks.passed === checks.total ? { words: 'Ties to source', ok: true } : { words: `${checks.total - checks.passed} of ${checks.total} checks differ`, ok: false };
};
