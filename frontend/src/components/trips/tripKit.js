import axios from '../../services/managedAxios';

const data = promise => promise.then(r => r.data);

// One usage register's API (Trip, Kiraya): same shape, own base path; the party list key differs only by name.
const bookApi = (base, partiesPath) => ({
  parties: () => data(axios.get(`${base}${partiesPath}`)).then(d => ({ parties: d.transporters || d.parties || [], rights: d.rights || {} })),
  entries: params => data(axios.get(`${base}/entries`, { params })),
  entry: id => data(axios.get(`${base}/entries/${id}`)),
  save: (body, id) => data(id ? axios.put(`${base}/entries/${id}`, body) : axios.post(`${base}/entries`, body)),
  cancel: (id, reason) => data(axios.post(`${base}/entries/${id}/cancel`, { reason })),
  bill: body => data(axios.post(`${base}/bill`, body)),
});

export const tripApi = {
  ...bookApi('/api/trip-register', '/transporters'),
  challanCheck: challanNo => data(axios.get('/api/trip-register/challan-check', { params: { challan_no: challanNo } })),
};
export const kirayaApi = bookApi('/api/kiraya-register', '/parties');

export const routeText = t => [t.from_place, t.to_place].filter(Boolean).join(' → ') || '—';
const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 4 });
export const linesText = lines => (lines || []).map(l => `${l.item_name} ${qty(l.quantity)} ${l.unit}`).join(', ') || '—';
export const meterText = e => (e.meter_start != null ? `${qty(e.meter_start)} → ${qty(e.meter_end)} (${qty(e.meter_used)})` : '—');
