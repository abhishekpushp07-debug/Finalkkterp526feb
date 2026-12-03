// "Sheet PDF": one theka on one A4 page (work, contractor, Fixed + milestones, every rate with dates, two signatures).
// Made fresh each time, never stored. Phones open the share sheet (WhatsApp); computers download the file.
import React, { useState } from 'react';
import { FileDown, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../../services/managedAxios';
import { ScopedControl } from '../../access/ScopedControl';
import { deliver, fileName } from '../../reports/PartyStatementButton';
import { errText } from '../lrKit';

const LOOK = 'inline-flex h-8 items-center gap-1 whitespace-nowrap rounded-md border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-700 transition-colors duration-150 hover:border-amber-400 hover:bg-amber-50 disabled:opacity-60';

export const readError = async e => {
  try { return { response: { data: JSON.parse(await e.response.data.text()) } }; } catch { return e; }
};

export const ThekaPdfButton = ({ theka }) => {
  const [busy, setBusy] = useState(false);
  const make = async () => {
    setBusy(true);
    try {
      const response = await api.get(`/api/labour-register/subcontracts/${theka.id}/pdf`, { responseType: 'blob' });
      const file = new File([response.data], fileName(response.headers['content-disposition']), { type: 'application/pdf' });
      const result = await deliver(file);
      if (result === 'needs-tap') toast.success('Subcontract sheet ready', { duration: 20000, action: { label: 'Share', onClick: () => deliver(file) } });
      if (result === 'downloaded') toast.success('Subcontract sheet downloaded');
    } catch (e) { toast.error(errText(await readError(e), 'Subcontract sheet nahi bani. Dobara koshish kariye.')); } finally { setBusy(false); }
  };
  return (
    <ScopedControl type="button" policy={{ permission: 'operations.labour_register.export' }} onClick={make} disabled={busy}
      title="Subcontract sheet PDF: rates, Fixed, milestones and signature space" className={LOOK} data-testid={`sc-theka-pdf-${theka.id}`}>
      {busy ? <Loader2 size={13} className="animate-spin" aria-hidden="true" /> : <FileDown size={13} aria-hidden="true" />}Sheet PDF
    </ScopedControl>
  );
};
