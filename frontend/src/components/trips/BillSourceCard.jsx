import React from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock } from 'lucide-react';

const BOOKS = { kiraya: '/kiraya-register', fees: '/fee-register' };
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

// Where a bill that is its own source (agreement month, fee entry) is changed; null for every other bill.
export const billSourceUrl = bill => {
  if (bill?.agreement_id && BOOKS[bill.agreement_model]) return `${BOOKS[bill.agreement_model]}?view=agreements&agreement=${bill.agreement_id}`;
  if (bill?.source === 'fee_entry') return `/fee-register?open=${bill.id}`;
  if (bill?.source === 'govt_demand') return `/govt-demand?open=${bill.id}`;
  return null;
};

export const BillSourceCard = ({ bill }) => {
  const url = billSourceUrl(bill);
  if (!url) return null;
  const month = bill.agreement_month ? `${MONTHS[+bill.agreement_month.slice(5, 7) - 1]} ${bill.agreement_month.slice(0, 4)}` : '';
  return (
    <div className="glass-card border-l-4 border-sky-400 bg-sky-50/40 p-4" data-testid="bill-source-card">
      <h2 className="flex items-center gap-2 text-base font-semibold text-slate-800"><CalendarClock className="h-4 w-4 text-sky-700" />
        {bill.agreement_id ? `Agreement ${bill.agreement_no} · ${month}` : bill.source === 'govt_demand' ? `Govt demand · ${bill.govt_kind_label || ''}` : `Fee entry · ${bill.fee_work || ''}`}</h2>
      <p className="mt-1 text-xs text-slate-600">{bill.agreement_id ? "Yeh mahina agreement se apne aap bana. Rakam agreement screen ke 'Edit' se badalti hai (wajah ke saath)." : bill.source === 'govt_demand' ? "Yeh govt demand khud bill hai. Badlaav Govt Demand screen me 'Edit' se (wajah ke saath)." : "Yeh fee entry khud bill hai. Badlaav Fee Register me 'Edit' se (wajah ke saath)."}{' '}
        <Link to={url} className="font-semibold text-sky-800 hover:underline" data-testid="bill-source-link">Wahan kholo</Link></p>
    </div>
  );
};
