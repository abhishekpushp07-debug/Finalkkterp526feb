import React from 'react';

const pct = (part, whole) => `${((part * 100) / whole).toFixed(2)}%`;

// G2: the govt GST cut is always typed by hand; this line only says what % it is.
export const GstCutHint = ({ cut, gross, raGst }) => {
  const c = Number(cut) || 0, g = Number(gross) || 0, t = Number(raGst) || 0;
  if (!(c > 0 && g > 0)) return null;
  return (
    <p className="text-xs text-slate-500" data-testid="receipt-gst-cut-hint">
      = final gross ka {pct(c, g)}{t > 0 && g > t ? ` · bina GST rakam ka ${pct(c, g - t)}` : ''}
    </p>
  );
};
