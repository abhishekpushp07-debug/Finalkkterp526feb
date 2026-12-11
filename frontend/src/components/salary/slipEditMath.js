// Edit slip (salary plan 11 Dec): the starting form, the live totals (same rules as the server) and the body that is sent.
const r2 = v => Math.round(((parseFloat(v) || 0) + Number.EPSILON) * 100) / 100;
const NAMES = { basic: 'basic', hra: 'hra', bonus: 'bonus', penalty: 'penalty' };
export const kindOf = row => row.code || NAMES[String(row.name || '').trim().toLowerCase()] || null;
export const monthDays = month => { const [y, m] = month.split('-').map(Number); return new Date(y, m, 0).getDate(); };
const amountOf = (slip, kind) => [...(slip.earnings || []), ...(slip.deductions || [])].find(r => kindOf(r) === kind)?.amount || '';
// A percent-of-basic line (e.g. a 10% allowance) is not a named line: it stays and follows Basic.
const named = (r, kind) => kindOf(r) === kind && r.type !== 'pct_of_basic';
const namedOf = slip => [...(slip.earnings || []), ...(slip.deductions || [])].filter(r => named(r, 'other_add') || named(r, 'other_cut'))
  .map(r => ({ name: r.name, effect: kindOf(r) === 'other_cut' ? 'cut' : 'add', amount: r.amount }));

export const startOf = slip => {
  const basic = (slip.earnings || []).find(r => kindOf(r) === 'basic') || {};
  return { month_amount: basic.month_amount ?? basic.amount ?? slip.base_salary ?? 0, absent_days: basic.absent_days ?? 0,
    days: basic.days ?? monthDays(slip.month), bonus: amountOf(slip, 'bonus'), penalty: amountOf(slip, 'penalty'),
    hra: amountOf(slip, 'hra'), salary_tds: amountOf(slip, 'salary_tds'), lines: namedOf(slip), reason: '' };
};

const cleanLines = lines => lines.filter(l => String(l.name || '').trim() || r2(l.amount) > 0)
  .map(l => ({ name: String(l.name || '').trim().replace(/\s+/g, ' '), effect: l.effect, amount: r2(l.amount) }));
const same = (a, b) => r2(a) === r2(b);
export const basicChanged = (was, form, daily) => !same(was.month_amount, form.month_amount) || (daily ? !same(was.days, form.days) : !same(was.absent_days, form.absent_days));
const linesChanged = (was, form) => JSON.stringify(cleanLines(was.lines)) !== JSON.stringify(cleanLines(form.lines));
const FIXED = ['bonus', 'penalty', 'hra', 'salary_tds'];

// This month's Basic and how it was worked out.
export const basicOf = (slip, form) => {
  const total = monthDays(slip.month), rate = r2(form.month_amount);
  if (slip.salary_type === 'daily') return { amount: r2(rate * (parseFloat(form.days) || 0)), cut: 0, total };
  const cut = r2(rate / total * (parseFloat(form.absent_days) || 0));
  return { amount: r2(rate - cut), cut, total };
};

const swap = (rows, kind, amount, name) => [...rows.filter(r => kindOf(r) !== kind), ...(r2(amount) > 0 ? [{ name, code: kind, amount: r2(amount) }] : [])];

export const previewOf = (slip, was, form) => {
  const daily = slip.salary_type === 'daily';
  let earnings = slip.earnings || [], deductions = slip.deductions || [];
  if (basicChanged(was, form, daily)) {
    const basic = basicOf(slip, form).amount;
    const follow = r => {
      if (kindOf(r) === 'basic') return { ...r, amount: basic };
      return r.type === 'pct_of_basic' ? { ...r, amount: r2(basic * (r.value || 0) / 100) } : r;
    };
    earnings = earnings.map(follow); deductions = deductions.map(follow);
  }
  const names = { bonus: 'Bonus / Incentive', penalty: 'Penalty / Fine', hra: 'HRA', salary_tds: 'Salary TDS' };
  FIXED.filter(k => !same(was[k], form[k])).forEach(k => {
    if (['bonus', 'hra'].includes(k)) earnings = swap(earnings, k, form[k], names[k]); else deductions = swap(deductions, k, form[k], names[k]);
  });
  if (linesChanged(was, form)) {
    const lines = cleanLines(form.lines);
    earnings = [...earnings.filter(r => !named(r, 'other_add')), ...lines.filter(l => l.effect === 'add')];
    deductions = [...deductions.filter(r => !named(r, 'other_cut')), ...lines.filter(l => l.effect === 'cut')];
  }
  const gross = r2(earnings.reduce((t, r) => t + (r.amount || 0), 0)), cut = r2(deductions.reduce((t, r) => t + (r.amount || 0), 0));
  return { gross, cut, net: r2(gross - cut) };
};

export const changedOf = (slip, was, form) => basicChanged(was, form, slip.salary_type === 'daily') || FIXED.some(k => !same(was[k], form[k])) || linesChanged(was, form);

export const problemOf = (slip, was, form, net) => {
  const total = monthDays(slip.month), paid = r2(slip.paid_amount);
  const dayField = slip.salary_type === 'daily' ? form.days : form.absent_days;
  if (!changedOf(slip, was, form)) return 'Kam se kam ek cheez badliye';
  if ((parseFloat(dayField) || 0) > total) return `Din ${total} se zyada nahi ho sakte`;
  if (form.lines.some(l => r2(l.amount) > 0 && !String(l.name || '').trim())) return 'Har line ka naam likhiye';
  if (form.lines.some(l => String(l.name || '').trim() && r2(l.amount) <= 0)) return 'Har line ki rakam likhiye';
  if (net < paid) return `Net salary pehle diye gaye ${paid.toFixed(2)} se kam nahi ho sakti`;
  return form.reason.trim().length < 3 ? 'Badlav ki wajah likhiye' : null;
};

export const bodyOf = (slip, was, form) => {
  const body = { reason: form.reason.trim() };
  if (basicChanged(was, form, slip.salary_type === 'daily')) {
    body.month_amount = r2(form.month_amount);
    body[slip.salary_type === 'daily' ? 'days' : 'absent_days'] = parseFloat(slip.salary_type === 'daily' ? form.days : form.absent_days) || 0;
  }
  FIXED.filter(k => !same(was[k], form[k])).forEach(k => { body[k] = r2(form[k]); });
  if (linesChanged(was, form)) body.lines = cleanLines(form.lines);
  return body;
};
