// The automatic monthly book: whether its link is mailed, and the copies still kept.
import React from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock } from 'lucide-react';
import { fmt } from './bookFormat';

export const MonthlyBook = ({ monthly, busy, onOpen }) => (
  <div className="flex flex-col gap-3 rounded-2xl border border-[#E7D9B5] bg-[#FBF6E9] px-4 py-3.5 lg:flex-row lg:items-center lg:justify-between" data-testid="ub-monthly">
    <div className="flex min-w-0 items-start gap-3">
      <CalendarClock className="mt-0.5 h-5 w-5 shrink-0 text-[#9A7A32]" />
      <p className="min-w-0 text-sm text-slate-700">
        <b className="block text-slate-900">Monthly book</b>
        <span data-testid="ub-monthly-status">
          {monthly.mail_on ? 'On the 1st of every month the financial year so far is prepared by itself and its link is mailed to the Owner. Each book is kept for three months.'
            : <>Not switched on. Save an email in <Link to="/owner-alerts" className="font-bold text-teal-700 underline" data-testid="ub-monthly-settings">Owner Alerts</Link> and keep “Monthly Universal Report” on.</>}
        </span>
      </p>
    </div>
    {monthly.books.length > 0 && (
      <div className="flex shrink-0 flex-wrap gap-2" data-testid="ub-monthly-books">
        {monthly.books.map(book => (
          <button key={book.id} type="button" disabled={busy} onClick={() => onOpen(book.id)} title={`${book.period} · prepared ${book.prepared}`} data-testid={`ub-monthly-open-${book.month}`}
            className="rounded-full bg-[#101B3F] px-3.5 py-2 text-xs font-bold text-white transition-colors hover:bg-[#1B2A5C] disabled:opacity-50">
            Open {fmt(`${book.month}-01`, 'date').slice(3)}
          </button>
        ))}
      </div>
    )}
  </div>
);
