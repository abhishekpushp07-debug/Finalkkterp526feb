import React from 'react';
import { Link } from 'react-router-dom';
import { Undo2 } from 'lucide-react';

export const PaymentCancelState = ({ payment }) => {
  if (payment.reversal_id) {
    return (
      <div className="p-3 rounded-lg flex items-start gap-2 text-sm bg-red-50 text-red-700 border border-red-200" data-testid="payment-cancelled-banner">
        <Undo2 className="w-4 h-4 mt-0.5 shrink-0" />
        <span>This payment is cancelled. <Link to={`/payments/${payment.reversal_id}`} className="underline font-medium" data-testid="payment-cancelled-link">Open the cancel entry</Link></span>
      </div>
    );
  }
  if (payment.source_module === 'payment_reversal') {
    return (
      <div className="p-3 rounded-lg flex items-start gap-2 text-sm bg-amber-50 text-amber-800 border border-amber-200" data-testid="payment-contra-banner">
        <Undo2 className="w-4 h-4 mt-0.5 shrink-0" />
        <span>This entry cancels an earlier payment. <Link to={`/payments/${payment.source_payment_id}`} className="underline font-medium" data-testid="payment-contra-original-link">Open the original payment</Link></span>
      </div>
    );
  }
  return null;
};
