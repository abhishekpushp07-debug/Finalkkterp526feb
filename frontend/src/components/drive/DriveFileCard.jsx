import React from 'react';
import { Link } from 'react-router-dom';
import { Download, Folder, History, PencilLine, Trash2 } from 'lucide-react';
import { historyLink } from '../tracking/entryLinks';
import { DriveThumb } from './DriveThumb';
import { CHECK, kindOf, sizeText, whenText } from './driveFormat';

const Act = ({ label, onClick, testId, tone = 'text-slate-600 hover:bg-slate-100', children }) => (
  <button type="button" onClick={onClick} aria-label={label} title={label} data-testid={testId}
    className={`flex h-8 w-8 items-center justify-center rounded-lg transition-colors ${tone}`}>{children}</button>
);

export const FolderCard = ({ folder, can, onOpen, onRename, onRemove }) => (
  <div className="group flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3 transition-colors hover:border-amber-300" data-testid={`drive-folder-${folder.id}`}>
    <button type="button" onClick={() => onOpen(folder)} data-testid={`drive-folder-open-${folder.id}`} className="flex min-w-0 flex-1 items-center gap-3 text-left">
      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-amber-100 text-amber-600"><Folder className="h-6 w-6" /></span>
      <span className="min-w-0">
        <span className="block truncate text-sm font-bold text-slate-900">{folder.name}</span>
        <span className="block truncate text-xs text-slate-500">{folder.files} file{folder.created_by_name ? ` · ${folder.created_by_name} ne banaya` : ''}</span>
      </span>
    </button>
    {can.rename && <Act label="Naam badliye" onClick={() => onRename(folder)} testId={`drive-folder-rename-${folder.id}`}><PencilLine className="h-4 w-4" /></Act>}
    {can.delete && <Act label="Folder hataiye" onClick={() => onRemove(folder)} testId={`drive-folder-remove-${folder.id}`} tone="text-red-600 hover:bg-red-50"><Trash2 className="h-4 w-4" /></Act>}
  </div>
);

export const FileCard = ({ file, can, place, onOpen, onDownload, onRename, onRemove }) => {
  const check = CHECK[file.checked_status] || CHECK.unchecked;
  return (
    <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={`drive-file-${file.id}`}>
      <button type="button" onClick={() => onOpen(file)} data-testid={`drive-file-open-${file.id}`} aria-label={`${file.name} kholiye`}
        className="relative block aspect-[4/3] w-full overflow-hidden bg-slate-100">
        <DriveThumb file={file} />
        <span className={`absolute left-2 top-2 rounded-full px-2 py-0.5 text-[10px] font-bold ${check.chip}`} data-testid={`drive-file-check-${file.id}`}>{check.label}</span>
      </button>
      <div className="flex min-w-0 flex-1 flex-col gap-1 p-3">
        <p className="truncate text-sm font-bold text-slate-900" title={file.name} data-testid={`drive-file-name-${file.id}`}>{file.name}</p>
        <p className="text-xs text-slate-500">{kindOf(file).label} · {sizeText(file.size)}</p>
        {place && <p className="truncate text-xs font-semibold text-teal-700">{place}</p>}
        <p className="truncate text-xs text-slate-600" data-testid={`drive-file-by-${file.id}`}>Daali: <b>{file.uploaded_by_name || '—'}</b> · {whenText(file.uploaded_at)}</p>
        {file.renamed_by_name && <p className="truncate text-xs text-slate-500">Naam badla: {file.renamed_by_name} · {whenText(file.renamed_at)}</p>}
        {file.checked_by_name && <p className="truncate text-xs text-emerald-700">Check ki: {file.checked_by_name} · {whenText(file.checked_at)}</p>}
        <div className="mt-auto flex items-center gap-1 pt-2">
          <Act label="Download" onClick={() => onDownload(file)} testId={`drive-file-download-${file.id}`}><Download className="h-4 w-4" /></Act>
          {can.rename && <Act label="Naam badliye" onClick={() => onRename(file)} testId={`drive-file-rename-${file.id}`}><PencilLine className="h-4 w-4" /></Act>}
          <Link to={historyLink('uploaded_files', file.id)} title="Is file ki poori history" data-testid={`drive-file-history-${file.id}`}
            className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-600 transition-colors hover:bg-slate-100"><History className="h-4 w-4" /></Link>
          {can.delete && <span className="ml-auto"><Act label="File hataiye" onClick={() => onRemove(file)} testId={`drive-file-remove-${file.id}`} tone="text-red-600 hover:bg-red-50"><Trash2 className="h-4 w-4" /></Act></span>}
        </div>
      </div>
    </div>
  );
};
