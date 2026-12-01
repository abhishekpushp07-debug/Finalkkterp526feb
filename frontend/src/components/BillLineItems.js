import React from 'react';
import { formatLedgerMoney as formatCurrency } from './ledger/ledgerFormat';
import { formatRate } from '../services/reportMoney';

export const BillLineItems = ({ items = [] }) => (
  <>
    <div className="md:hidden divide-y divide-slate-100" data-testid="bill-lines-mobile">
      {items.map((item, index) => (
        <div key={index} className="p-4 min-w-0" data-testid={`bill-line-mobile-${index}`}>
          <p className="font-semibold break-words" data-testid={`bill-item-name-mobile-${index}`}>{item.item_name}</p>
          <dl className="flex flex-wrap gap-y-3 mt-3 text-sm">
            {[
              ['Quantity', `${item.quantity} ${item.unit || ''}`], ['Rate', formatRate(item.rate)],
              ['Amount', formatCurrency(item.amount)], ['Tax rate', `${item.tax_percent || 0}%`],
              ['Tax', formatCurrency(item.tax_amount || 0)], ['Total', formatCurrency(item.total_amount ?? item.amount)],
            ].map(([label, value]) => <div key={label} className="w-1/2 min-w-0 pr-2"><dt className="text-slate-500">{label}</dt><dd className="font-medium break-words" data-testid={`bill-line-${index}-${label.toLowerCase().replace(' ', '-')}-mobile`}>{value}</dd></div>)}
          </dl>
        </div>
      ))}
    </div>
    <div className="hidden md:block">
      <table className="w-full table-glossy" data-testid="bill-lines-desktop">
        <thead><tr><th>#</th><th>Item</th><th>Unit</th><th className="text-right">Qty</th><th className="text-right">Rate</th><th className="text-right">Amount</th><th className="text-right">Tax %</th><th className="text-right">Tax</th><th className="text-right">Total</th></tr></thead>
        <tbody>{items.map((item, index) => <tr key={index} data-testid={`bill-line-desktop-${index}`}>
          <td>{index + 1}</td><td className="font-medium break-words">{item.item_name}</td><td>{item.unit || '-'}</td>
          <td className="text-right">{item.quantity}</td><td className="text-right">{formatRate(item.rate)}</td><td className="text-right">{formatCurrency(item.amount)}</td>
          <td className="text-right">{item.tax_percent || 0}%</td><td className="text-right">{formatCurrency(item.tax_amount || 0)}</td><td className="text-right font-medium">{formatCurrency(item.total_amount ?? item.amount)}</td>
        </tr>)}</tbody>
      </table>
    </div>
  </>
);