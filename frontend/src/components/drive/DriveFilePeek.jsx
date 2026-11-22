import React, { useState } from 'react';
import { Download, Eye } from 'lucide-react';
import { toast } from 'sonner';
import { downloadDocument } from '../../services/documentPipeline';
import { DRIVE_CTX } from '../../services/driveApi';
import { DocumentLightbox } from '../documents/DocumentLightbox';
import { DriveThumb } from './DriveThumb';
import { canPreview, kindOf, sizeText } from './driveFormat';

// Inside the checker's window: the Drive file itself, so the checker sees what he is passing.
export const DriveFilePeek = ({ file }) => {
  const [open, setOpen] = useState(false);
  const shown = { ...file, name: file.original_name };
  const download = () => downloadDocument(DRIVE_CTX, shown).catch(() => toast.error('Download nahi hua'));
  return (
    <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3" data-testid="checking-drive-file">
      <span className="block h-20 w-24 shrink-0 overflow-hidden rounded-lg bg-white"><DriveThumb file={shown} iconClass="h-8 w-8" /></span>
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-bold text-slate-900" data-testid="checking-drive-file-name">{file.original_name}</p>
        <p className="text-xs text-slate-500">{kindOf(file).label} · {sizeText(file.size)}</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {canPreview(file) && <button type="button" onClick={() => setOpen(true)} data-testid="checking-drive-file-open" className="flex items-center gap-1.5 rounded-full bg-teal-700 px-3 py-1.5 text-xs font-bold text-white transition-colors hover:bg-teal-800"><Eye className="h-3.5 w-3.5" />File kholiye</button>}
          <button type="button" onClick={download} data-testid="checking-drive-file-download" className="flex items-center gap-1.5 rounded-full border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-100"><Download className="h-3.5 w-3.5" />Download</button>
        </div>
      </div>
      {open && <DocumentLightbox ctx={DRIVE_CTX} files={[shown]} index={0} onIndex={() => {}} onClose={() => setOpen(false)} />}
    </div>
  );
};
