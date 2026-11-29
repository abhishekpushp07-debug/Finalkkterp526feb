// "Slip PDF" and "Slip PDF + payments": one salary slip as a PDF, made fresh each time (never stored).
// Phones open the share sheet (WhatsApp); computers download the file.
import React, { useState } from 'react';
import { FileDown, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { deliver, fileName } from '../reports/PartyStatementButton';

const LOOK = 'inline-flex h-7 items-center gap-1 whitespace-nowrap rounded-full border border-slate-300 bg-white px-2.5 text-[11px] font-semibold text-slate-700 transition-colors duration-150 hover:border-amber-400 hover:bg-amber-50 disabled:opacity-60';
const KINDS = [{ key: 'plain', label: 'Slip PDF', payments: false }, { key: 'payments', label: 'Slip PDF + payments', payments: true }];

export const SlipPdfButtons = ({ slip, prefix = '' }) => {
  const [busy, setBusy] = useState('');
  const make = async kind => {
    setBusy(kind.key);
    try {
      const response = await api.get(`/api/salary-v2/slips/${slip.id}/pdf`, { params: kind.payments ? { payments: true } : {}, responseType: 'blob' });
      const file = new File([response.data], fileName(response.headers['content-disposition']), { type: 'application/pdf' });
      const result = await deliver(file);
      if (result === 'needs-tap') toast.success(`${slip.staff_name}: slip PDF ready`, { duration: 20000, action: { label: 'Share', onClick: () => deliver(file) } });
      if (result === 'downloaded') toast.success(`${slip.staff_name}: slip PDF downloaded`);
    } catch { toast.error('Slip PDF nahi bani. Dobara koshish karein.'); } finally { setBusy(''); }
  };
  return (
    <span className="inline-flex flex-wrap items-center gap-1.5" data-testid={`${prefix}slip-pdf-${slip.id}`}>
      {KINDS.map(kind => (
        <ScopedControl key={kind.key} type="button" policy={{ permission: 'finance.salary.view' }} onClick={() => make(kind)} disabled={!!busy}
          title={kind.payments ? 'Salary slip PDF with every payment, Paid so far and Balance' : 'Salary slip PDF: every line and the Net salary'}
          className={LOOK} data-testid={`${prefix}slip-pdf-${kind.key}-${slip.id}`}>
          {busy === kind.key ? <Loader2 size={12} className="animate-spin" aria-hidden="true" /> : <FileDown size={12} aria-hidden="true" />}{kind.label}
        </ScopedControl>
      ))}
    </span>
  );
};
