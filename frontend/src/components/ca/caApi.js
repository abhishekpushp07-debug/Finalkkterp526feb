// CA Master Book: the same calls for a signed-in person (/api/ca-book, /api/audit-book) and for a secret-link guest (/api/ca-portal).
import axios from 'axios';
import { saveAs } from 'file-saver';
import managed from '../../services/managedAxios';
import { BACKEND_URL } from '../../services/backendUrl';
import { installBusyReadRetry } from '../../services/busyReadRetry';

const data = promise => promise.then(res => res.data);
const save = async (promise, fallback) => {
  const res = await promise;
  saveAs(res.data, /filename="([^"]+)"/.exec(res.headers?.['content-disposition'] || '')?.[1] || fallback);
};
const bookFile = fmt => `CA-Master-Book.${fmt === 'pdf' ? 'pdf' : 'xlsx'}`;

// The server's own words for a refusal; a refused file download carries them inside a blob.
export const problem = async (e, fallback) => {
  let detail = e?.response?.data?.detail;
  if (e?.response?.data instanceof Blob) {
    try { detail = JSON.parse(await e.response.data.text()).detail; } catch { detail = ''; }
  }
  return typeof detail === 'string' && detail ? detail : fallback;
};

export const appSource = {
  reports: params => data(managed.get('/api/ca-book/reports', { params })),
  overview: params => data(managed.get('/api/audit-book', { params })),
  section: (key, params) => data(managed.get(`/api/audit-book/sections/${key}`, { params })),
  exportCopy: params => data(managed.get('/api/audit-book/export', { params })),
  tally: params => data(managed.get('/api/ca-book/tally', { params })),
  file: (fmt, params) => save(managed.get(`/api/ca-book/files/${fmt}`, { params, responseType: 'blob' }), bookFile(fmt)),
  newTallyBatch: body => data(managed.post('/api/ca-book/tally/batches', body)),
  tallyCorrection: body => data(managed.post('/api/ca-book/tally/corrections', body)),
  tallyDaybookMatch: body => data(managed.post('/api/ca-book/tally/daybook/match', body)),
  uploadTallyDaybook: file => { const form = new FormData(); form.append('file', file); return data(managed.post('/api/ca-book/tally/daybook', form, { headers: { 'Content-Type': 'multipart/form-data' } })); },
  tallyBatchFile: batch => save(managed.get(`/api/ca-book/tally/batches/${batch.id}/file`, { params: { backup_ok: true }, responseType: 'blob' }), batch.file_name),
  tallyBatchHistory: params => data(managed.get('/api/ca-book/tally/batches', { params })),
  milaan: params => data(managed.get('/api/ca-book/milaan', { params })),
  tallyBatchEntries: id => data(managed.get(`/api/ca-book/tally/batches/${id}/entries`)),
  tallyBatchEntriesFile: batch => save(managed.get(`/api/ca-book/tally/batches/${batch.id}/entries/file`, { responseType: 'blob' }), `Tally-Batch-${batch.number}-entries.xlsx`),
  tallyBatchImported: (id, body) => data(managed.post(`/api/ca-book/tally/batches/${id}/imported`, body)),
  tallyBatchCancel: id => data(managed.post(`/api/ca-book/tally/batches/${id}/cancel`, {})),
  saveTallyNames: ledgers => data(managed.put('/api/ca-book/tally/ledgers', { ledgers })),
  saveTallySettings: body => data(managed.put('/api/ca-book/tally/settings', body)),
  uploadTallyList: file => { const form = new FormData(); form.append('file', file); return data(managed.post('/api/ca-book/tally/list', form, { headers: { 'Content-Type': 'multipart/form-data' } })); },
};

const GONE = /^(This link is switched off|Too many wrong codes)/;

// A secret-link session. `onGone(words)` is called when the link stops working, so the access-code screen comes back.
export const portalSource = (session, onGone) => {
  const http = installBusyReadRetry(axios.create({ baseURL: `${BACKEND_URL}/api/ca-portal`, headers: { 'X-CA-Session': session } }));
  http.interceptors.response.use(res => res, async (e) => {
    const words = await problem(e, '');
    if (e.response?.status === 401 || (e.response?.status === 403 && GONE.test(words))) onGone(words);
    return Promise.reject(e);
  });
  return {
    reports: params => data(http.get('/reports', { params })),
    overview: params => data(http.get('/overview', { params })),
    section: (key, params) => data(http.get(`/sections/${key}`, { params })),
    exportCopy: params => data(http.get('/export', { params })),
    tally: params => data(http.get('/tally', { params })),
    file: (fmt, params) => save(http.get(`/files/${fmt}`, { params, responseType: 'blob' }), bookFile(fmt)),
    newTallyBatch: body => data(http.post('/tally/batches', body)),
    tallyCorrection: body => data(http.post('/tally/corrections', body)),
    tallyDaybookMatch: body => data(http.post('/tally/daybook/match', body)),
    uploadTallyDaybook: file => { const form = new FormData(); form.append('file', file); return data(http.post('/tally/daybook', form, { headers: { 'Content-Type': 'multipart/form-data' } })); },
    tallyBatchFile: batch => save(http.get(`/tally/batches/${batch.id}/file`, { params: { backup_ok: true }, responseType: 'blob' }), batch.file_name),
    tallyBatchHistory: params => data(http.get('/tally/batches', { params })),
    milaan: params => data(http.get('/milaan', { params })),
    overdueJama: () => data(http.get('/overdue-jama')),   // R-BUG-198: the shared sites' overdue jama
    tallyBatchEntries: id => data(http.get(`/tally/batches/${id}/entries`)),
    tallyBatchEntriesFile: batch => save(http.get(`/tally/batches/${batch.id}/entries/file`, { responseType: 'blob' }), `Tally-Batch-${batch.number}-entries.xlsx`),
    tallyBatchImported: (id, body) => data(http.post(`/tally/batches/${id}/imported`, body)),
    tallyBatchCancel: id => data(http.post(`/tally/batches/${id}/cancel`, {})),
  };
};

export const portalApi = {
  open: (token, code) => data(axios.post(`${BACKEND_URL}/api/ca-portal/open`, { token, code })),
  desk: session => data(axios.get(`${BACKEND_URL}/api/ca-portal/desk`, { headers: { 'X-CA-Session': session } })),
};

export const shareApi = {
  lens: () => data(managed.get('/api/ca-book/lens')),
  all: () => data(managed.get('/api/ca-book/shares')),
  createLink: body => data(managed.post('/api/ca-book/shares', body)),
  switchLink: (id, active) => data(managed.post(`/api/ca-book/shares/${id}/switch`, { active })),
  renewLink: id => data(managed.post(`/api/ca-book/shares/${id}/renew`, {})),
  createLogin: body => data(managed.post('/api/ca-book/logins', body)),
  changeLogin: (id, body) => data(managed.put(`/api/ca-book/logins/${id}`, body)),
  settings: () => data(managed.get('/api/ca-book/settings')),
  saveSettings: body => data(managed.put('/api/ca-book/settings', body)),
};

const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const dayFrom = (days = 0) => { const d = new Date(); d.setDate(d.getDate() + days); return iso(d); };

// The financial-year quarters that fall inside a period (the year starts on 1 April), each cut to the period.
export const quartersIn = (from, to) => {
  if (!from || !to || from > to) return [];
  const start = new Date(`${from}T00:00:00`), end = new Date(`${to}T00:00:00`), out = [];
  let year = start.getFullYear(), quarter = Math.floor(start.getMonth() / 3);
  while (out.length < 8) {
    const first = new Date(year, quarter * 3, 1), last = new Date(year, quarter * 3 + 3, 0);
    if (first > end) break;
    const fy = first.getMonth() >= 3 ? year : year - 1;
    out.push({ key: `${year}-${quarter}`, label: `Q${((first.getMonth() + 9) % 12) / 3 + 1} · ${fy}-${String(fy + 1).slice(2)}`,
      from: iso(first < start ? start : first), to: iso(last > end ? end : last) });
    quarter += 1;
    if (quarter > 3) { quarter = 0; year += 1; }
  }
  return out;
};
