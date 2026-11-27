// Dues & Advance Book: talks to /api/dues-advance-book. Every figure is the party's own ledger; the screen only shows it.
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
