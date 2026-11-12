import React, { useEffect, useState } from 'react';
import { ledgerAPI, formatDate } from '../../services/api';
import { formatLedgerMoney as formatCurrency } from './ledgerFormat';
import { SourceRecordLink } from '../reports/SourcePositionReport';
import { ScopedControl } from '../access/ScopedControl';

export const ledgerSourcePath = entry => ({ bill: '/bills/', payment: '/payments/', challan: '/challans/',
  opening: '/settings/opening-balances?source_id=', party: '/parties/', loan: '/loans?source=', salary_slip: '/salary/slips?source=',
  staff_advance: '/advances?source=' }[entry.entity_type] || '') + entry.entity_id;
const amountOf = d => d.grand_total ?? d.total_amount ?? d.salary_entitlement ?? d.principal_amount ?? d.amount ?? d.opening_balance;

export const LedgerSourceDetails = ({ entry, onClose }) => {
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    ledgerAPI.getSource(entry.entity_type, entry.entity_id).then(response => {
      const source = response.data?.entry || response.data?.slip || response.data?.advance || response.data?.[entry.entity_type] || response.data;
      if (!source || typeof source !== 'object' || !source.id) throw new Error('Invalid source response');
      if (active) setDetail(source);
    }).catch(e => { if (active) setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Source details unavailable'); });
    return () => { active = false; };
  }, [entry.entity_id, entry.entity_type]);
  const id = entry.row_id;
  return <div className="p-4 border-l-4 border-teal-600 bg-teal-50/40 text-sm" data-testid={`ledger-detail-${id}`}>
    <div className="flex flex-wrap justify-between gap-2 mb-3">
      <strong className="break-all" data-testid={`ledger-detail-reference-${id}`}>{entry.ref_no}</strong>
      <ScopedControl policy={{ action: 'local' }} type="button" data-testid={`ledger-detail-close-${id}`} onClick={onClose} className="text-slate-500 hover:text-slate-900">Close</ScopedControl>
    </div>
    {error ? <p role="alert" data-testid={`ledger-detail-error-${id}`}>{error}</p> : !detail ? <p role="status">Loading source…</p> : <>
      <dl className="grid grid-cols-2 sm:grid-cols-3 gap-3">
        {Object.entries({ Date: formatDate(entry.date), 'Original amount': formatCurrency(amountOf(detail)),
          ...(detail.retention_amount != null ? { Retention: formatCurrency(detail.retention_amount) } : {}),
          ...(detail.withholding_amount != null ? { Withholding: formatCurrency(detail.withholding_amount) } : {}),
          Debit: formatCurrency(entry.debit), Credit: formatCurrency(entry.credit),
          ...(entry.effect_amount != null ? { 'Event amount': formatCurrency(entry.effect_amount) } : {}) }).map(([key, value]) =>
          <div key={key} className="min-w-0"><dt className="text-xs text-slate-500">{key}</dt><dd className="break-words" data-testid={`ledger-detail-${id}-${key.toLowerCase().replace(/ /g, '-')}`}>{value}</dd></div>)}
      </dl>
      <p className="my-3 text-xs break-all" data-testid={`ledger-detail-source-${id}`}>Source: {entry.entity_id}</p>
      <SourceRecordLink type={entry.entity_type} id={entry.entity_id} testId={`ledger-detail-open-${id}`} />
      {entry.reversal_of && <div className="mt-3 flex flex-wrap items-center gap-2" data-testid={`ledger-reversal-lineage-${id}`}>
        <span className="text-xs text-slate-600">Reverses:</span>
        <SourceRecordLink type="payment" id={entry.reversal_of} testId={`ledger-reversed-payment-${id}`} />
      </div>}
    </>}
  </div>;
};