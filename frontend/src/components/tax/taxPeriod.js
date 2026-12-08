// 1E.3: "Income Tax · FY 2026-27" or "GST · Jan 2027" for a Tax Office payment; '' for every other payment.
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export const taxPeriodLabel = p => {
  if (!p?.tax_period) return '';
  if (p.tax_head !== 'gst') return `Income Tax · FY ${p.tax_period}`;
  const [year, month] = p.tax_period.split('-');
  return `GST · ${MONTHS[Number(month) - 1] || month} ${year}`;
};
