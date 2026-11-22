import api from './managedAxios';
import { prepareFile, sha256Hex, withRetry } from './documentPipeline';

// Tells the shared photo viewer / downloader to read from the Drive door.
export const DRIVE_CTX = { drive: true };
export const DRIVE_ACCEPT = 'image/*,application/pdf,.xlsx,.xls,.csv,.docx,.doc';

export const driveHome = () => api.get('/api/drive/home').then(r => r.data);
export const driveBrowse = (root, folderId) => api.get('/api/drive/browse', { params: { root, ...(folderId ? { folder_id: folderId } : {}) } }).then(r => r.data);
export const driveSearch = q => api.get('/api/drive/search', { params: { q } }).then(r => r.data);
export const driveActivity = root => api.get('/api/drive/activity', { params: root ? { root } : {} }).then(r => r.data);
export const makeFolder = (root, parentId, name) => api.post('/api/drive/folders', { root, parent_id: parentId || null, name }).then(r => r.data);
const door = kind => (kind === 'folder' ? 'folders' : 'files');
export const renameItem = (kind, id, name) => api.put(`/api/drive/${door(kind)}/${id}`, { name }).then(r => r.data);
export const removeItem = (kind, id) => api.delete(`/api/drive/${door(kind)}/${id}`).then(r => r.data);

export const apiError = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  return (typeof detail === 'string' && detail) || error?.message || fallback;
};

const isImage = file => (file.type || '').startsWith('image/') || /\.(heic|heif|jpe?g|png|webp|gif)$/i.test(file.name);

// Same resumable road as entry photos: 512 KB parts, each part retried on its own, fingerprint checked by the server.
export async function uploadDriveFile({ root, folderId, file, onProgress = () => {} }) {
  onProgress({ stage: 'preparing', pct: 2 });
  const ready = isImage(file) ? await prepareFile(file) : file;
  const sha256 = await sha256Hex(ready);
  const start = await withRetry(() => api.post('/api/drive/uploads', {
    root, folder_id: folderId || null, file_name: ready.name, size: ready.size, content_type: ready.type || 'application/octet-stream', sha256,
  }));
  if (start.data.duplicate) return start.data;
  const { upload_id: id, chunk_size: size, total_chunks: total } = start.data;
  for (let i = 0; i < total; i += 1) {
    const part = ready.slice(i * size, Math.min(ready.size, (i + 1) * size));
    await withRetry(() => api.put(`/api/documents/uploads/${id}/chunks/${i}`, part, {
      headers: { 'Content-Type': 'application/octet-stream' }, timeout: 120000,
    }));
    onProgress({ stage: 'uploading', pct: 5 + Math.round(((i + 1) / total) * 85) });
  }
  onProgress({ stage: 'finishing', pct: 94 });
  return (await withRetry(() => api.post(`/api/drive/uploads/${id}/complete`, {}, { timeout: 180000 }))).data;
}
