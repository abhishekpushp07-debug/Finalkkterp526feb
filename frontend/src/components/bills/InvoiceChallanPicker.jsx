import React from 'react';
import { formatCurrency, formatDate } from '../../services/api';

// Un-billed challans of one supplier, grouped by site; tick one or many.
export const InvoiceChallanPicker = ({ rows, chosen, onToggle, onAll }) => {
  const bySite = rows.reduce((acc, r) => { (acc[r.site_id] ||= []).push(r); return acc; }, {});
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200" data-testid="si-picker">
      <div className="flex items-center justify-between bg-slate-50 px-3 py-2 text-xs font-bold text-slate-600">
        <label className="flex items-center gap-2"><input type="checkbox" checked={rows.length > 0 && chosen.size === rows.length} onChange={onAll} data-testid="si-all" />Sab chuno</label>
        <span data-testid="si-chosen-count">{chosen.size} / {rows.length} chuni</span>
      </div>
      <div className="max-h-80 overflow-y-auto">
        {Object.entries(bySite).map(([siteId, list]) => (
          <div key={siteId} data-testid={`si-site-${siteId}`}>
            <p className="sticky top-0 bg-white/95 px-3 py-1.5 text-[11px] font-black uppercase tracking-wider text-sky-800 backdrop-blur">{list[0].site_name || '—'} · {list.length}</p>
            {list.map(c => (
              <label key={c.id} className="flex cursor-pointer items-start gap-3 border-t border-slate-100 px-3 py-2.5 text-sm transition-colors hover:bg-sky-50/60" data-testid={`si-challan-${c.id}`}>
                <input type="checkbox" className="mt-1" checked={chosen.has(c.id)} onChange={() => onToggle(c.id)} data-testid={`si-check-${c.id}`} />
                <span className="min-w-0 flex-1">
                  <span className="font-bold text-slate-900">{c.company_challan_no || c.challan_no}</span>
                  <span className="text-slate-500"> · {formatDate(c.challan_date)}</span>
                  <span className="block truncate font-mono text-xs text-slate-500">{c.challan_no}{c.vehicle_no ? ` · ${c.vehicle_no}` : ''}{c.billed_amount > 0 ? ` · pehle bill ${formatCurrency(c.billed_amount)}` : ''}</span>
                </span>
                <span className="whitespace-nowrap font-black tabular-nums">{formatCurrency(c.remaining_amount)}</span>
              </label>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};
