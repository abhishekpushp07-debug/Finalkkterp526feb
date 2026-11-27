// Dues & Advance Book: talks to /api/dues-advance-book. Every figure is the party's own ledger; the screen only shows it.
import { saveAs } from 'file-saver';
import api from './managedAxios';

const BASE = '/api/dues-advance-book';

export const EMPTY = { party_types: [], party_ids: [], site_ids: [], period: { from: '', to: '', label: '', key: 'all' }, show: 'all', hide_settled: false, sort: 'amount' };

export const bookQuery = (filters) => {
  const query = { show: filters.show, sort: filters.sort };
  if (filters.hide_settled) query.hide_settled = true;
  if (filters.period.from) query.date_from = filters.period.from;
  if (filters.period.to) query.date_to = filters.period.to;
  ['party_types', 'party_ids', 'site_ids'].forEach((key) => { if (filters[key].length) query[key] = filters[key].join(','); });
  return query;
};

export const duesBookApi = {
  options: () => api.get(`${BASE}/options`).then(r => r.data),
  book: filters => api.get(BASE, { params: bookQuery(filters) }).then(r => r.data),
};

export const isChanged = filters => JSON.stringify(filters) !== JSON.stringify(EMPTY);

// The party's ledger for the book's own dates, and for one site when the line is a site.
export const ledgerLink = (book, party, site) => {
  const query = new URLSearchParams({ party: party.id, name: party.name, to: book.period.to });
  if (book.period.from) query.set('from', book.period.from);
  if (site?.site_id) query.set('site', site.site_id);
  return `/ledgers?${query.toString()}`;
};

const pause = ms => new Promise((resolve) => { setTimeout(resolve, ms); });

// One click: the server makes the PDF book or the Excel file for these filters, the screen shows its step, then the file is saved.
// `alive()` turns false when the page is left.
export const takeBookFile = async (fmt, filters, alive, onStep) => {
  let job = (await api.post(`${BASE}/files/${fmt}`, null, { params: bookQuery(filters) })).data;
  for (let turn = 0; alive() && job.status === 'running'; turn += 1) {
    onStep(job.step);
    await pause(turn < 6 ? 600 : 1500);
    job = (await api.get(`${BASE}/files/${job.id}`)).data;
  }
  if (!alive()) return null;
  if (job.status !== 'done') throw new Error(job.error || 'File nahi ban saki. Dobara koshish karein.');
  saveAs((await api.get(`${BASE}/files/${job.id}/download`, { responseType: 'blob' })).data, job.name);
  return job;
};
