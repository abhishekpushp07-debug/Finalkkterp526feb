import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { downloadDocument } from '../../services/documentPipeline';
import { DRIVE_CTX, apiError, driveSearch } from '../../services/driveApi';
import { DocumentLightbox } from '../documents/DocumentLightbox';
import { FileCard } from './DriveFileCard';
import { canPreview } from './driveFormat';

const NO_ACTIONS = { rename: false, delete: false };

// Files by name across every folder this person may open; rename and delete happen inside the folder itself.
export const DriveSearch = ({ query, onPlace }) => {
  const [state, setState] = useState({ files: null, error: '' });
  const [viewer, setViewer] = useState(null);
  useEffect(() => {
    let live = true;
    setState({ files: null, error: '' });
    driveSearch(query).then(d => live && setState({ files: d.files, error: '' })).catch(e => live && setState({ files: [], error: apiError(e, 'Khoj nahi hui') }));
    return () => { live = false; };
  }, [query]);
  const download = file => downloadDocument(DRIVE_CTX, file).catch(() => toast.error('Download nahi hua'));
  const open = (file) => {
    if (!canPreview(file)) { download(file); return; }
    const shown = state.files.filter(canPreview);
    setViewer({ files: shown, index: shown.findIndex(f => f.id === file.id) });
  };
  if (!state.files) return <div className="flex items-center gap-2 py-10 text-sm text-slate-500" data-testid="drive-search-loading"><Loader2 className="h-4 w-4 animate-spin" />Dhoondh rahe hain…</div>;
  if (state.error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="drive-search-error">{state.error}</p>;
  return (
    <section className="space-y-3" data-testid="drive-search-results">
      <h2 className="text-base font-black text-slate-900 md:text-lg">"{query}" ke liye {state.files.length} file mili</h2>
      {!state.files.length && <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-12 text-center text-sm text-slate-600" data-testid="drive-search-empty">Is naam ki koi file nahi mili.</p>}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
        {state.files.map(file => (
          <div key={file.id} className="flex flex-col gap-1.5">
            <FileCard file={file} can={NO_ACTIONS} place={[file.root_name, file.folder_name].filter(Boolean).join(' / ')} onOpen={open} onDownload={download} />
            <button type="button" onClick={() => onPlace(file.root, file.folder_id)} data-testid={`drive-search-goto-${file.id}`}
              className="rounded-full border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50">Folder kholiye</button>
          </div>
        ))}
      </div>
      {viewer && <DocumentLightbox ctx={DRIVE_CTX} files={viewer.files} index={viewer.index} onIndex={index => setViewer(v => ({ ...v, index }))} onClose={() => setViewer(null)} />}
    </section>
  );
};
