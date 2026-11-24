import Decimal from 'decimal.js';

const decimal = value => new Decimal(value === '' || value == null ? 0 : value);
const money = value => decimal(value).toDecimalPlaces(2, Decimal.ROUND_HALF_UP);
const sum = values => values.reduce((total, value) => total.plus(decimal(value)), new Decimal(0));

export const CHARGES = [
  { key: 'transport', label: 'Transport' },
  { key: 'labour', label: 'Labour Charge' },
  { key: 'other', label: 'Other Charge' },
];
const GST_FIELDS = ['gst_percent', ...CHARGES.map(({ key }) => `${key}_gst_percent`)];
const chargeGst = form => sum(CHARGES.map(({ key }) => money(form[`${key}_charge`]).times(decimal(form[`${key}_gst_percent`])).dividedBy(100)));

// ₹1,021.20 / ₹900: paise are shown only when there are any.
export const rupees = value => `₹${Number(value || 0).toLocaleString('en-IN', { minimumFractionDigits: Number.isInteger(Number(value || 0)) ? 0 : 2, maximumFractionDigits: 2 })}`;

export const priceBillLine = line => {
  const amount = money(decimal(line.quantity).times(decimal(line.rate)));
  const tax = money(amount.times(decimal(line.tax_percent)).dividedBy(100));
  return { amount: amount.toNumber(), tax_amount: tax.toNumber(), total_amount: amount.plus(tax).toNumber() };
};

// One rule for challan and bill: GST % is on material after discount; a charge carries GST only when the operator gives that charge its own GST %.
export const priceBill = form => {
  const subtotal = sum(form.line_items.map(line => priceBillLine(line).amount));
  const lineTax = sum(form.line_items.map(line => priceBillLine(line).tax_amount));
  const discountAmt = money(form.discount_type === 'percent'
    ? subtotal.times(decimal(form.discount_value)).dividedBy(100) : decimal(form.discount_value));
  const charges = sum(CHARGES.map(({ key }) => money(form[`${key}_charge`])));
  const onCharges = chargeGst(form);
  const gstAmt = money(subtotal.minus(discountAmt).times(decimal(form.gst_percent)).dividedBy(100).plus(onCharges));
  const chargeGstAmt = Decimal.min(money(onCharges), gstAmt);
  const grandTotal = subtotal.minus(discountAmt).plus(charges).plus(gstAmt).plus(lineTax);
  return Object.fromEntries(Object.entries({ subtotal, lineTax, discountAmt, charges, gstAmt, chargeGstAmt, materialGstAmt: gstAmt.minus(chargeGstAmt), grandTotal })
    .map(([key, value]) => [key, value.toNumber()]));
};

const number = value => Number(value) || 0;
const BOXES = ['discount_value', 'gst_percent', ...CHARGES.flatMap(({ key }) => [`${key}_charge`, `${key}_gst_percent`])];

// What is saved: every pricing box as a number (an emptied box is 0) with the amounts priceBill worked out.
export const pricedFields = (form, price) => ({ ...Object.fromEntries(BOXES.map(name => [name, number(form[name])])),
  discount_amount: price.discountAmt, gst_amount: price.gstAmt, grand_total: price.grandTotal });

// A line as it is saved: an emptied quantity / rate / tax box is 0 and the amounts are to the paisa.
export const savedLine = (line, taxed = false) => ({ ...line, quantity: number(line.quantity), rate: number(line.rate),
  ...(taxed ? { tax_percent: number(line.tax_percent), ...priceBillLine(line) } : { amount: priceBillLine(line).amount }) });

// Audit follows GST: any GST % on the entry makes it an audit entry.
export const withPricing = (form, field, value) => {
  const next = { ...form, [field]: value };
  if (GST_FIELDS.includes(field)) next.is_audit = GST_FIELDS.some(name => (parseFloat(next[name]) || 0) > 0);
  return next;
};

// GST % of each charge as saved. An entry saved before charges had their own GST % gets `legacyPercent` on the charges it carries
// (old bills taxed charges at the bill's GST %; challans and bills made from a challan never did).
export const savedChargeGst = (doc, legacyPercent = 0) => Object.fromEntries(CHARGES.map(({ key }) =>
  [`${key}_gst_percent`, doc[`${key}_gst_percent`] ?? (Number(doc[`${key}_charge`]) > 0 ? legacyPercent : 0)]));

// For a saved entry: how much of its GST is on charges, and on which ones.
export const chargeGstOf = doc => {
  const taxed = CHARGES.filter(({ key }) => Number(doc[`${key}_charge`]) > 0 && Number(doc[`${key}_gst_percent`]) > 0);
  return { amount: Decimal.min(money(chargeGst(doc)), decimal(doc.gst_amount)).toNumber(),
    label: taxed.map(({ key, label }) => `${label.replace(' Charge', '')} ${Number(doc[`${key}_gst_percent`])}%`).join(', ') };
};
