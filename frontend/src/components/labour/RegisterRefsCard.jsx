import React from 'react';
import { Link } from 'react-router-dom';
import { HardHat } from 'lucide-react';
import { formatCurrency, formatDate } from '../../services/api';

// Bill made from Labour Register entries: which entries, each opens in the register.
export const RegisterRefsCard = ({ refs, title = 'Labour Register entries', path = '/labour-register', testId = 'bill-register-refs' }) => (
  <div className="glass-card border-l-4 border-amber-400 bg-amber-50/40 p-4" data-testid={testId}>
    <div className="mb-2 flex items-center gap-2">
      <HardHat className="h-5 w-5 text-amber-700" />
      <h2 className="text-base font-semibold text-slate-800">{title} ({refs.length})</h2>
    </div>
    <p className="mb-2 text-xs text-slate-600">Is bill ki line aur rakam inhi entries se bani hai; yahan badalti nahi.</p>
    <div className="divide-y divide-amber-100 rounded-lg bg-white">
      {refs.map(r => (
        <div key={r.entry_id} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
          <Link to={`${path}?open=${r.entry_id}`} className="font-semibold text-amber-800 hover:underline" data-testid={`${testId.replace(/s$/, '')}-${r.entry_id}`}>{r.entry_no}</Link>
          <span className="text-slate-500">{formatDate(r.entry_date)}{[r.vehicle_no, r.route, r.thing_no, r.meter && `meter ${r.meter}`].filter(Boolean).map(t => ` · ${t}`).join('')}</span>
          <span className="font-bold tabular-nums">{formatCurrency(r.amount)}</span>
        </div>
      ))}
    </div>
  </div>
);
