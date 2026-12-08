// Owner 1J.2: ticking "CA Master Book dekhna" also ticks "Payment dekhna" at that moment; it can still be removed after.
const CA = 'finance.audit_book.view';
const PAY = 'finance.payment.view';

export const withCaPayment = (before, next, alsoHave = []) => (
  next.includes(CA) && !before.includes(CA) && !next.includes(PAY) && !alsoHave.includes(PAY) ? [...next, PAY] : next
);
