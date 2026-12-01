// The big Yes / No box for risky work (Delete, Unlink): Yes is red, No is plain. It closes only by No or X.
import React from 'react';
import { AlertTriangle, Loader2 } from 'lucide-react';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from './ui/dialog';

export const ConfirmYesNo = ({ open, title, message, yesLabel = 'Yes', noLabel = 'No', busy = false, onYes, onNo, testId = 'confirm-yes-no' }) => (
  <Dialog open={open} onOpenChange={value => { if (!value && !busy) onNo?.(); }}>
    <DialogContent lockClose overlayStyle={{ zIndex: 10050 }} className="z-[10051] max-w-md p-7" data-testid={testId}>
      <div className="flex items-start gap-4">
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-rose-50"><AlertTriangle className="h-6 w-6 text-rose-600" /></span>
        <div className="min-w-0">
          <DialogTitle className="text-lg font-extrabold leading-snug text-slate-900" data-testid={`${testId}-title`}>{title}</DialogTitle>
          {message && <DialogDescription className="mt-2 text-sm leading-relaxed text-slate-600" data-testid={`${testId}-message`}>{message}</DialogDescription>}
        </div>
      </div>
      <div className="mt-2 grid grid-cols-2 gap-3">
        <button type="button" disabled={busy} onClick={onNo} data-testid={`${testId}-no`}
          className="h-14 rounded-xl border border-slate-300 bg-white text-base font-bold text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-50">{noLabel}</button>
        <button type="button" disabled={busy} onClick={onYes} data-testid={`${testId}-yes`}
          className="flex h-14 items-center justify-center gap-2 rounded-xl bg-rose-600 text-base font-bold text-white transition-colors hover:bg-rose-700 disabled:opacity-60">
          {busy && <Loader2 className="h-5 w-5 animate-spin" />}{yesLabel}
        </button>
      </div>
    </DialogContent>
  </Dialog>
);
