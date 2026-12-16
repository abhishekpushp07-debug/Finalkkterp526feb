// W-32 (16 Dec 2026): the "Total Supplier Bills" card = bills + bina-bill challan; this report's Bill Value also carries the opening due.
import React from 'react';

const NAMES = { bills: 'Bills', challans: 'Bina-bill challan', opening: 'Opening due' };
const inr = v => `₹${Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export const BillPartsNote = ({ parts, testId = 'supplier-agg-bill-parts' }) => {
  const shown = Object.entries(parts || {}).filter(([, v]) => Math.round((v || 0) * 100) !== 0);
  if (!shown.length) return null;
  return (
    <p data-testid={testId} style={{ margin: '-4px 0 12px', fontSize: 12, color: '#475569', lineHeight: 1.5 }}>
      <b>Bill Value ka hissa:</b> {shown.map(([k, v]) => `${NAMES[k] || k} ${inr(v)}`).join(' · ')}
      {' · '}<b>Card "Total Supplier Bills"</b> = Bills + Bina-bill challan = {inr((parts.bills || 0) + (parts.challans || 0))} (opening due card me nahi)
    </p>);
};
