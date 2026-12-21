import React, { useCallback, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import PreSubmitAttachments, { uploadQueuedFiles } from '../PreSubmitAttachments';

/** Optional photos picked on a create form; call saveTo(module, id) right after the entry is saved. */
export function useFormPhotos() {
  const [files, setFiles] = useState([]);
  const [progress, setProgress] = useState(null);
  const saveTo = useCallback(async (module, entityId) => {
    if (!files.length) return;
    if (!entityId) { toast.warning('Entry saved, but photos could not be linked — add them from the entry page'); return; }
    setProgress({ current: 0, total: files.length });
    try {
      const result = await uploadQueuedFiles(module, entityId, files, (current, total) => setProgress({ current, total }));
      if (result.failed) toast.warning(`${result.success} photos saved, ${result.failed} failed — add them again from the entry`);
      else if (result.success) toast.success(`${result.success} photo${result.success === 1 ? '' : 's'} attached`);
      setFiles([]);
    } finally { setProgress(null); }
  }, [files]);
  return { files, setFiles, progress, saveTo };
}

export const FormPhotos = ({ photos, siteId, compact }) => (
  <>
    <PreSubmitAttachments files={photos.files} setFiles={photos.setFiles} siteId={siteId} compact={compact} />
    {photos.progress && (
      <div className="fixed inset-0 z-[10060] flex items-center justify-center bg-black/50" data-testid="form-photos-progress">
        <div className="mx-4 w-full max-w-xs rounded-2xl bg-white p-8 text-center shadow-2xl">
          <Loader2 className="mx-auto mb-4 h-10 w-10 animate-spin text-teal-500" />
          <p className="text-lg font-semibold text-slate-800">Uploading photos</p>
          <p className="mt-1 text-sm text-slate-500">{photos.progress.current} of {photos.progress.total}</p>
        </div>
      </div>
    )}
  </>
);

export default FormPhotos;
