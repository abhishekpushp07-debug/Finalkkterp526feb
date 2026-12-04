import { File as FileIcon, FileSpreadsheet, FileText, Image as ImageIcon } from 'lucide-react';

export const sizeText = (bytes) => {
  let n = Number(bytes) || 0;
  for (const unit of ['B', 'KB', 'MB', 'GB']) {
    if (n < 1024 || unit === 'GB') return unit === 'B' ? `${n} B` : `${n.toFixed(1)} ${unit}`;
    n /= 1024;
  }
  return '';
};

export const whenText = iso => (iso ? new Date(iso).toLocaleString('en-IN', {
  timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true,
}) : '');

const KINDS = {
  photo: { label: 'Photo', icon: ImageIcon, tone: 'bg-sky-50 text-sky-600' },
  pdf: { label: 'PDF', icon: FileText, tone: 'bg-rose-50 text-rose-600' },
  excel: { label: 'Excel', icon: FileSpreadsheet, tone: 'bg-emerald-50 text-emerald-600' },
  word: { label: 'Word', icon: FileText, tone: 'bg-indigo-50 text-indigo-600' },
};
export const kindOf = file => KINDS[file.kind] || { label: 'File', icon: FileIcon, tone: 'bg-slate-100 text-slate-600' };
export const canPreview = file => ['photo', 'pdf'].includes(file.kind);

export const CHECK = {
  checked: { label: 'Checked', chip: 'bg-emerald-100 text-emerald-800' },
  rejected: { label: 'Reject hui', chip: 'bg-red-100 text-red-800' },
  flagged: { label: '2nd Opinion', chip: 'bg-amber-100 text-amber-900' },
  unchecked: { label: 'Check baaki', chip: 'bg-slate-100 text-slate-600' },
};
