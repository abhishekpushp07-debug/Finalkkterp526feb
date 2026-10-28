import React from 'react';
import { formatCurrency } from '../../services/api';

export const formatWPValue = (value, key = '') => {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'object') return JSON.stringify(value);
  if (typeof value !== 'number') return String(value);
  if (key.endsWith('_pct')) return `${value.toLocaleString('en-IN')}%`;
  if (/(?:_amt|_amount|_cost|_consumption)$/.test(key) || key === 'variance') return formatCurrency(value);
  return value.toLocaleString('en-IN', { maximumFractionDigits: 3 });
};

export const WPReportTable = ({ rows = [] }) => {
  const columns = [...new Set(rows.flatMap(row => Object.keys(row)))].filter(key => key !== 'id' && !key.endsWith('_id') && key !== 'source_ids');
  if (!rows.length) return <p data-testid="wp-report-empty">No records for this selection.</p>;
  return <>
    <table className="hidden md:table w-full table-fixed text-xs border-collapse" data-testid="wp-report-table">
      <thead><tr>{columns.map(key => <th key={key} className="p-2 text-left break-words border-b" data-testid={`wp-column-${key}`}>{key.replace(/_/g, ' ')}</th>)}</tr></thead>
      <tbody>{rows.map((row, index) => <tr key={index} className="border-b align-top">{columns.map(key => <td key={key} className="p-2 [overflow-wrap:anywhere]" data-testid={`wp-row-${index}-${key}`}>{formatWPValue(row[key], key)}</td>)}</tr>)}</tbody>
    </table>
    <div className="md:hidden space-y-4" data-testid="wp-report-mobile-rows">
      {rows.map((row, index) => <dl key={index} className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)] gap-2 py-3 border-b">
        {columns.map(key => <React.Fragment key={key}><dt className="text-xs text-slate-500 break-words">{key.replace(/_/g, ' ')}</dt><dd className="text-sm [overflow-wrap:anywhere]" data-testid={`wp-mobile-row-${index}-${key}`}>{formatWPValue(row[key], key)}</dd></React.Fragment>)}
      </dl>)}
    </div>
  </>;
};