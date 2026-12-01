// Shown instead of the Yes / No when a master cannot be deleted: why, and only Close.
import React from 'react';
import { Lock } from 'lucide-react';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '../ui/dialog';

export const CannotDeleteBox = ({ open, title, message, onClose, testId }) => (
  <Dialog open={open} onOpenChange={value => { if (!value) onClose(); }}>
    <DialogContent overlayStyle={{ zIndex: 10050 }} className="z-[10051] max-w-md p-7" data-testid={testId}>
      <div className="flex items-start gap-4">
        <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-amber-50"><Lock className="h-6 w-6 text-amber-600" /></span>
        <div className="min-w-0">
          <DialogTitle className="text-lg font-extrabold leading-snug text-slate-900" data-testid={`${testId}-title`}>{title}</DialogTitle>
          <DialogDescription className="mt-2 break-words text-sm leading-relaxed text-slate-600" data-testid={`${testId}-message`}>{message}</DialogDescription>
        </div>
      </div>
      <button type="button" onClick={onClose} data-testid={`${testId}-close`}
        className="mt-2 h-14 w-full rounded-xl border border-slate-300 bg-white text-base font-bold text-slate-700 transition-colors hover:bg-slate-50">Close</button>
    </DialogContent>
  </Dialog>
);
