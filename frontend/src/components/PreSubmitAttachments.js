import React, { useEffect, useRef, useState } from 'react';
import { Camera, CameraOff, FileText, ImagePlus, X } from 'lucide-react';
import { toast } from 'sonner';
import { ACCEPT, PDF_ACCEPT, RAW_LIMIT, uploadDocument } from '../services/documentPipeline';
import { isInactiveSite, useSite } from '../context/SiteContext';

const MAX_FILES = 10;
const look = (compact, count) => (compact ? { pad: 'p-3', gap: count ? 'mb-3' : '', drop: 'hidden' } : { pad: 'p-5', gap: 'mb-3', drop: '' });

/** Photos picked while filling a form, uploaded right after the entry is saved; compact = one short row near the top of a form (no big drop box). */
const PreSubmitAttachments = ({ files = [], setFiles, siteId, compact = false }) => {
  const { getSiteById } = useSite();
  const siteClosed = isInactiveSite(getSiteById(siteId));
  const cameraRef = useRef(null);
  const pickRef = useRef(null);
  const pdfRef = useRef(null);
  const [previews, setPreviews] = useState([]);
  useEffect(() => { if (siteClosed && files.length) setFiles([]); }, [siteClosed, files.length, setFiles]);
  useEffect(() => {
    const next = files.map(f => ({ name: f.name, url: f.type.startsWith('image/') ? URL.createObjectURL(f) : null }));
    setPreviews(next);
    return () => next.forEach(p => p.url && URL.revokeObjectURL(p.url));
  }, [files]);

  const handleSelect = e => {
    const picked = Array.from(e.target.files || []);
    e.target.value = '';
    const room = MAX_FILES - files.length;
    if (room <= 0) { toast.error(`Maximum ${MAX_FILES} files per entry from this form`); return; }
    const valid = picked.slice(0, room).filter(file => {
      const ok = file.type.startsWith('image/') || file.type === 'application/pdf' || /\.(pdf|heic|heif)$/i.test(file.name);
      if (!ok) toast.error(`${file.name}: only photos and PDF files`);
      else if (file.size > RAW_LIMIT) toast.error(`${file.name}: file is too large`);
      return ok && file.size <= RAW_LIMIT;
    });
    if (valid.length) setFiles(prev => [...prev, ...valid]);
  };
  const removeFile = index => setFiles(prev => prev.filter((_, i) => i !== index));

  if (siteClosed) return (
    <div className="flex items-start gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-5" data-testid="pre-submit-attachments-site-inactive">
      <CameraOff className="mt-0.5 h-5 w-5 shrink-0 text-slate-500" />
      <div><h3 className="text-base font-semibold text-slate-800">Photos &amp; documents</h3>
        <p className="text-sm text-slate-600">This site is inactive. The entry will be saved, but photos cannot be added. The owner can reactivate the site to add photos.</p></div>
    </div>
  );

  return (
    <div className={`rounded-2xl border border-slate-200/90 bg-white ${look(compact).pad} shadow-[0_1px_2px_rgba(15,23,42,0.04),0_8px_24px_rgba(15,23,42,0.05)]`} data-testid="pre-submit-attachments">
      <div className={`${look(compact, files.length).gap} flex flex-wrap items-center justify-between gap-2`}>
        <div className="flex items-center gap-2">
          <Camera className="h-5 w-5 text-teal-700" />
          <h3 className="text-base font-semibold text-slate-800">Photos &amp; documents</h3>
          {files.length > 0 && <span className="rounded-full bg-teal-100 px-2 py-0.5 text-xs font-medium text-teal-700">{files.length}/{MAX_FILES}</span>}
        </div>
        <input ref={cameraRef} type="file" accept="image/*" capture="environment" className="hidden" onChange={handleSelect} data-testid="attachment-camera-input" />
        <input ref={pickRef} type="file" multiple accept={ACCEPT} className="hidden" onChange={handleSelect} data-testid="attachment-file-input" />
        <input ref={pdfRef} type="file" multiple accept={PDF_ACCEPT} className="hidden" onChange={handleSelect} data-testid="attachment-pdf-input" />
        {files.length < MAX_FILES && <div className="flex gap-2">
          <button type="button" onClick={() => cameraRef.current?.click()} data-testid="add-camera-photo-btn" className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-teal-600 to-cyan-600 px-3 py-2 text-xs font-bold text-white"><Camera className="h-3.5 w-3.5" />Take photo</button>
          <button type="button" onClick={() => pickRef.current?.click()} data-testid="add-photos-btn" className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-teal-50"><ImagePlus className="h-3.5 w-3.5" />Add files</button>
          <button type="button" onClick={() => pdfRef.current?.click()} data-testid="add-pdf-btn" className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 hover:bg-teal-50"><FileText className="h-3.5 w-3.5" />Add PDF</button>
        </div>}
      </div>
      {files.length === 0 ? (
        <button type="button" onClick={() => pickRef.current?.click()} data-testid="attachment-dropzone" className={`${look(compact).drop} w-full rounded-xl border-2 border-dashed border-slate-200 p-6 text-center transition-colors hover:border-teal-300 hover:bg-teal-50/30`}>
          <ImagePlus className="mx-auto mb-2 h-8 w-8 text-slate-300" />
          <p className="text-sm text-slate-500">Tap to add the bill / challan photo</p>
          <p className="mt-1 text-xs text-slate-400">Big phone photos are made light automatically · PDF up to 15 MB</p>
        </button>
      ) : (
        <div className="grid grid-cols-[repeat(4,minmax(0,1fr))] gap-2 sm:grid-cols-5 sm:gap-3">
          {previews.map((p, i) => (
            <div key={`${p.name}-${i}`} className="relative aspect-square overflow-hidden rounded-xl border border-slate-200 bg-slate-100" data-testid={`preview-${i}`}>
              {p.url ? <img src={p.url} alt={p.name} className="h-full w-full object-cover" /> : <div className="flex h-full w-full flex-col items-center justify-center p-2"><FileText className="mb-1 h-6 w-6 text-rose-500" /><span className="w-full truncate text-center text-xs text-slate-500">{p.name}</span></div>}
              <button type="button" onClick={() => removeFile(i)} className="absolute right-1 top-1 flex h-6 w-6 items-center justify-center rounded-full bg-rose-500 text-white opacity-90 hover:opacity-100" data-testid={`remove-preview-${i}`}><X className="h-3.5 w-3.5" /></button>
            </div>
          ))}
        </div>
      )}
      {files.length > 0 && <p className="mt-3 text-xs text-slate-500">Photos are saved to the entry right after you submit.</p>}
    </div>
  );
};

/** Upload queued files to an entry after it is created. Returns { success, failed }. */
export const uploadQueuedFiles = async (module, entityId, files, onProgress) => {
  let success = 0, failed = 0;
  for (let i = 0; i < files.length; i += 1) {
    if (onProgress) onProgress(i + 1, files.length);
    try { await uploadDocument({ module, entityId, file: files[i] }); success += 1; } catch { failed += 1; }
  }
  return { success, failed };
};

export default PreSubmitAttachments;
