import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeftRight, ChevronRight } from 'lucide-react';
import { formatReportMoney as formatCurrency } from '../../services/reportMoney';

const TONE = {
  kharcha: { label: 'Kharcha', color: '#b91c1c', bg: 'rgba(220,38,38,0.07)' },
  income: { label: 'Income', color: '#047857', bg: 'rgba(5,150,105,0.08)' },
  barabar: { label: 'Barabar', color: '#64748b', bg: 'rgba(100,116,139,0.08)' },
};

export const transferReportUrl = (siteId, otherId, period) =>
  `/reports/site-transfers?report=by-item&date_from=${period?.from || ''}&date_to=${period?.to || ''}`
  + `&source_sites=${otherId},${siteId}&dest_sites=${siteId},${otherId}`;

// One line per counterpart site: received, sent, and the net counted as kharcha or income (opens the item-wise report).
export const TransferPairs = ({ pairs, siteId, period, testId }) => {
  if (!pairs?.length) return null;
  return (
    <div data-testid={testId} style={{ marginTop: 12, marginLeft: 10, padding: '10px 12px', borderRadius: 12, background: 'rgba(15,23,42,0.03)', border: '1px solid rgba(15,23,42,0.06)' }}>
      <p style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 9, fontWeight: 800, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.1em', margin: '0 0 8px' }}>
        <ArrowLeftRight style={{ width: 11, height: 11 }} />Site transfer · har site ke saath
      </p>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        {pairs.map(p => {
          const tone = TONE[p.counted_as] || TONE.barabar;
          return (
            <Link key={p.site_id} to={transferReportUrl(siteId, p.site_id, period)} data-testid={`${testId}-${p.site_id}`}
              style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 10px', borderRadius: 10, background: '#fff',
                border: '1px solid rgba(15,23,42,0.07)', textDecoration: 'none', transition: 'background-color 0.15s' }}>
              <span style={{ flex: 1, minWidth: 0, display: 'flex', flexWrap: 'wrap', alignItems: 'center', columnGap: 14, rowGap: 4 }}>
                <span style={{ flexBasis: '100%', fontSize: 11, fontWeight: 800, color: '#0f172a', overflowWrap: 'anywhere' }}>{p.site}</span>
                <span style={{ fontSize: 10, color: '#475569', whiteSpace: 'nowrap' }}>Aaya <b data-testid={`${testId}-${p.site_id}-received`}>{formatCurrency(p.received)}</b></span>
                <span style={{ fontSize: 10, color: '#475569', whiteSpace: 'nowrap' }}>Bheja <b data-testid={`${testId}-${p.site_id}-sent`}>{formatCurrency(p.sent)}</b></span>
                <span data-testid={`${testId}-${p.site_id}-net`} style={{ fontSize: 10, fontWeight: 800, color: tone.color, background: tone.bg, borderRadius: 8, padding: '3px 7px', whiteSpace: 'nowrap' }}>
                  {tone.label} {formatCurrency(p.net)}
                </span>
              </span>
              <ChevronRight style={{ width: 12, height: 12, color: '#94a3b8', flexShrink: 0 }} />
            </Link>
          );
        })}
      </div>
    </div>
  );
};
