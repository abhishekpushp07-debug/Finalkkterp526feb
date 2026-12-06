import React, { useState, useCallback, useEffect, memo } from 'react';
import { ChevronDown, ChevronRight, MessageSquare } from 'lucide-react';

let VirtualList;
try {
  VirtualList = require('react-window').List;
} catch {
  VirtualList = null;
}

const ROW_HEIGHT = 44;

/**
 * ResponsiveTable — Mobile-first table with optional virtualization
 *
 * Virtualization Safe Mode:
 * - List pages (items/parties): useVirtualization=false (default). Pagination max=200 = 60fps.
 * - Ledger/statements: useVirtualization=true. No lucide-react in virtual rows (CSS-only badges).
 * - Auto-fallback: if virtualization errors → standard table + toast.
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
  useVirtualization = false,
  desktopColumns = null,   // optional compact columns for laptop / desktop; phone cards keep `columns`
}) => {
  const [expandedRows, setExpandedRows] = useState(new Set());
  const [virtualFailed, setVirtualFailed] = useState(false);
  const [desktop, setDesktop] = useState(() => typeof window !== 'undefined' && window.matchMedia('(min-width: 768px)').matches);
  useEffect(() => {
    const media = window.matchMedia('(min-width: 768px)');
    const changed = event => setDesktop(event.matches);
    media.addEventListener('change', changed);
    return () => media.removeEventListener('change', changed);
  }, []);

  const toggleRow = (id) => {
    setExpandedRows(prev => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  const wide = desktopColumns || columns;
  const fitted = wide.some(c => c.width);
  const priorityCols = (maxPriority) => columns.filter(c => (c.priority || 1) <= maxPriority);
  const mobileCols = priorityCols(1);
  const hiddenOnMobile = columns.filter(c => (c.priority || 1) > 1);

  const getCellValue = (row, col) => {
    if (col.render) return col.render(row);
    return row[col.key] ?? '-';
  };

  // Safe text-only value for virtual rows (no React component renderers / lucide icons)
  const getSafeValue = (row, col) => {
    const val = row[col.key];
    if (val === null || val === undefined) return '-';
    if (typeof val === 'object') return JSON.stringify(val);
    return String(val);
  };

  const shouldVirtualize = useVirtualization && !virtualFailed && VirtualList && data.length > 200;
  const listHeight = Math.min(data.length * ROW_HEIGHT, Math.max(400, typeof window !== 'undefined' ? window.innerHeight - 280 : 600));

  // Virtual row renderer: text-only, NO lucide-react, CSS-only badges
  const VirtualRow = useCallback(({ index, style }) => {
    const row = data[index];
    if (!row) return null;
    return (
      <div
        style={{ ...style, display: 'flex', alignItems: 'center', borderBottom: '1px solid rgba(0,0,0,0.04)' }}
        className={`hover:bg-slate-50 ${onRowClick ? 'cursor-pointer' : ''}`}
        onClick={() => onRowClick?.(row)}
        data-testid={`${testIdPrefix}-vrow-${index}`}
      >
        {wide.map((col) => (
          <div
            key={col.key}
            style={{ flex: '1 1 0', minWidth: 80, padding: '0 16px', fontSize: 13, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', textAlign: col.align === 'right' ? 'right' : 'left' }}
            className={`${col.className || ''} ${(col.priority || 1) >= 3 ? 'hidden lg:flex' : ''}`}
          >
            {getSafeValue(row, col)}
          </div>
        ))}
      </div>
    );
  }, [data, wide, onRowClick, testIdPrefix]);

  // Error handler for virtualization
  const handleVirtualError = useCallback(() => {
    setVirtualFailed(true);
    console.warn('[ResponsiveTable] Virtualization failed, falling back to standard table');
  }, []);

  // Keep hook order stable when filtering between populated and empty results.
  if (data.length === 0) return <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-slate-400" data-testid={`${testIdPrefix}-empty`}>{emptyMessage}</div>;

  return (
    <div className="bg-white border border-slate-200 rounded-xl overflow-hidden" data-testid={`${testIdPrefix}-container`}>
      {/* Desktop Table */}
      {desktop && <div className="overflow-x-auto">
        {/* Sticky Header */}
        <div className="flex border-b border-slate-200 bg-slate-50" style={{ minHeight: 40, alignItems: 'center' }}>
          {wide.map(col => (
            <div
              key={col.key}
              style={{ flex: col.width ? `0 0 ${col.width}` : '1 1 0', minWidth: col.width ? 0 : 80, padding: '0 16px', fontSize: 10, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', textAlign: col.align === 'right' ? 'right' : 'left' }}
              className={`${col.className || ''} ${(col.priority || 1) >= 3 ? 'hidden lg:flex' : ''}`}
            >
              {col.label}
            </div>
          ))}
        </div>
        {/* Virtualized or standard body */}
        {shouldVirtualize ? (
          <VirtualErrorBoundary onError={handleVirtualError}>
            <VirtualList
              height={listHeight}
              width="100%"
              itemCount={data.length}
              itemSize={ROW_HEIGHT}
              overscanCount={10}
            >
              {VirtualRow}
            </VirtualList>
          </VirtualErrorBoundary>
        ) : (
          <table className={`w-full text-sm ${fitted ? 'table-fixed' : ''}`} data-testid={`${testIdPrefix}-desktop`}>
            <thead className="sr-only">
              <tr>{wide.map(col => <th key={col.key} style={col.width ? { width: col.width } : undefined}>{col.label}</th>)}</tr>
            </thead>
            <tbody>
              {data.map((row, i) => (
                <tr
                  key={row[keyField] || i}
                  className={`border-b border-slate-100 hover:bg-slate-50 ${onRowClick ? 'cursor-pointer' : ''}`}
                  onClick={() => onRowClick?.(row)}
                  data-testid={`${testIdPrefix}-row-${i}`}
                >
                  {wide.map((col, ci) => (
                    <td
                      key={col.key}
                      style={col.width ? { width: col.width } : undefined}
                      className={`py-3 px-4 ${col.width ? 'break-words align-top' : ''} ${col.align === 'right' ? 'text-right' : 'text-left'} ${col.className || ''} ${(col.priority || 1) >= 3 ? 'hidden lg:table-cell' : ''}`}
                    >
                      {getCellValue(row, col)}
                      {ci === 0 && remarkKey && row[remarkKey] && (
                        <div className="flex items-start gap-1 mt-1">
                          <MessageSquare className="w-3 h-3 text-slate-400 flex-shrink-0 mt-0.5" />
                          <span className="text-xs text-slate-500 line-clamp-2 leading-snug">{row[remarkKey]}</span>
                        </div>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>}

      {/* Mobile Card View */}
      {!desktop && <div className="divide-y divide-slate-100" data-testid={`${testIdPrefix}-mobile`}>
        {data.map((row, i) => {
          const rowId = row[keyField] || i;
          const isExpanded = expandedRows.has(rowId);
          return (
            <div key={rowId} className="p-3" data-testid={`${testIdPrefix}-card-${i}`}>
              <div
                className="flex items-center justify-between gap-2"
                onClick={() => hiddenOnMobile.length > 0 && toggleRow(rowId)}
              >
                <div className="flex-1 min-w-0">
                  {mobileCols.map((col, ci) => (
                    <div key={col.key} className={ci === 0 ? 'font-medium text-slate-800 break-words' : 'text-sm text-slate-500'}>
                      {getCellValue(row, col)}
                    </div>
                  ))}
                  {remarkKey && row[remarkKey] && (
                    <div className="flex items-start gap-1 mt-1">
                      <MessageSquare className="w-3 h-3 text-slate-400 flex-shrink-0 mt-0.5" />
                      <span className="text-xs text-slate-500 line-clamp-2 leading-snug">{row[remarkKey]}</span>
                    </div>
                  )}
                </div>
                {hiddenOnMobile.length > 0 && (
                  <button type="button" data-access-action="local" aria-label={isExpanded ? 'Collapse row details' : 'Expand row details'} aria-expanded={isExpanded} data-testid={`${testIdPrefix}-expand-${rowId}`} onClick={event => { event.stopPropagation(); toggleRow(rowId); }} className="tap-32 justify-center p-1 text-slate-400 shrink-0">
                    {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                  </button>
                )}
              </div>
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
      </div>}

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
 * VirtualErrorBoundary — Catches crashes in virtualized rendering
 * Falls back to null and triggers onError callback.
 */
class VirtualErrorBoundary extends React.Component {
  state = { hasError: false };
  static getDerivedStateFromError() { return { hasError: true }; }
  componentDidCatch(error) {
    console.error('[VirtualErrorBoundary] Caught:', error);
    this.props.onError?.();
  }
  render() {
    if (this.state.hasError) return null;
    return this.props.children;
  }
}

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
