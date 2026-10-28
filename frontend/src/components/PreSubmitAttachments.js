import React, { useRef, useState } from 'react';
import { Camera, X, Image as ImageIcon, Loader2, AlertCircle } from 'lucide-react';
import { Button } from './ui/button';
import { toast } from 'sonner';

const MAX_FILES = 5;
const MAX_SIZE_MB = 5;
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf'];

// Compress image client-side to keep uploads fast
const compressImage = (file, maxWidth = 1200, quality = 0.7) => {
  return new Promise((resolve) => {
    if (!file.type.startsWith('image/') || file.type === 'image/gif') {
      resolve(file);
      return;
    }
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new window.Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        const scale = Math.min(1, maxWidth / img.width);
        canvas.width = img.width * scale;
        canvas.height = img.height * scale;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        canvas.toBlob((blob) => {
          resolve(blob ? new window.File([blob], file.name, { type: 'image/jpeg' }) : file);
        }, 'image/jpeg', quality);
      };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
  });
};

/**
 * Pre-submit attachment picker. Selected files are held in state (not uploaded).
 * Parent calls `getFiles()` after entity creation to get files for upload.
 *
 * Props:
 *   files: File[] state from parent
 *   setFiles: setter
 */
const PreSubmitAttachments = ({ files = [], setFiles }) => {
  const inputRef = useRef(null);
  const [previews, setPreviews] = useState([]);

  const handleSelect = async (e) => {
    const selected = Array.from(e.target.files || []);
    if (!selected.length) return;

    const remaining = MAX_FILES - files.length;
    if (remaining <= 0) {
      toast.error(`Maximum ${MAX_FILES} files allowed`);
      return;
    }

    const toAdd = selected.slice(0, remaining);
    const validFiles = [];

    for (const file of toAdd) {
      if (!ALLOWED_TYPES.includes(file.type)) {
        toast.error(`${file.name}: Only images and PDFs allowed`);
        continue;
      }
      if (file.size > MAX_SIZE_MB * 1024 * 1024) {
        toast.error(`${file.name}: Max ${MAX_SIZE_MB}MB`);
        continue;
      }
      const compressed = await compressImage(file);
      validFiles.push(compressed);

      // Generate preview for images
      if (compressed.type.startsWith('image/')) {
        const url = URL.createObjectURL(compressed);
        setPreviews(prev => [...prev, { name: compressed.name, url }]);
      } else {
        setPreviews(prev => [...prev, { name: compressed.name, url: null }]);
      }
    }

    if (validFiles.length) {
      setFiles(prev => [...prev, ...validFiles]);
    }
    if (inputRef.current) inputRef.current.value = '';
  };

  const removeFile = (index) => {
    const p = previews[index];
    if (p?.url) URL.revokeObjectURL(p.url);
    setFiles(prev => prev.filter((_, i) => i !== index));
    setPreviews(prev => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="glass-card p-5" data-testid="pre-submit-attachments">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Camera className="w-5 h-5 text-slate-600" />
          <h3 className="text-base font-semibold text-slate-800">
            Photos & Attachments
          </h3>
          {files.length > 0 && (
            <span className="text-xs font-medium bg-teal-100 text-teal-700 px-2 py-0.5 rounded-full">
              {files.length}/{MAX_FILES}
            </span>
          )}
        </div>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept="image/*,.pdf"
          className="hidden"
          onChange={handleSelect}
          data-testid="attachment-file-input"
        />
        {files.length < MAX_FILES && (
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => inputRef.current?.click()}
            data-testid="add-photos-btn"
          >
            <Camera className="w-4 h-4 mr-2" />
            Add Photos
          </Button>
        )}
      </div>

      {files.length === 0 ? (
        <div
          className="border-2 border-dashed border-slate-200 rounded-xl p-6 text-center cursor-pointer hover:border-teal-300 hover:bg-teal-50/30 transition-colors"
          onClick={() => inputRef.current?.click()}
          data-testid="attachment-dropzone"
        >
          <ImageIcon className="w-8 h-8 text-slate-300 mx-auto mb-2" />
          <p className="text-sm text-slate-400">Tap to add photos or documents</p>
          <p className="text-xs text-slate-300 mt-1">Max {MAX_FILES} files, {MAX_SIZE_MB}MB each</p>
        </div>
      ) : (
        <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-3">
          {previews.map((p, i) => (
            <div key={i} className="relative group aspect-square rounded-xl overflow-hidden bg-slate-100 border border-slate-200" data-testid={`preview-${i}`}>
              {p.url ? (
                <img src={p.url} alt={p.name} className="w-full h-full object-cover" />
              ) : (
                <div className="w-full h-full flex flex-col items-center justify-center p-2">
                  <AlertCircle className="w-6 h-6 text-slate-400 mb-1" />
                  <span className="text-xs text-slate-400 text-center truncate w-full">{p.name}</span>
                </div>
              )}
              <button
                type="button"
                onClick={() => removeFile(i)}
                className="absolute top-1 right-1 w-6 h-6 bg-red-500 text-white rounded-full flex items-center justify-center opacity-80 hover:opacity-100 transition-opacity"
                data-testid={`remove-preview-${i}`}
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}

          {files.length < MAX_FILES && (
            <div
              className="aspect-square rounded-xl border-2 border-dashed border-slate-200 flex items-center justify-center cursor-pointer hover:border-teal-300 hover:bg-teal-50/30 transition-colors"
              onClick={() => inputRef.current?.click()}
            >
              <Camera className="w-6 h-6 text-slate-300" />
            </div>
          )}
        </div>
      )}

      {files.length > 0 && (
        <p className="text-xs text-slate-400 mt-3 flex items-center gap-1">
          <AlertCircle className="w-3 h-3" />
          Photos will be uploaded after submit
        </p>
      )}
    </div>
  );
};

/**
 * Upload queued files to an entity after creation.
 * Returns { success: number, failed: number }
 */
export const uploadQueuedFiles = async (module, entityId, files, onProgress) => {
  let success = 0;
  let failed = 0;
  const API = process.env.REACT_APP_BACKEND_URL;
  const token = localStorage.getItem('token');

  for (let i = 0; i < files.length; i++) {
    if (onProgress) onProgress(i + 1, files.length);
    try {
      const fd = new FormData();
      fd.append('file', files[i]);
      const response = await fetch(`${API}/api/${module}/${entityId}/attachments`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: fd,
      });
      if (!response.ok) throw new Error('Attachment upload failed');
      success++;
    } catch {
      failed++;
    }
  }
  return { success, failed };
};

export default PreSubmitAttachments;
