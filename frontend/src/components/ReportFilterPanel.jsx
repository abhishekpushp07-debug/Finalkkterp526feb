import React, { useState, useCallback } from 'react';
import { siteLabel } from '../context/SiteContext';
import { Filter, Calendar } from 'lucide-react';
import { MultiSelectDropdown } from './MultiSelectDropdown';
import { ServerSelect } from './ServerSelect';
import { FloatCard } from './Theme.jsx';
import { todayIST } from '../utils/istDate';

/**
 * ReportFilterPanel — Universal filter panel for ALL report pages.
 * All report pages MUST use this for site/party/date filters.
 * Enforced by report_shell_guard.py CI gate.
 *
 * Props:
 *   -- Site filter --
 *   sites:             {id, name}[] — list of sites
 *   selectedSites:     string[]     — selected site IDs
 *   onSitesChange:     (string[]) => void
 *
 *   -- Party filter (optional) --
 *   showParty:         boolean (default false)
 *   partyEndpoint:     string (default "/api/masters/smart/parties")
 *   partyParams:       object (extra params to party search)
 *   selectedParty:     string — selected party_id
 *   onPartyChange:     (string) => void
 *   partyLabel:        string (default "Party")
 *
 *   -- Date range (optional) --
 *   showDate:          boolean (default true); asOf: boolean — an "as on" report: only the To date (no From, no presets)
 *   dateFrom:          string (YYYY-MM-DD)
 *   dateTo:            string (YYYY-MM-DD)
 *   onDateFromChange:  (string) => void
 *   onDateToChange:    (string) => void
 *
 *   -- Extra filters (optional) --
 *   extraFilters:      ReactNode — additional filter controls rendered inline
 *
 *   -- Actions --
 *   onApply:           () => void — called on Apply click
 *   onReset:           () => void — called on Reset click (optional)
 *   applyColor:        string (default "#0d9488")
 *
 *   -- Layout --
 *   palette:           PALETTE[n] — color accent
 *   testId:            string (default "report-filter-panel")
 *
 * CONTRACT RULE: This component only changes UI. Backend param keys
 * never change here — they are set by the caller via onXxxChange handlers.
 * ui_contract_guard enforces this upstream.
 */

const today = () => todayIST();
const fyStart = () => {
  const n = new Date();
  const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1;
  return `${y}-04-01`;
};
const monthStart = () => {
  const n = new Date();
  return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, '0')}-01`;
};

const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from: fyStart(),    to: today() }) },
  { label: 'This Month', get: () => ({ from: monthStart(), to: today() }) },
  { label: 'All Time',   get: () => ({ from: '',           to: '' }) },
];

export const ReportFilterPanel = ({
  // Site
  sites = [],
  selectedSites = [],
  onSitesChange,
  // Party
  showParty = false,
  partyEndpoint = '/api/masters/smart/parties',
  partyParams = { limit: 80 },
  selectedParty = '',
  onPartyChange,
  partyLabel = 'Party',
  partyPlaceholder = 'All Parties',
  // Date
  showDate = true, asOf = false,
  dateFrom = '',
  dateTo = '',
  onDateFromChange,
  onDateToChange,
  onPreset,
  // Extra
  extraFilters,
  // Actions
  onApply,
  onReset,
  applyColor = '#0d9488',
  // Layout
  palette,
  testId = 'report-filter-panel',
}) => {
  const [dateExpanded, setDateExpanded] = useState(false);
  const accentColor = palette?.accent || applyColor;
  const shadowRgb = palette?.shadow || '13,148,136';

  const handlePreset = useCallback((preset) => {
    const { from, to } = preset.get();
    onDateFromChange?.(from); onDateToChange?.(to); onPreset?.(preset.label);   // R-BUG-625: a page may read a preset its own way
  }, [onDateFromChange, onDateToChange, onPreset]);

  return (
    <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
      data-testid={testId}>
      <div style={{ padding: '14px 16px' }}>

        {/* ── Row 1: Site + Party + Extra + Date Toggle + Apply ── */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'flex-end' }}>

          {/* Site multi-select */}
          {sites.length > 0 && (
            <div style={{ minWidth: 160 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Site</label>
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))}
                selected={selectedSites}
                onChange={v => onSitesChange?.(v)}
                placeholder="All Sites"
                allLabel="All Sites"
                data-testid="report-filter-site"
              />
            </div>
          )}

          {/* Party search (if enabled) */}
          {showParty && (
            <div style={{ minWidth: 200 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>{partyLabel}</label>
              <ServerSelect
                endpoint={partyEndpoint}
                params={partyParams}
                responseKey="parties"
                value={selectedParty}
                onValueChange={v => onPartyChange?.(v)}
                placeholder={partyPlaceholder}
                testId="report-filter-party"
              />
            </div>
          )}

          {/* Extra filters slot */}
          {extraFilters}

          {/* Date range toggle */}
          {showDate && (
            <button
              onClick={() => setDateExpanded(e => !e)}
              data-testid="report-filter-date-toggle"
              style={{
                display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px',
                fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer',
                background: dateExpanded ? 'rgba(124,58,237,0.08)' : 'transparent',
                border: '1px solid rgba(124,58,237,0.2)',
                alignSelf: 'flex-end',
              }}>
              <Calendar style={{ width: 12, height: 12 }} />
              Date {dateExpanded ? '▲' : '▼'}
            </button>
          )}

          {/* Apply */}
          <button
            onClick={onApply}
            data-testid="report-filter-apply"
            style={{
              display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px',
              fontSize: 11, fontWeight: 700, color: accentColor, borderRadius: 8, cursor: 'pointer',
              background: `rgba(${shadowRgb},0.08)`,
              border: `1px solid rgba(${shadowRgb},0.2)`,
              alignSelf: 'flex-end',
            }}>
            <Filter style={{ width: 13, height: 13 }} />Apply
          </button>
        </div>

        {/* ── Row 2: Date range (collapsible) ── */}
        {showDate && dateExpanded && (
          <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
            {/* Presets */}
            {!asOf && <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {DATE_PRESETS.map(p => {
                const preset = p.get();
                const active = dateFrom === preset.from && dateTo === preset.to;
                return (
                  <button key={p.label}
                    onClick={() => handlePreset(p)}
                    data-testid={`report-date-preset-${p.label.replace(' ', '-').toLowerCase()}`}
                    style={{
                      padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700,
                      cursor: 'pointer', border: 'none',
                      background: active ? '#7c3aed' : '#f1f5f9',
                      color: active ? '#fff' : '#64748b',
                    }}>
                    {p.label}
                  </button>
                );
              })}
            </div>}
            {/* Custom date inputs */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              {!asOf && <><label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>From</label>
              <input type="date" value={dateFrom}
                onChange={e => onDateFromChange?.(e.target.value)}
                data-testid="report-filter-from-date"
                style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} /></>}
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }} data-testid="report-filter-to-label">{asOf ? 'As on' : 'To'}</label>
              <input type="date" value={dateTo}
                onChange={e => onDateToChange?.(e.target.value)}
                data-testid="report-filter-to-date"
                style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            {/* Reset */}
            {onReset && (
              <button onClick={onReset}
                data-testid="report-filter-reset"
                style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: `rgba(${shadowRgb},0.08)`, color: accentColor, border: 'none' }}>
                Reset
              </button>
            )}
          </div>
        )}
      </div>
    </FloatCard>
  );
};

export default ReportFilterPanel;
