import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { AlertDialog, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '../ui/alert-dialog';
import { Button } from '../ui/button';

// Audit A21: stock came or went between the count and its approval — the approver decides, nothing is adjusted silently.
export const StockMovedDialog = ({ moved, onCancel, onAccept }) => (
  <AlertDialog open={!!moved} onOpenChange={open => { if (!open) onCancel(); }}>
    <AlertDialogContent className="max-w-lg" data-testid="stock-moved-dialog">
      <AlertDialogHeader>
        <AlertDialogTitle className="flex items-center gap-2"><AlertTriangle className="h-5 w-5 text-amber-600" />Count ke baad stock badla hai</AlertDialogTitle>
        <AlertDialogDescription>
          Ginti ke baad in cheezon ka system stock badal gaya (maal aaya ya gaya). Agar ginti us maal se pehle hui thi, to ginti ka farq hi lagayein.
          Agar woh maal ginti me pehle se shamil tha, to dobara ginti karein.
        </AlertDialogDescription>
      </AlertDialogHeader>
      <ul className="max-h-56 overflow-auto rounded-lg border border-slate-200 divide-y divide-slate-100 text-sm" data-testid="stock-moved-items">
        {(moved?.items || []).map((m, i) => (
          <li key={`${m.item_name}-${i}`} className="flex items-center justify-between gap-3 px-3 py-2" data-testid={`stock-moved-item-${i}`}>
            <span className="min-w-0 truncate font-medium text-slate-800">{m.item_name} <span className="text-xs text-slate-400">{m.unit}</span></span>
            <span className="shrink-0 tabular-nums text-xs text-slate-600">ginti ke waqt {m.at_count} → ab {m.now} · farq {m.variance_qty > 0 ? '+' : ''}{m.variance_qty}</span>
          </li>
        ))}
      </ul>
      <AlertDialogFooter>
        <Button variant="outline" onClick={onCancel} data-testid="stock-moved-cancel">Rukiye, dobara ginti</Button>
        <Button className="bg-amber-600 hover:bg-amber-700" onClick={onAccept} data-testid="stock-moved-accept">Ginti ka farq lagao</Button>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
);
