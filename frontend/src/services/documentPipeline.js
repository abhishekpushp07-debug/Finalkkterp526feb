import api from './managedAxios';
import { downloadFile } from './fileDownload';
import { getPrivateBlob } from './privateFiles';

const MAX_EDGE = 2400;
const QUALITY = 0.82;
const COMPRESS_OVER = 1.2 * 1024 * 1024;
const PLAIN_IMAGES = ['image/jpeg', 'image/png', 'image/webp'];
export const ACCEPT = 'image/*,application/pdf';
// PDF-only picker: phone apps that read just the first accepted type (image/*) otherwise never offer PDFs.
export const PDF_ACCEPT = 'application/pdf';
export const RAW_LIMIT = 40 * 1024 * 1024;
// Entry types that can carry photos (same list as the server's documents/service.py MODULES).
export const PHOTO_MODULES = ['bills', 'challans', 'payments', 'roznamcha_expenses', 'expenses', 'govt_receipts', 'p2_deals', 'p2_receipts',
  'salary_payments', 'staff_advances', 'loans_v2', 'loan_disbursements_v2', 'loan_payments_v2', 'fd_master', 'fd_cash_movements', 'bg_master',
  'bg_charges', 'other_income', 'site_transfers_v2', 'stock_transactions', 'stock_counts', 'roznamcha_entries', 'opening_balances', 'pc_entries'];

let statusRequest = null;
export const getDocumentStatus = () => {
  statusRequest = statusRequest || api.get('/api/documents/status').then(r => r.data).catch(e => { statusRequest = null; throw e; });
  return statusRequest;
};

export const listDocuments = (module, entityId) => api.get(`/api/documents/entries/${module}/${entityId}`).then(r => r.data);
export const removeDocument = (module, entityId, fileId) => api.delete(`/api/documents/entries/${module}/${entityId}/files/${fileId}`);

const decode = async file => {
  if (window.createImageBitmap) return createImageBitmap(file, { imageOrientation: 'from-image' });
  const url = URL.createObjectURL(file);
  try {
    const img = new window.Image();
    await new Promise((ok, fail) => { img.onload = ok; img.onerror = fail; img.src = url; });
    return img;
  } finally { URL.revokeObjectURL(url); }
};

// Large phone photos are resized to a sharp, readable 2400px JPEG before upload; PDFs and small photos go as they are.
export async function prepareFile(file) {
  const type = file.type || '';
  if (type === 'application/pdf' || /\.pdf$/i.test(file.name)) {
    return type === 'application/pdf' ? file : new File([file], file.name, { type: 'application/pdf' });
  }
  if (type === 'image/gif') return file;
  if (!type.startsWith('image/') && !/\.(heic|heif)$/i.test(file.name)) throw new Error('Only photos and PDF files can be attached');
  let image;
  try { image = await decode(file); } catch {
    if (PLAIN_IMAGES.includes(type)) return file;
    throw new Error('This photo format cannot be opened here — please use JPG or PNG');
  }
  const longEdge = Math.max(image.width, image.height);
  if (file.size <= COMPRESS_OVER && longEdge <= MAX_EDGE && PLAIN_IMAGES.includes(type)) { image.close?.(); return file; }
  const scale = Math.min(1, MAX_EDGE / longEdge);
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close?.();
  const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', QUALITY));
  if (!blob || (blob.size >= file.size && PLAIN_IMAGES.includes(type))) return file;
  return new File([blob], `${file.name.replace(/\.[^.]+$/, '') || 'photo'}.jpg`, { type: 'image/jpeg' });
}

export async function sha256Hex(blob) {
  if (!window.crypto?.subtle) return null;
  const hash = await window.crypto.subtle.digest('SHA-256', await blob.arrayBuffer());
  return [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, '0')).join('');
}

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

export async function withRetry(call, tries = 4) {
  for (let attempt = 0; ; attempt += 1) {
    try { return await call(); } catch (error) {
      const status = error?.response?.status;
      const retryable = !status || status >= 500 || status === 408 || status === 429;
      if (!retryable || attempt >= tries - 1) throw error;
      await sleep(700 * 2 ** attempt);
    }
  }
}

// Resumable upload: the file travels in 512 KB parts; each part retries on its own, then the server checks the fingerprint.
export async function uploadDocument({ module, entityId, file, onProgress = () => {} }) {
  onProgress({ stage: 'preparing', pct: 2 });
  const ready = await prepareFile(file);
  const sha256 = await sha256Hex(ready);
  const start = await withRetry(() => api.post(`/api/documents/entries/${module}/${entityId}/uploads`, {
    file_name: ready.name, size: ready.size, content_type: ready.type, sha256,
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
  return (await withRetry(() => api.post(`/api/documents/uploads/${id}/complete`, {}, { timeout: 180000 }))).data;
}

// Company Drive files (ctx.drive) are read from their own door; entry photos need their entry.
const fileRequest = (ctx, file, variant) => (ctx.drive
  ? [`/api/drive/files/${file.id}/${variant}`, {}]
  : [`/api/documents/files/${file.id}/${variant}`, { module: ctx.module, entity_id: ctx.entityId }]);

const urls = new Map();
const MAX_URLS = 160;

// Private files are fetched with the login token and kept as local blob URLs (small LRU).
export function documentUrl(ctx, file, variant = 'thumb') {
  const key = `${file.id || file.filename}:${variant}`;
  if (urls.has(key)) {
    const hit = urls.get(key);
    urls.delete(key);
    urls.set(key, hit);
    return hit;
  }
  const request = file.legacy
    ? getPrivateBlob(file).then(blob => URL.createObjectURL(blob))
    : api.get(fileRequest(ctx, file, variant)[0], { params: fileRequest(ctx, file, variant)[1], responseType: 'blob', timeout: 120000 })
      .then(r => URL.createObjectURL(r.data));
  urls.set(key, request);
  request.catch(() => urls.delete(key));
  while (urls.size > MAX_URLS) {
    const [oldKey, old] = urls.entries().next().value;
    urls.delete(oldKey);
    old.then(u => setTimeout(() => URL.revokeObjectURL(u), 30000)).catch(() => {});
  }
  return request;
}

export const downloadDocument = (ctx, file) => downloadFile(fileRequest(ctx, file, 'original')[0],
  { ...fileRequest(ctx, file, 'original')[1], download: true }, file.original_name || file.filename);
