// Universal Report: talks to /api/universal-report and holds the builder's choices in one plain object.
import { saveAs } from 'file-saver';
import api from './managedAxios';

const BASE = '/api/universal-report';

export const EMPTY = {
  site_ids: [], party_types: [], party_ids: [], category_ids: [], item_ids: [], positions: [], due_above: null, unpaid_days: null,
  date_from: null, date_to: null, include_idle: false, compare: 'none', compare_from: null, compare_to: null, unit: 'exact', sections: [], order: [], card_site_ids: [],
};

// Every chapter key in a full order: the ones `order` names first, the rest after them in the built-in order.
export const chapterOrder = (keys, order) => [...order.filter(key => keys.includes(key)), ...keys.filter(key => !order.includes(key))];

// True when the book has an order of its own that really differs, for its ticked chapters, from the usual order.
export const ownOrder = (keys, state, usual) => {
  const ticked = list => list.filter(key => state.sections.includes(key)).join();
  return state.order.length > 0 && ticked(chapterOrder(keys, state.order)) !== ticked(chapterOrder(keys, usual));
};

const plain = state => JSON.stringify(Object.keys(EMPTY).map(key => state?.[key] ?? EMPTY[key]));
export const sameState = (a, b) => !!a && !!b && plain(a) === plain(b);

export const encodeState = (state) => {
  const changed = Object.fromEntries(Object.entries(state).filter(([key, value]) => JSON.stringify(value) !== JSON.stringify(EMPTY[key])));
  return btoa(unescape(encodeURIComponent(JSON.stringify(changed)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
};

export const decodeState = (text) => {
  try {
    const raw = JSON.parse(decodeURIComponent(escape(atob(text.replace(/-/g, '+').replace(/_/g, '/')))));
    return { ...EMPTY, ...Object.fromEntries(Object.entries(raw).filter(([key]) => key in EMPTY)) };
  } catch {
    return null;
  }
};

const iso = day => `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;

// Quick date ranges. The financial year starts on 1 April.
export const quickRanges = (today = new Date()) => {
  const y = today.getFullYear(), m = today.getMonth(), fy = m >= 3 ? y : y - 1, q = Math.floor(m / 3) * 3;
  const span = (from, to) => ({ date_from: iso(from), date_to: iso(to) });
  return [
    { key: 'month', label: 'This month', ...span(new Date(y, m, 1), today) },
    { key: 'last-month', label: 'Last month', ...span(new Date(y, m - 1, 1), new Date(y, m, 0)) },
    { key: 'quarter', label: 'This quarter', ...span(new Date(y, q, 1), today) },
    { key: 'fy', label: 'This FY', date_from: null, date_to: null },
    { key: 'last-fy', label: 'Last FY', ...span(new Date(fy - 1, 3, 1), new Date(fy, 2, 31)) },
    { key: 'all', label: 'All time', date_from: '2000-01-01', date_to: null },
  ];
};

export const bookApi = {
  options: () => api.get(`${BASE}/options`).then(res => res.data),
  estimate: state => api.post(`${BASE}/estimate`, state).then(res => res.data),
  start: state => api.post(`${BASE}/jobs`, state).then(res => res.data),
  job: id => api.get(`${BASE}/jobs/${id}`).then(res => res.data),
  outline: id => api.get(`${BASE}/jobs/${id}/outline`).then(res => res.data),
  section: (id, key) => api.get(`${BASE}/jobs/${id}/sections/${key}`).then(res => res.data),
  page: (id, key, index) => api.get(`${BASE}/jobs/${id}/sections/${key}/page`, { params: { index } }).then(res => res.data),
  makeFile: (id, fmt) => api.post(`${BASE}/jobs/${id}/files/${fmt}`, {}).then(res => res.data),
  file: (id, fmt) => api.get(`${BASE}/jobs/${id}/files/${fmt}`, { responseType: 'blob' }).then(res => res.data),
  saveView: (name, state) => api.post(`${BASE}/views`, { name, state }).then(res => res.data),
  removeView: id => api.delete(`${BASE}/views/${id}`).then(res => res.data),
  saveUsualOrder: order => api.put(`${BASE}/usual-order`, { order }).then(res => res.data),
};

const pause = ms => new Promise((resolve) => { setTimeout(resolve, ms); });

// Ask again and again until `settled(job)` gives an answer. `alive()` turns false when the page is left.
const watch = async (id, alive, settled) => {
  for (let turn = 0; alive(); turn += 1) {
    const job = await bookApi.job(id);
    const answer = settled(job);
    if (answer) return answer;
    await pause(turn < 6 ? 700 : 1600);
  }
  return null;
};

export const prepareBook = async (state, alive, onStep) => {
  const started = await bookApi.start(state);
  return watch(started.id, alive, (job) => {
    if (job.status === 'failed') throw new Error(job.error || 'The book could not be prepared. Please try again.');
    onStep(job.step);
    return job.status === 'done' ? job : null;
  });
};

export const downloadBook = async (job, fmt, alive) => {
  await bookApi.makeFile(job.id, fmt);
  const ready = await watch(job.id, alive, (now) => {
    const file = now.files?.[fmt];
    if (file?.status === 'failed') throw new Error(file.error || 'This file could not be made. Please try again.');
    return file?.status === 'done' ? file : null;
  });
  if (!ready) return null;
  const name = (job.meta.company || 'company').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '');
  saveAs(await bookApi.file(job.id, fmt), `Universal-Report-${name}-${job.meta.as_of}.${fmt}`);
  return ready;
};

// The party's statement of account for the book's own period and sites: every bill and payment, plus where the account stands.
export const downloadStatement = async (job, partyId) => {
  const params = { from_date: job.meta.period.from, to_date: job.meta.period.to, site_ids: job.state.site_ids?.join(',') || undefined, position: true };
  const res = await api.get(`/api/ledgers/${partyId}/statement`, { params, responseType: 'blob' });
  saveAs(res.data, /filename="([^"]+)"/.exec(res.headers?.['content-disposition'] || '')?.[1] || 'Statement.pdf');
};
