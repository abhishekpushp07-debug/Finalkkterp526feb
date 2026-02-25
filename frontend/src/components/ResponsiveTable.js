import React, { useState } from 'react';
import { ChevronDown, ChevronRight, MessageSquare } from 'lucide-react';

/**
 * ResponsiveTable — Mobile-first table component
 * - Desktop (>=768px): Standard table with horizontal scroll + sticky first column
 * - Mobile (<768px): Card-based layout with expandable details
 * 
 * Props:
 *   columns: [{ key, label, priority (1=always, 2=tablet+, 3=desktop only), align, render, className }]
 *   data: array of row objects
 *   keyField: unique key field name (default 'id')
 *   emptyMessage: string
 *   testIdPrefix: string for data-testid
 *   onRowClick: optional (row) => void
 *   footer: optional ReactNode
 */
export const ResponsiveTable = ({
  columns = [],
  data = [],
  keyField = 'id',
  emptyMessage = 'No data found',
  testIdPrefix = 'table',
  onRowClick,
  footer,
  remarkKey = null,
}) => {
  const [expandedRows, setExpandedRows] = useState(new Set());

  const toggleRow = (id) => {
    setExpandedRows(prev => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  const priorityCols = (maxPriority) => columns.filter(c => (c.priority || 1) <= maxPriority);
  const mobileCols = priorityCols(1);
  const hiddenOnMobile = columns.filter(c => (c.priority || 1) > 1);

  const getCellValue = (row, col) => {
    if (col.render) return col.render(row);
    return row[col.key] ?? '-';
  };

  if (data.length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-slate-400" data-testid={`${testIdPrefix}-empty`}>
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className="bg-white border border-slate-200 rounded-xl overflow-hidden" data-testid={`${testIdPrefix}-container`}>
      {/* Desktop Table */}
      <div className="hidden md:block overflow-x-auto">
        <table className="w-full text-sm" data-testid={`${testIdPrefix}-desktop`}>
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50">
              {columns.map(col => (
                <th
                  key={col.key}
                  className={`py-3 px-4 text-xs font-semibold text-slate-500 uppercase whitespace-nowrap ${col.align === 'right' ? 'text-right' : 'text-left'} ${col.className || ''} ${(col.priority || 1) >= 3 ? 'hidden lg:table-cell' : ''}`}
                >
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, i) => (
              <tr
                key={row[keyField] || i}
                className={`border-b border-slate-100 hover:bg-slate-50 ${onRowClick ? 'cursor-pointer' : ''}`}
                onClick={() => onRowClick?.(row)}
                data-testid={`${testIdPrefix}-row-${i}`}
              >
                {columns.map((col, ci) => (
                  <td
                    key={col.key}
                    className={`py-3 px-4 ${col.align === 'right' ? 'text-right' : 'text-left'} ${col.className || ''} ${(col.priority || 1) >= 3 ? 'hidden lg:table-cell' : ''}`}
                  >
                    {getCellValue(row, col)}
                    {ci === 0 && remarkKey && row[remarkKey] && (
                      <div className="flex items-start gap-1 mt-1">
                        <MessageSquare className="w-3 h-3 text-slate-400 flex-shrink-0 mt-0.5" />
                        <span className="text-xs text-slate-500 truncate max-w-[280px] leading-snug">{row[remarkKey]}</span>
                      </div>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Mobile Card View */}
      <div className="md:hidden divide-y divide-slate-100" data-testid={`${testIdPrefix}-mobile`}>
        {data.map((row, i) => {
          const rowId = row[keyField] || i;
          const isExpanded = expandedRows.has(rowId);
          return (
            <div key={rowId} className="p-3" data-testid={`${testIdPrefix}-card-${i}`}>
              {/* Primary info row */}
              <div
                className="flex items-center justify-between gap-2"
                onClick={() => hiddenOnMobile.length > 0 && toggleRow(rowId)}
              >
                <div className="flex-1 min-w-0">
                  {mobileCols.map((col, ci) => (
                    <div key={col.key} className={ci === 0 ? 'font-medium text-slate-800 truncate' : 'text-sm text-slate-500'}>
                      {getCellValue(row, col)}
                    </div>
                  ))}
                  {remarkKey && row[remarkKey] && (
                    <div className="flex items-start gap-1 mt-1">
                      <MessageSquare className="w-3 h-3 text-slate-400 flex-shrink-0 mt-0.5" />
                      <span className="text-xs text-slate-500 truncate leading-snug">{row[remarkKey]}</span>
                    </div>
                  )}
                </div>
                {hiddenOnMobile.length > 0 && (
                  <button className="p-1 text-slate-400 shrink-0">
                    {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                  </button>
                )}
              </div>

              {/* Expanded details */}
              {isExpanded && hiddenOnMobile.length > 0 && (
                <div className="mt-2 pt-2 border-t border-slate-100 grid grid-cols-2 gap-x-4 gap-y-1.5 text-sm">
                  {hiddenOnMobile.map(col => (
                    <div key={col.key}>
                      <span className="text-xs text-slate-400 uppercase">{col.label}</span>
                      <div className="text-slate-700">{getCellValue(row, col)}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Footer */}
      {footer && (
        <div className="px-4 py-3 border-t border-slate-200 bg-slate-50">
          {footer}
        </div>
      )}
    </div>
  );
};

/**
 * SkeletonTable — Loading state for tables
 */
export const SkeletonTable = ({ rows = 5, cols = 4 }) => (
  <div className="bg-white border border-slate-200 rounded-xl overflow-hidden animate-pulse" data-testid="skeleton-table">
    <div className="hidden md:block">
      <div className="border-b border-slate-200 bg-slate-50 p-4 flex gap-4">
        {Array.from({ length: cols }).map((_, i) => (
          <div key={i} className="h-3 bg-slate-200 rounded flex-1" />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="p-4 flex gap-4 border-b border-slate-100">
          {Array.from({ length: cols }).map((_, j) => (
            <div key={j} className="h-4 bg-slate-100 rounded flex-1" />
          ))}
        </div>
      ))}
    </div>
    <div className="md:hidden">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="p-4 border-b border-slate-100 space-y-2">
          <div className="h-4 bg-slate-200 rounded w-3/4" />
          <div className="h-3 bg-slate-100 rounded w-1/2" />
        </div>
      ))}
    </div>
  </div>
);

export default ResponsiveTable;
