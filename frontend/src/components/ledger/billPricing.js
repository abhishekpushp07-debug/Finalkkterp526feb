import Decimal from 'decimal.js';

const decimal = value => new Decimal(value === '' || value == null ? 0 : value);
const money = value => decimal(value).toDecimalPlaces(2, Decimal.ROUND_HALF_UP);
const sum = values => values.reduce((total, value) => total.plus(decimal(value)), new Decimal(0));

export const priceBillLine = line => {
  const amount = money(decimal(line.quantity).times(decimal(line.rate)));
  const tax = money(amount.times(decimal(line.tax_percent)).dividedBy(100));
  return { amount: amount.toNumber(), tax_amount: tax.toNumber(), total_amount: amount.plus(tax).toNumber() };
};

export const priceBill = form => {
  const subtotal = sum(form.line_items.map(line => priceBillLine(line).amount));
  const lineTax = sum(form.line_items.map(line => priceBillLine(line).tax_amount));
  const discountAmt = money(form.discount_type === 'percent'
    ? subtotal.times(decimal(form.discount_value)).dividedBy(100) : decimal(form.discount_value));
  const charges = sum(['transport_charge', 'labour_charge', 'other_charge'].map(key => money(form[key])));
  const gstAmt = money(subtotal.minus(discountAmt).plus(charges).times(decimal(form.gst_percent)).dividedBy(100));
  const grandTotal = subtotal.minus(discountAmt).plus(charges).plus(gstAmt).plus(lineTax);
  return Object.fromEntries(Object.entries({ subtotal, lineTax, discountAmt, charges, gstAmt, grandTotal })
    .map(([key, value]) => [key, value.toNumber()]));
};