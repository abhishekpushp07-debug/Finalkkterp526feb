import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ChevronRight, FileText, FolderPlus, Home, Loader2, Lock, Upload } from 'lucide-react';
import { toast } from 'sonner';
import { PDF_ACCEPT, downloadDocument } from '../../services/documentPipeline';
import { DRIVE_ACCEPT, DRIVE_CTX, apiError, driveBrowse, makeFolder, removeItem, renameItem, uploadDriveFile } from '../../services/driveApi';
import { DocumentLightbox } from '../documents/DocumentLightbox';
import { UploadQueue } from '../documents/UploadQueue';
import { Button } from '../ui/button';
import { NameDialog, RemoveDialog } from './DriveDialogs';
import { FileCard, FolderCard } from './DriveFileCard';
import { canPreview } from './driveFormat';

// One file after another, so a slow phone line never fights itself; a failed file can be tried again on its own.
const useUploads = (root, folderId, onDone) => {
  const [queue, setQueue] = useState([]);
  const patch = (key, changes) => setQueue(q => q.map(item => (item.key === key ? { ...item, ...changes } : item)));
  const run = useCallback(async (item) => {
    patch(item.key, { stage: 'preparing', pct: 2, error: null });
    try {
      const result = await uploadDriveFile({ root, folderId, file: item.file, onProgress: p => patch(item.key, p) });
      patch(item.key, { stage: result.duplicate ? 'duplicate' : 'done', pct: 100 });
      onDone();
    } catch (error) { patch(item.key, { stage: 'failed', error: apiError(error, 'File upload nahi hui') }); }
  }, [root, folderId, onDone]);
  const add = (files) => {
    const items = [...files].map((file, i) => ({ key: `${Date.now()}-${i}`, name: file.name, file, stage: 'waiting', pct: 0,
      preview: (file.type || '').startsWith('image/') ? URL.createObjectURL(file) : null }));
    setQueue(q => [...q, ...items]);
    items.reduce((chain, item) => chain.then(() => run(item)), Promise.resolve());
  };
  return { queue, add, retry: run, dismiss: key => setQueue(q => q.filter(item => item.key !== key)) };
};

const Crumbs = ({ data, onHome, onRoot, onFolder }) => (
  <nav className="flex min-w-0 flex-wrap items-center gap-1 text-sm" aria-label="Folder ka rasta" data-testid="drive-crumbs">
    <button type="button" onClick={onHome} data-testid="drive-crumb-home" className="flex items-center gap-1.5 rounded-lg px-2 py-1 font-semibold text-slate-600 transition-colors hover:bg-slate-100"><Home className="h-4 w-4" />Drive</button>
    <ChevronRight className="h-4 w-4 text-slate-400" />
    <button type="button" onClick={onRoot} data-testid="drive-crumb-root" className="rounded-lg px-2 py-1 font-bold text-slate-900 transition-colors hover:bg-slate-100">{data.root.name}</button>
    {data.crumbs.map(crumb => (
      <React.Fragment key={crumb.id}>
        <ChevronRight className="h-4 w-4 text-slate-400" />
        <button type="button" onClick={() => onFolder(crumb.id)} data-testid={`drive-crumb-${crumb.id}`} className="max-w-[14rem] truncate rounded-lg px-2 py-1 font-bold text-slate-900 transition-colors hover:bg-slate-100">{crumb.name}</button>
      </React.Fragment>
    ))}
  </nav>
);

export const DriveBrowser = ({ root, folderId, onHome, onFolder, onChanged }) => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [naming, setNaming] = useState(null);   // { kind: 'new' | 'folder' | 'file', item }
  const [removing, setRemoving] = useState(null);
  const [busy, setBusy] = useState(false);
  const [viewer, setViewer] = useState(null);
  const [dragging, setDragging] = useState(false);
  const input = useRef(null);
  const pdfInput = useRef(null);
  const load = useCallback(() => driveBrowse(root, folderId).then(d => { setData(d); setError(''); })
    .catch(e => setError(apiError(e, 'Folder nahi khula'))), [root, folderId]);
  useEffect(() => { setData(null); load(); }, [load]);
  const refresh = useCallback(() => { load(); onChanged(); }, [load, onChanged]);
  const uploads = useUploads(root, folderId, refresh);

  const act = async (work, done) => {
    setBusy(true);
    try { const result = await work(); toast.success(result.message); done(); refresh(); }
    catch (e) { toast.error(apiError(e, 'Kaam nahi hua. Dobara koshish kijiye.')); }
    finally { setBusy(false); }
  };
  const saveName = name => (naming.kind === 'new'
    ? act(() => makeFolder(root, folderId, name), () => setNaming(null))
    : act(() => renameItem(naming.kind, naming.item.id, name), () => setNaming(null)));
  const download = file => downloadDocument(DRIVE_CTX, file).catch(() => toast.error('Download nahi hua'));
  const open = (file) => {
    if (!canPreview(file)) { download(file); return; }
    const shown = data.files.filter(canPreview);
    setViewer({ files: shown, index: shown.findIndex(f => f.id === file.id) });
  };
  const drop = (event) => {
    event.preventDefault(); setDragging(false);
    if (data?.can.add && event.dataTransfer.files?.length) uploads.add(event.dataTransfer.files);
  };

  if (error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="drive-browse-error">{error}</p>;
  if (!data) return <div className="flex items-center gap-2 py-10 text-sm text-slate-500" data-testid="drive-browse-loading"><Loader2 className="h-4 w-4 animate-spin" />Folder khul raha hai…</div>;
  const empty = !data.folders.length && !data.files.length;
  return (
    <section className="space-y-5" data-testid="drive-browser" onDragOver={e => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={drop}>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3">
        <Crumbs data={data} onHome={onHome} onRoot={() => onFolder(null)} onFolder={onFolder} />
        {data.can.add && (
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => setNaming({ kind: 'new' })} data-testid="drive-new-folder-btn"><FolderPlus className="mr-2 h-4 w-4" />Naya folder</Button>
            <input ref={input} type="file" multiple accept={DRIVE_ACCEPT} className="hidden" data-testid="drive-file-input"
              onChange={e => { const files = [...(e.target.files || [])]; e.target.value = ''; if (files.length) uploads.add(files); }} />
            <Button onClick={() => input.current?.click()} data-testid="drive-upload-btn" className="bg-teal-700 text-white hover:bg-teal-800"><Upload className="mr-2 h-4 w-4" />File daaliye</Button>
            <input ref={pdfInput} type="file" multiple accept={PDF_ACCEPT} className="hidden" data-testid="drive-pdf-input"
              onChange={e => { const files = [...(e.target.files || [])]; e.target.value = ''; if (files.length) uploads.add(files); }} />
            <Button variant="outline" onClick={() => pdfInput.current?.click()} data-testid="drive-pdf-btn"><FileText className="mr-2 h-4 w-4" />PDF daaliye</Button>
          </div>
        )}
      </div>
      {data.root.note && <p className="flex items-center gap-2 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-900" data-testid="drive-readonly-note"><Lock className="h-4 w-4 shrink-0" />{data.root.note}</p>}
      {data.can.add && <p className="text-xs text-slate-500" data-testid="drive-accept-note">Photo, PDF, Excel aur Word · ek file {data.max_mb} MB tak · file yahan kheenchkar bhi chhod sakte hain. Har file ke saath daalne wale ka naam jata hai aur woh Checking me bhi aati hai.</p>}
      <UploadQueue queue={uploads.queue} onRetry={uploads.retry} onDismiss={uploads.dismiss} />
      {dragging && data.can.add && <div className="rounded-2xl border-2 border-dashed border-teal-500 bg-teal-50 px-4 py-8 text-center text-sm font-bold text-teal-800">File yahan chhodiye</div>}
      {data.folders.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3" data-testid="drive-folder-list">
          {data.folders.map(folder => <FolderCard key={folder.id} folder={folder} can={data.can} onOpen={f => onFolder(f.id)}
            onRename={item => setNaming({ kind: 'folder', item })} onRemove={item => setRemoving({ kind: 'folder', id: item.id, name: item.name })} />)}
        </div>
      )}
      {data.files.length > 0 && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5" data-testid="drive-file-list">
          {data.files.map(file => <FileCard key={file.id} file={file} can={data.can} onOpen={open} onDownload={download}
            onRename={item => setNaming({ kind: 'file', item })} onRemove={item => setRemoving({ kind: 'file', id: item.id, name: item.name })} />)}
        </div>
      )}
      {empty && <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-12 text-center text-sm text-slate-600" data-testid="drive-empty">Yeh folder abhi khali hai.{data.can.add ? ' "File daaliye" dabakar pehli file rakhiye.' : ''}</p>}
      <NameDialog open={Boolean(naming)} busy={busy} initial={naming?.item?.name || ''} onSave={saveName} onClose={() => setNaming(null)}
        title={naming?.kind === 'new' ? 'Naya folder' : 'Naam badliye'}
        hint={naming?.kind === 'new' ? `"${data.crumbs.at(-1)?.name || data.root.name}" ke andar banega.` : 'Naya naam likhiye. Kisne badla, yeh History me likha jayega.'} />
      <RemoveDialog target={removing} busy={busy} onClose={() => setRemoving(null)}
        onConfirm={() => act(() => removeItem(removing.kind, removing.id), () => setRemoving(null))} />
      {viewer && <DocumentLightbox ctx={DRIVE_CTX} files={viewer.files} index={viewer.index} onIndex={index => setViewer(v => ({ ...v, index }))} onClose={() => setViewer(null)} />}
    </section>
  );
};
